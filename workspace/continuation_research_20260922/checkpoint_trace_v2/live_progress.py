"""Bounded read-only live progress summary; provisional, not final custody."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEFAULT_STDOUT = HERE / 'runtime_control_v1/runtime-v1/stdout.txt'
MAX_BYTES = 128 * 1024
MAX_PROGRESS_LINE = 4096
PARSER_SHA = '21fdba71aadc6b13838d6309dda99b699f9690c23b6826b1c77af521b29572b7'


def pinned_parser(path=HERE / 'trace_evidence.py'):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARSER_SHA:
        raise ValueError('Exact reviewed v2 parser required')
    scope = {'__name__': 'pinned_live_trace_parser', '__file__': str(path)}
    exec(compile(raw, str(path), 'exec'), scope)
    return scope['parse_bytes']


def _progress(line):
    """Return only bounded, typed, allowlisted orchestration fields."""
    if len(line) > MAX_PROGRESS_LINE or b'"RUNTIME_PROGRESS"' not in line:
        return None
    try:
        value = json.loads(line)
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(value, dict) or value.get('status') != 'RUNTIME_PROGRESS':
        return None
    elapsed = value.get('elapsed_seconds')
    rss = value.get('process_group_rss_bytes')
    count = value.get('live_process_count')
    if (type(elapsed) not in (int, float) or not math.isfinite(elapsed)
            or not 0 <= elapsed <= 86400 or type(rss) is not int
            or not 0 <= rss < 2**40 or type(count) is not int or not 0 <= count <= 4096):
        return None
    return dict(status='RUNTIME_PROGRESS', elapsed_seconds=elapsed,
                process_group_rss_bytes=rss, live_process_count=count,
                scope='host orchestration snapshot; not device performance')


def summarize_prefix(data, source_bytes, parser=None):
    """Interpret only complete lines from one bounded prefix already read."""
    if len(data) > MAX_BYTES or source_bytes < len(data):
        raise ValueError('Invalid bounded-prefix size accounting')
    parser = pinned_parser() if parser is None else parser
    lines = data.split(b'\n')
    partial = lines.pop()
    marker_lines = []
    latest_progress = None
    progress_records = 0
    rejected_progress_records = 0
    evidence_seen = partial.startswith(b'EVIDENCE')
    for line in lines:
        if line.startswith(b'EVIDENCE'):
            evidence_seen = True
            continue
        if line.startswith(b'TRACE_MARKER '):
            marker_lines.append(line[len(b'TRACE_MARKER '):] + b'\n')
        elif line.lstrip().startswith(b'{') and b'"RUNTIME_PROGRESS"' in line:
            value = _progress(line)
            if value is None:
                rejected_progress_records += 1
            else:
                latest_progress = value
                progress_records += 1
    parsed = parser(b''.join(marker_lines))
    accepted = parsed.get('status') == 'PASS_LOG_EVIDENCE_ONLY'
    row_groups = {}
    if accepted:
        observed = set()
        for row in parsed['carry_rows']:
            observed.add(row['row'])
            last = row['last_event']
            key = last['name'] + '@' + str(last['column'])
            row_groups.setdefault(key, []).append(row['row'])
        row_groups['unobserved'] = [row for row in range(30) if row not in observed]
    coverage = dict(prefix_limit_bytes=MAX_BYTES, bytes_read=len(data),
                    source_bytes_at_observation=source_bytes,
                    unread_bytes_at_observation=source_bytes-len(data),
                    ignored_partial_line_bytes=len(partial),
                    covers_observed_bytes=len(data) == source_bytes,
                    all_observed_bytes_are_complete_lines=len(data) == source_bytes and not partial,
                    cap_reached=len(data) == MAX_BYTES,
                    evidence_frame_seen_and_ignored=evidence_seen,
                    later_markers_may_exist=source_bytes > len(data) or bool(partial),
                    live_file_can_grow_after_observation=True)
    return dict(status='PROVISIONAL_LIVE_TRACE_SNAPSHOT' if accepted else 'PROVISIONAL_TRACE_PARSE_REJECTED',
                provisional=True, final_custody_verified=False, full_operation_complete=False,
                coverage=coverage, parser_sha256=PARSER_SHA,
                trace_status=parsed.get('status'), trace_classification=parsed.get('classification'),
                trace_error=parsed.get('error'), complete_marker_lines_observed=len(marker_lines),
                root_last_event=parsed.get('root_last_event'), H_stages=parsed.get('H_stages', []),
                max_marker_cycle=parsed.get('max_observed_cycle'),
                row_last_sample_counts={key: len(rows) for key, rows in row_groups.items()},
                rows_by_last_sample=row_groups,
                rows_with_all_sampled_columns_exited=parsed.get('completed_sampled_carry_rows', []),
                latest_runtime_progress=latest_progress, valid_runtime_progress_records=progress_records,
                rejected_runtime_progress_records=rejected_progress_records,
                numerical_correctness_proven=False, deadlock_proven=False, performance_claimed=False,
                note='Live prefix only; retained final log and receipt remain authoritative. Missing future markers do not prove a hang. Terminal markers precede command-stream release.')


def read_snapshot(path=DEFAULT_STDOUT):
    parser = pinned_parser()
    path = Path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or path.is_symlink():
        raise ValueError('Regular non-symlink stdout capture required')
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
            raise ValueError('Capture identity changed before read')
        data = stream.read(MAX_BYTES)
        after = os.fstat(stream.fileno())
    now = path.lstat()
    if ((opened.st_dev, opened.st_ino) != (now.st_dev, now.st_ino)
            or not stat.S_ISREG(now.st_mode) or after.st_size < before.st_size
            or after.st_size < len(data)):
        raise ValueError('Capture identity changed or shrank during read')
    result = summarize_prefix(data, after.st_size, parser)
    result['source'] = str(path.resolve())
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stdout', type=Path, default=DEFAULT_STDOUT)
    args = ap.parse_args()
    try:
        result = read_snapshot(args.stdout)
    except (OSError, ValueError) as exc:
        result = dict(status='LIVE_SNAPSHOT_UNAVAILABLE', provisional=True,
                      final_custody_verified=False, error=str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'] == 'PROVISIONAL_LIVE_TRACE_SNAPSHOT' else 2


if __name__ == '__main__':
    raise SystemExit(main())
