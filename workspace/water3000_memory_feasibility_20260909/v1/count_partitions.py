"""Authenticated exact-water ownership/storage counts. No linear solves or device execution."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from scipy import sparse

VALIDATION_SHA = "2e893325ccb3611aa297d93c2054667b231277b707056bcd779e9a897b30da97"
MATRIX_SHA = "7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236"
VECTORS_SHA = "48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def align4(size: int) -> int:
    if not isinstance(size, (int, np.integer)) or size < 0:
        raise ValueError("byte count must be a nonnegative integer")
    return (int(size) + 3) // 4 * 4


def require_partition(permutation: np.ndarray, n: int, rows: int) -> np.ndarray:
    p = np.asarray(permutation)
    if not isinstance(rows, (int, np.integer)) or rows <= 0 or n % rows:
        raise ValueError("rows per owner must be a positive divisor of atom count")
    if p.shape != (n,) or not np.issubdtype(p.dtype, np.integer):
        raise ValueError("permutation must be a one-dimensional integer array")
    if not np.array_equal(np.sort(p), np.arange(n)):
        raise ValueError("permutation must cover every original row exactly once")
    return p.astype(np.int64, copy=False)


def morton_permutation(positions: np.ndarray, cell: np.ndarray, origin: np.ndarray, bits: int = 10) -> np.ndarray:
    lengths = np.diag(cell)
    if bits < 1 or bits > 21 or positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError("invalid Morton shape or bit count")
    if np.any(lengths <= 0) or np.any(cell != np.diag(lengths)) or not np.isfinite(positions).all():
        raise ValueError("Morton control requires finite orthorhombic coordinates")
    fraction = np.mod(positions - origin, lengths) / lengths
    quantized = np.minimum(np.floor(fraction * (1 << bits)), (1 << bits) - 1).astype(np.uint64)
    key = np.zeros(len(positions), dtype=np.uint64)
    for bit in range(bits):
        for axis in range(3):
            key |= ((quantized[:, axis] >> np.uint64(bit)) & np.uint64(1)) << np.uint64(3 * bit + axis)
    return np.argsort(key, kind="stable").astype(np.int64)


def strength_permutation(matrix: sparse.csr_matrix, rows: int) -> np.ndarray:
    """Existing seed/sum-strength heuristic, generalized only in group size.

    No import from old run_strength_control.py: its module-level code runs CG.
    Groups remain in seed order; no geometry-based group-placement step is used.
    """
    n = matrix.shape[0]
    require_partition(np.arange(n), n, rows)
    diagonal = matrix.diagonal()
    if np.any(diagonal <= 0) or not np.isfinite(diagonal).all():
        raise ValueError("normalized strength requires positive finite diagonal")
    available = np.ones(n, dtype=bool)
    groups = []
    for _ in range(n // rows):
        seed = int(np.flatnonzero(available)[0])
        chosen = [seed]
        available[seed] = False
        scores = np.zeros(n)
        while len(chosen) < rows:
            recent = chosen[-1]
            begin, end = matrix.indptr[recent:recent + 2]
            columns = matrix.indices[begin:end]
            scores[columns] += np.abs(matrix.data[begin:end]) / np.sqrt(diagonal[recent] * diagonal[columns])
            nxt = int(np.argmax(np.where(available, scores, -np.inf)))
            chosen.append(nxt)
            available[nxt] = False
        groups.extend(chosen)
    return require_partition(np.asarray(groups), n, rows)


def count_partition(matrix: sparse.csr_matrix, permutation: np.ndarray, rows: int,
                    atom_ids: np.ndarray | None = None) -> tuple[dict, dict[str, np.ndarray]]:
    if matrix.shape[0] != matrix.shape[1] or matrix.shape[0] < 1:
        raise ValueError("matrix must be nonempty and square")
    if not sparse.isspmatrix_csr(matrix) or not matrix.has_canonical_format:
        raise ValueError("matrix must be canonical CSR with summed duplicate contributions")
    if not np.isfinite(matrix.data).all() or np.any(matrix.data == 0):
        raise ValueError("matrix must contain finite numerical nonzeros only")
    n = matrix.shape[0]
    p = require_partition(permutation, n, rows)
    atoms = np.arange(n, dtype=np.int64) if atom_ids is None else np.asarray(atom_ids)
    if atoms.shape != (n,) or len(np.unique(atoms)) != n:
        raise ValueError("invalid atom IDs")
    a = matrix[p][:, p].tocsr()
    a.sort_indices()
    owners = n // rows
    if owners > 65536:
        raise ValueError("proposed u16 destination-owner encoding cannot represent all owners")
    row_nnz = np.diff(a.indptr)
    global_row_max = int(row_nnz.max())
    packed_max = int(row_nnz.reshape(owners, rows).sum(axis=1).max())
    per_owner = []
    halo_lists = []
    # These lists group proposed deliveries by the source word. Each entry is
    # (destination owner, its combined owned+halo input slot), for ONE scalar.
    destinations: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for owner in range(owners):
        begin, end = owner * rows, (owner + 1) * rows
        columns = a.indices[a.indptr[begin]:a.indptr[end]]
        local_mask = (columns >= begin) & (columns < end)
        halo = np.unique(columns[~local_mask])
        halo_lists.append(halo)
        if rows + len(halo) > 65536:
            raise ValueError("proposed u16 owned-plus-halo index exceeds representable range")
        for slot, word in enumerate(halo, start=rows):
            destinations[int(word)].append((owner, slot))
        nnz, local = int(len(columns)), int(local_mask.sum())
        value_bytes, index_bytes, pointer_bytes = 4 * nnz, align4(2 * nnz), 4 * (rows + 1)
        factor_bytes = 4 * rows * (rows + 1) // 2
        per_owner.append({
            "owner": owner, "rows": rows, "owned_original_rows": p[begin:end].tolist(),
            "owned_atom_ids": atoms[p[begin:end]].tolist(), "row_nnz": row_nnz[begin:end].tolist(),
            "total_nnz": nnz, "local_nnz": local, "remote_nnz": nnz - local,
            "halo_inputs": int(len(halo)), "source_peers": int(len(np.unique(halo // rows))),
            "max_row_nnz_here": int(row_nnz[begin:end].max()),
            "ell_entries_local_row_pad": rows * int(row_nnz[begin:end].max()),
            "ell_entries_global_pad": rows * global_row_max,
            "flat_owner_entries_global_pad": packed_max,
            "csr_values_bytes": value_bytes, "csr_slot_indices_bytes": index_bytes,
            "csr_row_pointer_bytes": pointer_bytes,
            "csr_matrix_bytes": value_bytes + index_bytes + pointer_bytes,
            "triangular_factor_entries": rows * (rows + 1) // 2,
            "triangular_factor_bytes": factor_bytes,
            "jacobi_diagonal_bytes": 4 * rows,
            "one_local_vector_scalar_words": rows, "one_local_vector_bytes": 4 * rows,
            "one_two_rhs_local_vector_pair_words": 2 * rows,
            "one_two_rhs_local_vector_pair_bytes": 8 * rows,
            "retained_two_rhs_halo_words": 2 * int(len(halo)),
            "retained_two_rhs_halo_bytes": 8 * int(len(halo)),
        })
    send_lengths = np.asarray([len(items) for items in destinations], dtype=np.int64)
    send_offsets = np.concatenate(([0], np.cumsum(send_lengths)))
    total_send = int(send_offsets[-1])
    send_owners = np.empty(total_send, dtype=np.uint16)
    send_slots = np.empty(total_send, dtype=np.uint16)
    for word, items in enumerate(destinations):
        begin, end = send_offsets[word:word + 2]
        if items:
            values = np.asarray(items, dtype=np.int64)
            send_owners[begin:end], send_slots[begin:end] = values[:, 0], values[:, 1]
    for record in per_owner:
        owner = record["owner"]
        start, end = owner * rows, (owner + 1) * rows
        send_begin, send_end = send_offsets[start], send_offsets[end]
        deliveries = int(send_end - send_begin)
        dst_bytes = align4(2 * deliveries)
        record.update({
            "outbound_deliveries": deliveries,
            "outbound_peers": int(len(np.unique(send_owners[send_begin:send_end]))),
            "local_word_destination_counts": send_lengths[start:end].tolist(),
            "max_destinations_per_local_word": int(send_lengths[start:end].max()),
            "send_destination_owner_u16_bytes": dst_bytes,
            "send_destination_halo_slot_u16_bytes": dst_bytes,
            "send_source_word_offsets_u32_bytes": 4 * (rows + 1),
            "send_schedule_metadata_bytes": 2 * dst_bytes + 4 * (rows + 1),
        })
        partial = record["csr_matrix_bytes"] + record["retained_two_rhs_halo_bytes"] + record["triangular_factor_bytes"]
        record["partial_matrix_halo_factor_bytes"] = partial
        record["partial_with_proposed_send_metadata_bytes"] = partial + record["send_schedule_metadata_bytes"]
        if record["local_nnz"] + record["remote_nnz"] != record["total_nnz"]:
            raise AssertionError("local/remote nonzero accounting failed")
    total_halo = sum(r["halo_inputs"] for r in per_owner)
    if total_halo != total_send or sum(r["total_nnz"] for r in per_owner) != a.nnz:
        raise AssertionError("halo/delivery or nonzero conservation failed")
    # A distinct destination is present at most once for each source word.
    for word, items in enumerate(destinations):
        if len(items) != len({item[0] for item in items}) or any(item[0] == word // rows for item in items):
            raise AssertionError("delivery list contains duplicate or local destinations")
    summary = {"max_row_nnz": global_row_max, "max_owner_total_nnz": packed_max,
               "total_nnz": int(a.nnz), "total_local_nnz": sum(r["local_nnz"] for r in per_owner),
               "total_remote_nnz": sum(r["remote_nnz"] for r in per_owner),
               "total_halo_inputs": total_halo, "total_outbound_deliveries": total_send,
               "global_ell_padded_entries": n * global_row_max,
               "flat_owner_global_padded_entries": owners * packed_max}
    for metric in ("halo_inputs", "source_peers", "outbound_deliveries", "outbound_peers",
                   "csr_matrix_bytes", "send_schedule_metadata_bytes",
                   "partial_matrix_halo_factor_bytes", "partial_with_proposed_send_metadata_bytes"):
        peak = max(r[metric] for r in per_owner)
        summary["max_" + metric] = peak
        summary["owners_at_max_" + metric] = [r["owner"] for r in per_owner if r[metric] == peak]
    arrays = {"permutation_original_row": p, "permuted_atom_ids": atoms[p], "row_nnz": row_nnz,
              "halo_offsets_by_owner": np.concatenate(([0], np.cumsum([len(h) for h in halo_lists]))),
              "halo_columns_permuted": np.concatenate(halo_lists),
              "send_offsets_by_word": send_offsets, "send_destination_owner": send_owners,
              "send_destination_combined_slot": send_slots}
    return {"rows_per_owner": rows, "owner_count": owners, "per_owner": per_owner,
            "global": summary}, arrays


def load_exact(source_dir: Path) -> tuple[sparse.csr_matrix, dict[str, np.ndarray], dict]:
    validation_path = source_dir / "validation.json"
    if sha(validation_path) != VALIDATION_SHA:
        raise ValueError("source qualification JSON hash mismatch")
    validation = json.loads(validation_path.read_text(encoding="utf-8"))
    if validation["status"] != "PASS_SOURCE_FRAME" or validation["failed_gates"] or not all(validation["gates"].values()):
        raise ValueError("source qualification did not pass all declared gates")
    for name, expected in (("source_hessian_csr.npz", MATRIX_SHA), ("source_vectors.npz", VECTORS_SHA)):
        path = source_dir / name
        if sha(path) != expected or validation["outputs"][name]["sha256"] != expected or path.stat().st_size != validation["outputs"][name]["bytes"]:
            raise ValueError(f"authenticated source output mismatch: {name}")
    matrix = sparse.load_npz(source_dir / "source_hessian_csr.npz")
    with np.load(source_dir / "source_vectors.npz", allow_pickle=False) as z:
        # Leave raw edge evidence on disk; these counts consume the qualified CSR.
        vectors = {key: z[key] for key in ("atom_ids", "raw_atom_values", "cell", "box_origin", "periodic")}
    if matrix.shape != (3000, 3000) or matrix.nnz != 1259866 or not matrix.has_canonical_format or (matrix - matrix.T).nnz:
        raise ValueError("exact source CSR structural mismatch")
    if not np.isfinite(matrix.data).all() or np.any(matrix.data == 0) or np.any(vectors["periodic"] != 1):
        raise ValueError("invalid exact source numeric/periodic data")
    if vectors["raw_atom_values"].shape != (3000, 13) or not np.array_equal(vectors["atom_ids"], np.arange(1, 3001)):
        raise ValueError("exact source vectors/identity mismatch")
    return matrix, vectors, {"validation_sha256": VALIDATION_SHA, "matrix_sha256": MATRIX_SHA,
                             "vectors_sha256": VECTORS_SHA, "source_directory": str(source_dir.resolve())}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    output.mkdir(exist_ok=False)
    result = {"schema": "exact-water3000-per-owner-counts-v1", "status": "FAIL",
              "script_sha256": sha(Path(__file__)), "records": [], "assumptions": {
        "matrix": "Full bidirectional numerical CSR including diagonal; no value dropping or half-matrix optimization.",
        "ownership": "Fixed uniform rows per owner; permutation maps new row index to original authenticated row.",
        "csr": "Per-owner FP32 values, u16 indices into owned+retained-halo vector, u32 row pointers; each independent array rounded up to4bytes.",
        "halo": "Unique remote scalar input per destination owner. Two RHS doubles numerical words, not schedule entries. Retained buffers are a chosen contract; streaming may require less storage.",
        "send_schedule": "Proposed point-to-point list grouped by source word: u32 offsets[k+1], u16 destination owners[D], u16 destination combined owned+halo slots[D], each array align4. D counts scalar(sourceword,destinationowner)deliveries, not messages or2RHS payloads.",
        "factor": "One dense triangular FP32 factor of size rows_per_owner per owner; no factorization or SPD check is run.",
        "ELL": "Report k*global max rownnz, k*owner max rownnz, and max(sumrownnz perowner)capacities separately. Main kernel audit must identify which contract its implementation uses.",
        "excluded": "Compiled code, runtime/routes, stack, scratch, full solver vector inventory, receive protocol metadata, message headers, network contention, performance, factorization workspace and setup.",
        "partial_combined_peaks": "Each partial quantity is summed within one actual owner before taking a maximum; none is a device-fit certificate.",
        "strength": "Existing lowest-unassigned seed, maximal summed abs(Hij)/sqrt(Hii*Hjj), lowest-index tie break. Group size varies3/6/12; groups remain in seed order. No CG runs or molecule labels.",
    }}
    started = time.perf_counter()
    try:
        matrix, vectors, provenance = load_exact(args.source_dir)
        result["inputs"] = provenance
        n = matrix.shape[0]
        morton = morton_permutation(vectors["raw_atom_values"][:, 3:6], vectors["cell"], vectors["box_origin"])
        for rows in (3, 6, 12):
            for ordering, permutation in (("identity", np.arange(n)), ("atom_morton", morton),
                                          ("strength_greedy", strength_permutation(matrix, rows))):
                name = f"{ordering}_r{rows}"
                record, arrays = count_partition(matrix, permutation, rows, vectors["atom_ids"])
                path = output / f"{name}.npz"
                np.savez_compressed(path, **arrays)
                record.update({"name": name, "ordering": ordering, "permutation_file": path.name,
                               "permutation_payload_sha256": sha(path),
                               "permutation_array_sha256": hashlib.sha256(np.asarray(permutation, dtype="<i8").tobytes()).hexdigest()})
                result["records"].append(record)
                print(name, "halo=", record["global"]["total_halo_inputs"], "maxcsr=", record["global"]["max_csr_matrix_bytes"], flush=True)
        # Bind the files again after all counts, with no rewriting of source data.
        for name, expected in (("validation.json", VALIDATION_SHA), ("source_hessian_csr.npz", MATRIX_SHA), ("source_vectors.npz", VECTORS_SHA)):
            if sha(args.source_dir / name) != expected:
                raise ValueError("source input changed during count operation")
        result["status"] = "PASS_COUNTS_ONLY"
    except Exception as exc:
        result["exception"] = {"type": type(exc).__name__, "message": str(exc)}
    result["elapsed_host_seconds_not_device_timing"] = time.perf_counter() - started
    with (output / "counts.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["status"], output / "counts.json")
    return 0 if result["status"] == "PASS_COUNTS_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
