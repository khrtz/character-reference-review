import json

import numpy as np
import pytest
from PIL import Image

from character_reference_review import build_report, compare_masks, similarity_transform


def test_iou_missing_extra_and_silhouette_distance():
    a = np.array([[1, 1, 0], [0, 0, 0]], dtype=bool)
    b = np.array([[0, 1, 1], [0, 0, 0]], dtype=bool)
    score = compare_masks(a, b)
    assert score.iou == pytest.approx(1 / 3)
    assert score.missing_fraction == score.extra_fraction == 0.5
    assert score.boundary_mean_px == 0.5
    assert compare_masks(a, np.zeros_like(a)).boundary_mean_px is None


def test_similarity_fits_rotation_and_translation_without_reflection():
    transform, error = similarity_transform([[0, 0], [1, 0], [0, 1]], [[4, 2], [4, 4], [2, 2]])
    np.testing.assert_allclose(transform, [[0, -2, 4], [2, 0, 2]], atol=1e-10)
    assert error == pytest.approx(0)
    with pytest.raises(ValueError, match="coincide"):
        similarity_transform([[1, 2], [1, 2]], [[1, 2], [2, 3]])


def test_report_aligns_translated_alpha_and_writes_escaped_parts(tmp_path):
    for kind, shift in (("reference", 0), ("candidate", 2)):
        mask = Image.new("L", (12, 12))
        mask.paste(255, (3 + shift, 3, 7 + shift, 7))
        image = Image.new("RGBA", mask.size, "white")
        image.putalpha(mask)
        image.save(tmp_path / f"{kind}.png")
        mask.save(tmp_path / f"{kind}-mask.png")
    manifest = tmp_path / "study.json"
    manifest.write_text(
        json.dumps(
            {
                "views": [
                    {
                        "name": "front",
                        "reference": {"image": "reference.png"},
                        "candidate": {"image": "candidate.png"},
                        "anchors": {"reference": [[3, 3], [3, 7]], "candidate": [[5, 3], [5, 7]]},
                        "parts": {
                            "<hair>": {
                                "reference_mask": "reference-mask.png",
                                "candidate_mask": "candidate-mask.png",
                            }
                        },
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    output = tmp_path / "review"
    result = build_report(manifest, output)["views"][0]
    assert result["silhouette"]["iou"] == 1
    assert result["parts"]["<hair>"]["iou"] == 1
    assert result["anchor_rms_px"] == 0
    assert "&lt;hair&gt;" in (output / "index.html").read_text(encoding="utf-8")
