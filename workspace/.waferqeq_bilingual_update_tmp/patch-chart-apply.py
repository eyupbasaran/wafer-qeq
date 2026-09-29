from pathlib import Path


path = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\deck-core.mjs")
text = path.read_text(encoding="utf-8")
start = text.index("export function replaceCharts")
end = text.index("export function chartSlideChrome")
replacement = r'''export function replaceCharts(slideNumber, config) {
  const charts = records
    .filter((item) => item.slide === slideNumber && item.kind === "chart")
    .map((record) => deck.resolve(record.id));
  if (!charts.length) throw new Error(`No inherited chart found on slide ${slideNumber}.`);
  for (const chart of charts) {
    chart.apply({
      title: config.title,
      titlePlacement: config.titlePlacement,
      titleTextStyle: config.titleTextStyle,
      categories: config.categories,
      hasLegend: true,
      legend: { position: "bottom", overlay: false, textStyle: { fill: "#334E68", fontSize: 14 } },
      chartFill: "#F7F9FC",
      plotAreaFill: "#F7F9FC",
      barOptions: { direction: "column", grouping: "clustered", gapWidth: 70 },
      xAxis: {
        visible: true,
        textStyle: { fill: "#334E68", fontSize: 13 },
        line: { style: "solid", fill: "#CBD8E5", width: 1 },
      },
      yAxis: {
        visible: true,
        textStyle: { fill: "#627D98", fontSize: 12 },
        line: { style: "solid", fill: "#CBD8E5", width: 1 },
        majorGridlines: { style: "solid", fill: "#D9E3EC", width: 1 },
        ...config.yAxis,
      },
      dataLabels: {
        showValue: true,
        position: "outEnd",
        textStyle: { fill: "#0B1F33", fontSize: 11, bold: true },
        ...config.dataLabels,
      },
      series: config.series,
    });
  }
  return charts[0];
}

'''
path.write_text(text[:start] + replacement + text[end:], encoding="utf-8", newline="\n")
print("Updated inherited charts with chart.apply().")
