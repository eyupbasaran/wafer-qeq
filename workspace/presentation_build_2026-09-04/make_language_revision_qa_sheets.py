from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\eyupa\Documents\Cerebras 2\presentation_language_revision_2026-09-04")
RENDER = ROOT / "rendered"
OUT = ROOT / "qa-sheets"
OUT.mkdir(parents=True, exist_ok=True)

slides = [Image.open(RENDER / f"slide-{i:02d}.png").convert("RGB") for i in range(1, 19)]
font = ImageFont.load_default(size=18)

def fit(img, size):
    copy = img.copy()
    copy.thumbnail(size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, "white")
    canvas.paste(copy, ((size[0] - copy.width) // 2, (size[1] - copy.height) // 2))
    return canvas

overview = Image.new("RGB", (1440, 880), "#e9edf2")
draw = ImageDraw.Draw(overview)
for idx, slide in enumerate(slides):
    col, row = idx % 6, idx // 6
    x, y = col * 240, row * 285
    overview.paste(fit(slide, (228, 128)), (x + 6, y + 28))
    draw.text((x + 8, y + 4), f"Slide {idx + 1}", fill="#111111", font=font)
overview.save(OUT / "overview.jpg", quality=72, optimize=True)

for sheet_index, start in enumerate(range(0, 18, 4), start=1):
    page = Image.new("RGB", (1640, 980), "#dfe4ea")
    draw = ImageDraw.Draw(page)
    for local_index, slide in enumerate(slides[start : start + 4]):
        col, row = local_index % 2, local_index // 2
        x, y = col * 820, row * 490
        page.paste(fit(slide, (800, 450)), (x + 10, y + 30))
        draw.text((x + 14, y + 5), f"Slide {start + local_index + 1}", fill="#111111", font=font)
    page.save(OUT / f"detail-{sheet_index}.jpg", quality=68, optimize=True)

print(OUT)
