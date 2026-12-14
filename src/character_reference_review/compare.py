from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.ndimage import binary_erosion, distance_transform_edt


@dataclass(frozen=True)
class MaskScore:
    iou: float
    missing_fraction: float
    extra_fraction: float
    boundary_mean_px: float | None
    boundary_p95_px: float | None


def compare_masks(reference: ArrayLike, candidate: ArrayLike) -> MaskScore:
    """Measure overlap and bidirectional surface distance on one image grid."""
    ref = np.asarray(reference, dtype=bool)
    trial = np.asarray(candidate, dtype=bool)
    if ref.ndim != 2 or ref.shape != trial.shape or min(ref.shape) < 1:
        raise ValueError("masks must be nonempty 2D arrays with the same dimensions")
    ref_size = int(ref.sum())
    if not ref_size:
        raise ValueError("reference mask has no foreground")
    common = int((ref & trial).sum())
    union = int((ref | trial).sum())
    distance_mean = distance_p95 = None
    if trial.any():
        a = ref & ~binary_erosion(ref)
        b = trial & ~binary_erosion(trial)
        nearest = np.concatenate((distance_transform_edt(~a)[b], distance_transform_edt(~b)[a]))
        distance_mean = float(nearest.mean())
        distance_p95 = float(np.percentile(nearest, 95))
    return MaskScore(
        common / union,
        (ref_size - common) / ref_size,
        (union - ref_size) / ref_size,
        distance_mean,
        distance_p95,
    )


def similarity_transform(source: ArrayLike, target: ArrayLike) -> tuple[NDArray[np.float64], float]:
    """Fit an orientation-preserving transform from candidate to reference anchors."""
    a = np.asarray(source, dtype=np.float64)
    b = np.asarray(target, dtype=np.float64)
    if a.ndim != 2 or a.shape != b.shape or a.shape[1] != 2 or len(a) < 2:
        raise ValueError("alignment requires matching arrays of at least two 2D anchors")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("anchors must be finite")
    source_center, target_center = a.mean(axis=0), b.mean(axis=0)
    p, q = a - source_center, b - target_center
    denom = float((p * p).sum())
    if not np.isfinite(denom) or denom <= 1e-12:
        raise ValueError("candidate anchors coincide")
    u = float((p * q).sum()) / denom
    v = float((p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum()) / denom
    linear = np.array([[u, -v], [v, u]], dtype=np.float64)
    if not np.isfinite(linear).all() or np.hypot(u, v) < 1e-9:
        raise ValueError("anchors do not define an orientation-preserving similarity")
    translation = target_center - linear @ source_center
    matrix = np.column_stack((linear, translation))
    estimated = a @ linear.T + translation
    rms = float(np.sqrt(np.mean(np.sum((estimated - b) ** 2, axis=1))))
    return matrix, rms
