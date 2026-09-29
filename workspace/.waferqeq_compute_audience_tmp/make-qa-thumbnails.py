from pathlib import Path
from PIL import Image

src = Path(r"C:\Users\eyupa\Documents\Cerebras 2\WaferQEq_QA")
out = src / "thumbs"
out.mkdir(parents=True, exist_ok=True)
for image_path in sorted(src.glob("slide-*.png")):
    with Image.open(image_path) as image:
        image.convert("RGB").resize((480, 270), Image.Resampling.LANCZOS).save(
            out / f"{image_path.stem}.jpg", quality=82, optimize=True
        )
