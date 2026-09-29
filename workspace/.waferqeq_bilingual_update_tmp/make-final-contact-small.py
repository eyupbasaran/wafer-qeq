from pathlib import Path

from PIL import Image, ImageDraw


root = Path(r"C:\Users\eyupa\Documents\Cerebras 2\.waferqeq_bilingual_update_tmp\libreoffice-render-4")
files = sorted((root / "small").glob("slide-*.jpg"))
for group_number, start in enumerate(range(0, len(files), 4), start=1):
    group = files[start : start + 4]
    sheet = Image.new("RGB", (640, 384), (238, 242, 246))
    draw = ImageDraw.Draw(sheet)
    for index, file in enumerate(group):
        image = Image.open(file).convert("RGB").resize((320, 180), Image.Resampling.LANCZOS)
        x = (index % 2) * 320
        y = (index // 2) * 192 + 12
        sheet.paste(image, (x, y))
        draw.text((x + 3, y - 11), file.stem, fill=(11, 31, 51))
    sheet.save(root / f"final-contact-small-{group_number:02d}.jpg", quality=45, optimize=True)

print("Wrote small contact sheets.")
