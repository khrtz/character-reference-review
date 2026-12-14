from __future__ import annotations

import html
import json
import re
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image

from .compare import compare_masks, similarity_transform


def _image(path: Path) -> Image.Image:
    with Image.open(path) as source:
        return source.convert("RGBA")


def _mask(path: Path, size: tuple[int, int], threshold: int) -> Image.Image:
    with Image.open(path) as source:
        mask = source.convert("L").point(lambda p: 255 if p >= threshold else 0)
    if mask.size != size:
        raise ValueError(f"mask dimensions must match the image: {path.name}")
    return mask


def _spec(root: Path, data: dict, threshold: int) -> tuple[Image.Image, Image.Image]:
    path = root / data["image"]
    image = _image(path)
    if data.get("mask"):
        return image, _mask(root / data["mask"], image.size, threshold)
    alpha = image.getchannel("A")
    if alpha.getextrema()[0] == 255:
        raise ValueError(f"opaque image needs an explicit foreground mask: {path.name}")
    return image, alpha.point(lambda p: 255 if p >= threshold else 0)


def _overlay(ref: Image.Image, trial: Image.Image) -> Image.Image:
    a, b = np.asarray(ref, dtype=bool), np.asarray(trial, dtype=bool)
    rgb = np.empty((*a.shape, 3), dtype=np.uint8)
    rgb[:] = (13, 22, 38)
    rgb[a & b] = (123, 162, 198)
    rgb[a & ~b] = (241, 165, 111)
    rgb[b & ~a] = (117, 225, 189)
    return Image.fromarray(rgb)


def _inverse(matrix: np.ndarray) -> tuple[float, ...]:
    affine = np.vstack((matrix, [0, 0, 1]))
    return tuple(np.linalg.inv(affine)[:2].ravel())


def build_report(manifest: str | Path, output: str | Path) -> dict:
    """Write a self-contained review directory from images and an optional anchor registration."""
    source = Path(manifest).resolve()
    config = json.loads(source.read_text(encoding="utf-8"))
    views = config["views"]
    threshold = config.get("threshold", 128)
    if type(threshold) is not int or not 1 <= threshold <= 255 or not views:
        raise ValueError("provide at least one view and threshold in [1, 255]")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    directory = output / "figures"
    directory.mkdir(exist_ok=True)
    results = []
    seen = set()
    for spec in views:
        view = spec["name"]
        if not isinstance(view, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", view) or view in seen:
            raise ValueError("view names must be unique and contain only letters, numbers, _ or -")
        seen.add(view)
        reference, ref_mask = _spec(source.parent, spec["reference"], threshold)
        candidate, cand_mask = _spec(source.parent, spec["candidate"], threshold)
        candidate_size = candidate.size
        remaining = None
        transform = None
        anchors = spec.get("anchors")
        if anchors is not None:
            matrix, remaining = similarity_transform(anchors["candidate"], anchors["reference"])
            transform = _inverse(matrix)
            candidate = candidate.transform(
                reference.size, Image.Transform.AFFINE, transform, Image.Resampling.BICUBIC
            )
            cand_mask = cand_mask.transform(reference.size, Image.Transform.AFFINE, transform)
        elif reference.size != candidate.size:
            raise ValueError(f"{view}: image dimensions must match without anchors")

        score = compare_masks(ref_mask, cand_mask)
        parts = {}
        for name, pair in spec.get("parts", {}).items():
            ref_part = _mask(source.parent / pair["reference_mask"], reference.size, threshold)
            cand_part = _mask(source.parent / pair["candidate_mask"], candidate_size, threshold)
            if transform is not None:
                cand_part = cand_part.transform(reference.size, Image.Transform.AFFINE, transform)
            parts[name] = asdict(compare_masks(ref_part, cand_part))

        for suffix, picture in (
            ("reference", reference),
            ("candidate", candidate),
            ("overlay", _overlay(ref_mask, cand_mask)),
        ):
            picture.save(directory / f"{view}-{suffix}.png")
        results.append(
            {"name": view, "silhouette": asdict(score), "parts": parts, "anchor_rms_px": remaining}
        )

    report = {"views": results, "threshold": threshold}
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "index.html").write_text(_page(results), encoding="utf-8")
    return report


def _page(views: list[dict]) -> str:
    rows = []
    for view in views:
        name, scores = view["name"], view["silhouette"]
        tiles = "".join(
            f'<figure><img src="figures/{name}-{kind}.png" alt="{kind}">'
            f"<figcaption>{kind.title()}</figcaption></figure>"
            for kind in ("reference", "candidate", "overlay")
        )
        stats = " · ".join(
            f"{html.escape(key)} IoU {value['iou']:.3f}" for key, value in view["parts"].items()
        )
        p95 = scores["boundary_p95_px"]
        boundary = "Unavailable" if p95 is None else f"{p95:.1f} px"
        rows.append(
            f"<section><h2>{name.title()}</h2><div class='grid'>{tiles}</div>"
            f"<p>IoU {scores['iou']:.3f} · Missing {scores['missing_fraction']:.1%} · "
            f"Extra {scores['extra_fraction']:.1%} · Boundary p95 {boundary}</p><p>{stats}</p></section>"
        )
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport"
content="width=device-width,initial-scale=1"><title>Character reference review</title><style>
body{margin:0;background:#0d1626;color:#edf5ff;font:16px system-ui}
main{width:min(1100px,93vw);margin:40px auto}
section{background:#152237;padding:22px;margin:24px 0;border-radius:16px}.grid{display:grid;gap:18px;
grid-template-columns:repeat(3,minmax(0,1fr))}figure{margin:0}img{width:100%;background:#101a2b;
display:block;border-radius:9px}figcaption{margin-top:8px;color:#a4b7cd}p{color:#bbcce2}h2{margin-top:0}
@media(max-width:620px){.grid{grid-template-columns:1fr}}
</style><main><h1>Character reference review</h1><p>Overlay · gold: missing · mint: extra · blue: shared</p>
"""
        + "\n".join(rows)
        + "</main></html>\n"
    )
