from pathlib import Path
from PIL import Image

root = Path(__file__).parent
out = root / "mini"
out.mkdir(exist_ok=True)
for image_path in sorted(root.glob("slide-*.png")):
    with Image.open(image_path) as image:
        image.convert("RGB").resize((360, 203), Image.Resampling.LANCZOS).save(
            out / f"{image_path.stem}.jpg", quality=65, optimize=True
        )
