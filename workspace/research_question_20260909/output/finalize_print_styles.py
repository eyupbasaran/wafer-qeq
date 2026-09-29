"""Print-only repair of packaged semantic HTML; payload and prose unchanged."""
from pathlib import Path
root = Path(__file__).resolve().parent
html = (root / "Research_Direction_Readable.html").read_text(encoding="utf-8")
style = """<style id="research-print-table-repair">
@media print {
 .portable-surface-label, .portable-page-meta { display:none!important; }
 .portable-inline-source .portable-source-meta { display:none!important; }
 .portable-table-source-region { width:100%!important; max-width:100%!important; }
 .portable-table-scroll { overflow:visible!important; width:100%!important; }
 .portable-table-scroll table { width:100%!important; table-layout:fixed!important; }
 .portable-table-scroll th, .portable-table-scroll td {
   white-space:normal!important; overflow:visible!important; overflow-wrap:anywhere!important;
   text-overflow:clip!important; font-size:12px!important; line-height:1.4!important;
   padding:7px 9px 7px 0!important;
 }
 .portable-table-card th:first-child, .portable-table-card td:first-child { width:4%; }
 [data-table-id="preserved_table_1"] th:nth-child(2) { width:29%; }
 [data-table-id="preserved_table_1"] th:nth-child(3) { width:17%; }
 [data-table-id="preserved_table_2"] th:nth-child(2) { width:20%; }
 [data-table-id="preserved_table_3"] th:nth-child(2) { width:25%; }
 [data-table-id="preserved_table_3"] th:nth-child(3) { width:35%; }
 [data-table-id="preserved_table_3"] th:nth-child(4) { width:36%; }
 .portable-chart-summary th:first-child { width:50%; }
 .portable-table-scroll tr { break-inside:avoid; }
}
</style>"""
assert "</head>" in html
(root / "Research_Direction_Final.html").write_text(html.replace("</head>", style+"\n</head>", 1), encoding="utf-8")
