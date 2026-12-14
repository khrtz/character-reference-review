from __future__ import annotations

import argparse
from pathlib import Path

from .report import build_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare fixed-view character artwork and rendered meshes.")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        report = build_report(args.manifest, args.output)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    for view in report["views"]:
        print(f"{view['name']}: IoU {view['silhouette']['iou']:.3f}")
    print(args.output / "index.html")


if __name__ == "__main__":
    main()
