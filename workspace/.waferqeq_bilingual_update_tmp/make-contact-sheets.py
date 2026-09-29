from pathlib import Path

from PIL import Image, ImageDraw


source = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\libreoffice-render")
files = sorted(source.glob("slide-*.png"))

for group_index, start in enumerate(range(0, len(files), 5), start=1):
    group = files[start : start + 5]
    rows = (len(group) + 1) // 2
    sheet = Image.new("RGB", (1280, rows * 380), (238, 242, 246))
    draw = ImageDraw.Draw(sheet)
    for index, file in enumerate(group):
        image = Image.open(file).convert("RGB")
        image.thumbnail((620, 349), Image.Resampling.LANCZOS)
        x = (index % 2) * 640 + 10
        y = (index // 2) * 380 + 21
        sheet.paste(image, (x, y))
        draw.text((x, 4), file.stem, fill=(11, 31, 51))
    sheet.save(source / f"contact-{group_index:02d}.jpg", quality=90)

print(f"Wrote {(len(files) + 4) // 5} contact sheets from {len(files)} slides.")
