"""Narrow canonical repair: promote preserved pipe tables to native tables.

Does not modify Research_Direction.md or overwrite the first packaging drafts.
"""
from pathlib import Path
import json
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
artifact = json.loads((OUT / "artifact.json").read_text(encoding="utf-8"))
manifest = artifact["manifest"]
manifest.pop("generatedAt", None)
artifact["snapshot"].pop("generatedAt", None)
manifest["tables"] = []
new_blocks = []
table_number = 0
connection = sqlite3.connect(":memory:")
connection.row_factory = sqlite3.Row
connection.execute("CREATE TABLE original_markdown_fragments(source_file TEXT, table_number INTEGER, markdown TEXT)")
titles = ["CPU iteration counts for input and coordinate orderings", "Six-row grouping comparison", "Prior-work comparison"]
all_sources = []

for block in manifest["blocks"]:
    if block["type"] != "markdown":
        new_blocks.append(block)
        continue
    body = block["body"]
    if block["id"] == "iteration_chart_explanation":
        block["body"] = "The CPU iteration comparison shows the work for each right-hand side at the same true-residual threshold. Strength-based groups need fewer iterations in this screen. These are numerical work counts: logical ownership and structural feasibility differ across some configurations, so they do not compare owner-dependent latency or establish a device winner. The portable print view provides the chart's exact data table."
        new_blocks.append(block)
        continue
    cursor = 0
    segment = 0
    for match in re.finditer(r"(?m)^\|[^\n]*\|\s*\n^\|[ :|\-]+\|\s*\n(?:^\|[^\n]*\|(?:\n|$))+", body):
        prefix = body[cursor:match.start()].strip()
        if prefix:
            new_blocks.append({**block, "id": f"{block['id']}_part_{segment}", "body": prefix})
            segment += 1
        table_number += 1
        table_id = f"preserved_table_{table_number}"
        fragment = match.group(0).strip()
        lines = fragment.splitlines()
        header = [cell.strip() for cell in lines[0].strip().strip("|").split("|")]
        expected = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines[2:]]
        assert all(len(row) == len(header) for row in expected)
        connection.execute("INSERT INTO original_markdown_fragments VALUES(?, ?, ?)", ("Research_Direction.md", table_number, fragment))
        expressions = ",\n       ".join(f"MAX(CASE WHEN column_number={i+1} THEN cell END) AS c{i}" for i in range(len(header)))
        query = f"""WITH RECURSIVE lines(line_number, line, rest) AS (
  SELECT 0, '', markdown || char(10) FROM original_markdown_fragments
  WHERE source_file='Research_Direction.md' AND table_number={table_number}
  UNION ALL
  SELECT line_number+1, substr(rest,1,instr(rest,char(10))-1),
    substr(rest,instr(rest,char(10))+1) FROM lines WHERE rest<>''
), cells(line_number, column_number, cell, rest) AS (
  SELECT line_number,0,'',trim(trim(line),'|') || '|' FROM lines WHERE line_number>2 AND line<>''
  UNION ALL
  SELECT line_number,column_number+1,trim(substr(rest,1,instr(rest,'|')-1)),
    substr(rest,instr(rest,'|')+1) FROM cells WHERE rest<>''
)
SELECT line_number-2 AS row_order,
       {expressions}
FROM cells WHERE column_number>0 GROUP BY line_number ORDER BY line_number"""
        rows = [dict(row) for row in connection.execute(query)]
        assert [[row[f"c{i}"] for i in range(len(header))] for row in rows] == expected
        artifact["snapshot"]["datasets"][table_id] = rows
        source = {
            "id": f"table_source_{table_number}", "label": f"Research note, table {table_number}", "path": "Research_Direction.md",
            "query": {"engine": "SQLite JSON1", "language": "sql", "sql": query,
                      "description": "Verbatim table cells extracted from the preserved research note. Original underlying evidence and literature references remain in the adjacent narrative and full bibliography. No values were recalculated during packaging.",
                      "tables_used": ["main.original_markdown_fragments"],
                      "filters": [f"Source: Research_Direction.md; original table {table_number}"]},
        }
        all_sources.append(source)
        manifest["tables"].append({
            "id": table_id, "title": titles[table_number-1], "dataset": table_id, "sourceId": source["id"],
            "layout": "full", "density": "spacious", "defaultSort": {"field": "row_order", "direction": "asc"},
            "columns": [{"field": "row_order", "label": "#", "type": "number", "format": "number"}] +
                [{"field": f"c{i}", "label": label, "type": "text", **({"format": "number"} if all(re.fullmatch(r"[0-9,]+", row[i]) for row in expected) else {})} for i, label in enumerate(header)],
        })
        new_blocks.append({"id": f"{table_id}_block", "type": "table", "tableId": table_id, "layout": "full"})
        cursor = match.end()
    remaining = body[cursor:].strip()
    if remaining:
        new_blocks.append({**block, "id": f"{block['id']}_part_{segment}", "body": remaining})

assert table_number == 3, table_number
manifest["blocks"] = new_blocks
manifest["sources"].extend(all_sources)
artifact["sources"].extend(all_sources)
chart = manifest["charts"][0]
chart["title"] = "CPU iteration counts by grouping and block size"
chart["subtitle"] = "Water3000 reconstruction; FP64; zero starts; true relative residual <= 5e-6. Print view: exact data table."
(OUT / "artifact_readable.json").write_text(json.dumps(artifact, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"native_tables": table_number, "blocks": len(new_blocks), "source_markdown_unchanged": True}))
