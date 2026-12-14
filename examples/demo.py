import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from character_reference_review import build_report


def fixtures(root):
    views = []
    for name, shift in (("front", 0), ("left", -21), ("back", 14)):
        full = {"name": name, "parts": {"hair": {}}}
        for kind, delta in (("reference", 0), ("candidate", 9)):
            stem = f"{name}-{kind}"
            image = Image.new("RGBA", (320, 340))
            draw = ImageDraw.Draw(image)
            draw.polygon([(85, 305), (113, 220), (205, 219), (238, 305)], fill="#32666c")
            draw.ellipse((102 + shift, 63, 218 + shift, 245), fill="#dda495")
            draw.ellipse((93 + shift, 40, 226 + shift + delta, 169), fill="#575278")
            shape = [
                (95 + shift, 95),
                (131 + shift, 75),
                (127 + shift + delta, 167),
                (85 + shift, 205 - delta),
            ]
            draw.polygon(shape, fill="#575278")
            hair = Image.new("L", image.size)
            mask = ImageDraw.Draw(hair)
            mask.ellipse((93 + shift, 40, 226 + shift + delta, 169), fill=255)
            mask.polygon(shape, fill=255)
            image.save(root / f"{stem}.png")
            hair.save(root / f"{stem}-hair.png")
            full[kind] = {"image": f"{stem}.png"}
            full["parts"]["hair"][f"{kind}_mask"] = f"{stem}-hair.png"
        views.append(full)
    manifest = root / "compare.json"
    manifest.write_text(json.dumps({"views": views}, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        directory = Path(sys.argv[1])
        directory.mkdir(parents=True, exist_ok=True)
        result = build_report(fixtures(directory), directory / "review")
    else:
        with tempfile.TemporaryDirectory() as path:
            directory = Path(path)
            result = build_report(fixtures(directory), directory / "review")
    for view in result["views"]:
        print(f"{view['name']}: {view['silhouette']['iou']:.3f} IoU")
