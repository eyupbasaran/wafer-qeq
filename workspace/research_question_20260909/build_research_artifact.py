"""Build the canonical report payload from preserved prose and reviewed pilot JSON.

No HTML renderer is implemented here. Use the Data Analytics packaged
deliver_portable_artifact.mjs to render output/artifact.json.
"""
from pathlib import Path
import hashlib
import json
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

def read_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

prose_path = ROOT / "Research_Direction.md"
prose = prose_path.read_text(encoding="utf-8-sig")
title = prose.splitlines()[0].removeprefix("# ").strip()
parts = re.split(r"(?m)(?=^## )", prose)
base = read_json("block_pilot/results_v1.json")
strength = read_json("block_pilot/strength_control_results_v1.json")
assert base["status"] == "all_planned_complete"
assert strength["status"] == "PASS"
assert base["matrix_sha256"] == strength["matrix_sha256"]
assert len(base["records"]) == 8
rows = []
for rank, rec in enumerate(base["records"], 1):
    block = rec["preconditioner"]["block_size"]
    order = "Input order" if rec["ordering"] == "identity" else "Coordinate Morton"
    # Numerical blocks for sizes <= 6 also fit the separately reported six-row
    # structural ownership grouping; block 12 remains a twelve-row alternative.
    own = rec.get("six_rows_per_owner_alternative", rec["ownership"])
    for solve in rec["solves"]:
        assert solve["cg_info"] == 0
        assert solve["true_relative_residual"] <= base["rtol"]
        rows.append({
            "configuration": f"{order}, b={block}", "order_rank": rank,
            "ordering": order, "block_size": block,
            "right_hand_side": "-chi" if solve["rhs"] == "b_s" else "ones",
            "iterations": solve["iterations"],
            "true_relative_residual": solve["true_relative_residual"],
            "tolerance": base["rtol"], "precision": "FP64 CPU", "initial_guess": "zero",
            "matrix_rows": base["matrix_shape"][0], "matrix_nnz": base["matrix_nnz"],
            "logical_owners_structural": own["owners"],
            "rows_per_owner_structural": own["rows_per_owner"],
            "total_remote_inputs_structural": own["unique_remote_inputs_total"],
            "worst_owner_remote_inputs_structural": own["unique_remote_inputs_max"],
            "source_file": "block_pilot/results_v1.json",
        })
selected = [r for r in strength["records"] if r["ordering"] == "strength_greedy_centroid_morton" and r["block_size"] == 6]
assert len(selected) == 1
rec = selected[0]
for solve in rec["solves"]:
    if solve["tolerance"] != base["rtol"]:
        continue
    assert solve["true_relative_residual"] <= base["rtol"]
    own = rec["ownership"]
    rows.append({
        "configuration": "Strength groups, b=6", "order_rank": 9,
        "ordering": "Strength groups, centroid Morton", "block_size": 6,
        "right_hand_side": "-chi" if solve["rhs"] == "b_s" else "ones",
        "iterations": solve["iterations"],
        "true_relative_residual": solve["true_relative_residual"],
        "tolerance": solve["tolerance"], "precision": "FP64 CPU", "initial_guess": "zero",
        "matrix_rows": base["matrix_shape"][0], "matrix_nnz": base["matrix_nnz"],
        "logical_owners_structural": own["owners"],
        "rows_per_owner_structural": own["rows_per_owner"],
        "total_remote_inputs_structural": own["unique_remote_inputs_total"],
        "worst_owner_remote_inputs_structural": own["unique_remote_inputs_max"],
        "source_file": "block_pilot/strength_control_results_v1.json",
    })
assert len(rows) == 18

# The installed canonical renderer currently requires real SQL provenance for
# native charts, even when its documented contract also describes file/code
# sources. Execute a source-faithful SQLite JSON1 extraction directly over the
# two original JSON documents; the Python extraction above is an independent
# exact-equality check, not a synthetic SQL replacement for the evidence.
SOURCE_SQL = r"""WITH base_records AS (
  SELECT CAST(r.key AS INTEGER) + 1 AS rank, r.value AS record,
    json_extract(d.body, '$.rtol') AS tolerance,
    json_extract(d.body, '$.matrix_shape[0]') AS matrix_rows,
    json_extract(d.body, '$.matrix_nnz') AS matrix_nnz,
    d.source_file AS source_file
  FROM original_json_documents d, json_each(d.body, '$.records') r
  WHERE d.source_file = 'block_pilot/results_v1.json'
), baseline AS (
  SELECT CASE json_extract(record, '$.ordering')
      WHEN 'identity' THEN 'Input order' ELSE 'Coordinate Morton' END AS ordering,
    json_extract(record, '$.preconditioner.block_size') AS block_size,
    rank, tolerance, matrix_rows, matrix_nnz, source_file, s.value AS solve,
    COALESCE(json_extract(record, '$.six_rows_per_owner_alternative'),
             json_extract(record, '$.ownership')) AS ownership
  FROM base_records, json_each(record, '$.solves') s
), selected AS (
  SELECT ordering || ', b=' || block_size AS configuration, rank AS order_rank,
    ordering, block_size,
    CASE json_extract(solve, '$.rhs') WHEN 'b_s' THEN '-chi' ELSE 'ones' END AS right_hand_side,
    json_extract(solve, '$.iterations') AS iterations,
    json_extract(solve, '$.true_relative_residual') AS true_relative_residual,
    tolerance, 'FP64 CPU' AS precision, 'zero' AS initial_guess,
    matrix_rows, matrix_nnz,
    json_extract(ownership, '$.owners') AS logical_owners_structural,
    json_extract(ownership, '$.rows_per_owner') AS rows_per_owner_structural,
    json_extract(ownership, '$.unique_remote_inputs_total') AS total_remote_inputs_structural,
    json_extract(ownership, '$.unique_remote_inputs_max') AS worst_owner_remote_inputs_structural,
    source_file
  FROM baseline
  UNION ALL
  SELECT 'Strength groups, b=6', 9, 'Strength groups, centroid Morton', 6,
    CASE json_extract(s.value, '$.rhs') WHEN 'b_s' THEN '-chi' ELSE 'ones' END,
    json_extract(s.value, '$.iterations'), json_extract(s.value, '$.true_relative_residual'),
    json_extract(s.value, '$.tolerance'), 'FP64 CPU', 'zero',
    (SELECT json_extract(body, '$.matrix_shape[0]') FROM original_json_documents WHERE source_file = 'block_pilot/results_v1.json'),
    (SELECT json_extract(body, '$.matrix_nnz') FROM original_json_documents WHERE source_file = 'block_pilot/results_v1.json'),
    json_extract(r.value, '$.ownership.owners'),
    json_extract(r.value, '$.ownership.rows_per_owner'),
    json_extract(r.value, '$.ownership.unique_remote_inputs_total'),
    json_extract(r.value, '$.ownership.unique_remote_inputs_max'), d.source_file
  FROM original_json_documents d, json_each(d.body, '$.records') r, json_each(r.value, '$.solves') s
  WHERE d.source_file = 'block_pilot/strength_control_results_v1.json'
    AND json_extract(r.value, '$.ordering') = 'strength_greedy_centroid_morton'
    AND json_extract(r.value, '$.block_size') = 6
    AND json_extract(s.value, '$.tolerance') = 0.000005
)
SELECT * FROM selected ORDER BY order_rank, right_hand_side"""
connection = sqlite3.connect(":memory:")
connection.row_factory = sqlite3.Row
connection.execute("CREATE TABLE original_json_documents (source_file TEXT PRIMARY KEY, body TEXT NOT NULL)")
for relative in ["block_pilot/results_v1.json", "block_pilot/strength_control_results_v1.json"]:
    connection.execute("INSERT INTO original_json_documents VALUES (?, ?)", (relative, (ROOT / relative).read_text(encoding="utf-8-sig")))
query_rows = [dict(row) for row in connection.execute(SOURCE_SQL)]
assert query_rows == rows, "Actual SQLite extraction must exactly match independently parsed Python records"
rows = query_rows
(OUT / "pilot_chart_query.sql").write_text(SOURCE_SQL, encoding="utf-8")

# Full source inventory: retain every literature citation and local evidence
# reference exactly as prose, with separate canonical entries for each URL.
sources = []
source_section = next(p for p in parts if p.startswith("## Sources"))
for line in source_section.splitlines():
    match = re.match(r"(\d+)\. (.*)", line)
    if not match:
        continue
    number, full = match.groups()
    links = re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", full)
    for index, (label, href) in enumerate(links, 1):
        sources.append({
            "id": f"reference_{number}_{index}",
            "label": f"Reference {number}: {label}", "href": href,
            "query": {"description": full},
        })
local_source_map = {
    "L2": ["workload_pilot/water3000_reconstruction_v1/reconstruction_metadata_v1.json"],
    "L3": ["block_pilot/README.md", "block_pilot/results_v1.json", "block_pilot/independent_check_v1.json"],
    "L4": ["workload_pilot/pilot_results_v1.json"],
    "L5": ["polynomial_results_v2.json", "independent_pilot_review.md"],
    "L6": ["water_polynomial_results_v1.json"],
    "L7": ["workload_pilot/legacy_review.md"],
    "L8": ["block_pilot/STRENGTH_CONTROL.md", "block_pilot/strength_control_results_v1.json"],
}
for line in source_section.splitlines():
    match = re.match(r"- \*\*(L\d+):\*\* (.*)", line)
    if not match:
        continue
    ref, description = match.groups()
    paths = local_source_map.get(ref, [])
    if not paths:
        sources.append({"id": ref, "label": f"{ref}: preserved prior evidence", "query": {"description": description}})
    for index, relative in enumerate(paths, 1):
        assert (ROOT / relative).is_file(), relative
        sources.append({"id": f"{ref}_{index}", "label": f"{ref}: {relative}", "path": relative,
                        "query": {"description": description}})
sources.append({
    "id": "pilot_comparison", "label": "Reviewed CPU block and strength-group controls",
    "path": "output/pilot_chart_query.sql",
    "query": {
        "engine": "SQLite JSON1", "language": "sql", "sql": SOURCE_SQL,
        "description": "Eight block-pilot configurations plus the six-row strength-greedy centroid-Morton configuration. Each right-hand side was independently solved and checked. Source files: block_pilot/results_v1.json and block_pilot/strength_control_results_v1.json.",
        "tables_used": ["main.original_json_documents"],
        "filters": ["Water3000 source-faithful reconstruction candidate", "Zero starts; CPU FP64; true relative residual <= 5e-6", "Strength control restricted to centroid-Morton block size 6 at tolerance 5e-6"],
        "metric_definitions": {"iterations": "SciPy CG callback count for an individually solved RHS, with independent true relative residual check; no device time or full-solver latency."},
    },
})

blocks = [{"id": "report_title", "type": "markdown", "body": f"# {title}"}]
introduction = parts[0].split("\n", 1)[1].strip()
if introduction:
    blocks.append({"id": "report_introduction", "type": "markdown", "body": introduction})
for index, section in enumerate(parts[1:], 1):
    # The numerical section is split only at its existing subordinate heading
    # so the figure sits next to the relevant interpretation, not after the
    # unrelated polynomial results. Prose is never edited or summarized.
    if section.startswith("## Numerical and locality pilots"):
        cut = section.index("### Warm starts are a required baseline")
        blocks.append({"id": f"section_{index}", "type": "markdown", "body": section[:cut].strip()})
        blocks.append({"id": "iteration_chart_explanation", "type": "markdown", "body": "The grouped bars compare the number of CPU iterations for each right-hand side at the same true-residual threshold. Strength-based groups need fewer iterations in this screen. These are numerical work counts: logical ownership and structural feasibility differ across some configurations, so the chart does not compare owner-dependent latency or establish a device winner."})
        blocks.append({"id": "iteration_chart", "type": "chart", "chartId": "cpu_iteration_counts", "layout": "full"})
        blocks.append({"id": f"section_{index}_continued", "type": "markdown", "body": section[cut:].strip()})
    else:
        blocks.append({"id": f"section_{index}", "type": "markdown", "body": section.strip()})

chart = {
    "id": "cpu_iteration_counts", "title": "PCG iteration counts by grouping and block size",
    "subtitle": "Water3000 reconstruction; CPU FP64; zero starts; true relative residual <= 5e-6. Numerical counts only.",
    "showDescription": True, "type": "bar", "dataset": "cpu_iterations", "sourceId": "pilot_comparison",
    "layout": "full", "intent": "comparison",
    "encodings": {
        "x": {"field": "configuration", "type": "nominal", "label": "Grouping and block size"},
        "y": {"field": "iterations", "type": "quantitative", "label": "CG iterations", "format": "number"},
        "color": {"field": "right_hand_side", "type": "nominal", "label": "Right-hand side"},
    },
    "settings": {"orientation": "horizontal", "groupMode": "grouped", "sort": "none", "showValues": True},
    "labels": {"values": "all"}, "legend": {"position": "bottom", "sort": "spec", "title": "Right-hand side"},
    "palette": {"kind": "categorical"}, "valueFormat": "number",
    "comparisonContext": {"grain": "one configuration and one RHS", "baseline": "Input-order Jacobi", "unit": "iterations", "normalization": "same matrix, zero start, FP64, true-residual tolerance"},
}
artifact = {
    "surface": "report",
    "manifest": {"version": 1, "surface": "report", "title": title, "generatedAt": "2026-09-09T00:00:00Z",
                 "blocks": blocks, "charts": [chart], "sources": sources},
    "snapshot": {"version": 1, "status": "ready", "generatedAt": "2026-09-09T00:00:00Z", "datasets": {"cpu_iterations": rows}},
    "sources": sources,
}
(OUT / "artifact.json").write_text(json.dumps(artifact, indent=2, ensure_ascii=False), encoding="utf-8")
notes = {
    "source_markdown_sha256": digest(prose_path),
    "source_json_sha256": {p: digest(ROOT / p) for p in ["block_pilot/results_v1.json", "block_pilot/strength_control_results_v1.json"]},
    "report_delivery": "Canonical portable HTML; optional PDF prints the same semantic export.",
    "audience": "technical",
    "structure_mapping": {"summary": "Technical summary", "key_findings": "Existing results; Numerical and locality pilots", "definitions": "Workloads and measurement definitions", "methodology": "Proposed question and candidate mechanism", "limitations": "Distributed alongside findings and Evaluation and stopping rules", "next_steps": "Evaluation and stopping rules", "further_questions": "Feasibility and alternative directions"},
    "preservation": "Every source Markdown section retained in order; numerical section split at existing subsection heading solely to place native figure. One explanatory paragraph added outside source prose.",
    "chart_contract": {"question": "How do grouping and block size change numerical iterations for the two QEq RHS?", "takeaway": "Standard strength groups reduce iterations in this screen; latency is unmeasured.", "family": "comparison", "variant": "horizontal grouped bars", "observations": 18, "configurations": 9, "surface": "native canonical report chart", "palette_policy": "hard two-root cap, shared categorical blue/orange roots in fixed RHS order", "non_color": "fixed RHS order, visible labels and explicit legend", "footprint": "full width", "zero_baseline": True},
    "source_inventory": sources,
}
(OUT / "source_and_build_notes.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"artifact": str(OUT / "artifact.json"), "markdown_sha256": notes["source_markdown_sha256"], "blocks": len(blocks), "chart_rows": len(rows), "source_count": len(sources)}, indent=2))
