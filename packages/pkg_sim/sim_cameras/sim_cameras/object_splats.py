"""Cut the loose objects out of a world's splat and patch the holes they leave. No ROS, no GPU.

A splat is a recording: a vase on a table is part of the scene and its gaussians must move with
the vase once physics moves it. The table under it was never seen, so a hole stays behind;
copies of the table top around the vase fill it (3DGS inpainting needs training images).

- cut_splat: which gaussians belong to which object box (the smallest box wins), the rest is
  background; the surface an object stands on stays background
- patch_footprint: copies of the surface around an object, spread over its footprint
"""

import numpy as np

Box = tuple[np.ndarray, np.ndarray]  # lower and upper corner in metres
SUPPORT_M = 0.005  # gaussians this close above an object's foot are the surface it stands on
SURFACE_M = 0.02  # height band of the surface around the foot that the patch copies
RING_M = 0.05  # width of the surface ring around the footprint that the patch copies from


def cut_splat(
    xyz: np.ndarray, boxes: dict[str, Box], margin_m: float
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Split a splat into background and objects.

    Args:
        xyz: Gaussian centres (N, 3) in metres, same frame as the boxes.
        boxes: Box per object name.
        margin_m: Boxes grow by this much sideways and up (labels are tight).
    Returns:
        Indices of the background and indices per object.
    """
    owner = np.full(len(xyz), -1)
    names = sorted(boxes, key=lambda name: -float(np.prod(boxes[name][1] - boxes[name][0])))
    for i, name in enumerate(names):  # largest first: a smaller box overwrites
        lo, hi = boxes[name]
        low = np.array([lo[0] - margin_m, lo[1] - margin_m, lo[2] + SUPPORT_M])
        inside = np.all((xyz > low) & (xyz <= hi + margin_m), axis=1)
        owner[inside] = i
    objects = {name: np.flatnonzero(owner == i) for i, name in enumerate(names)}
    return np.flatnonzero(owner < 0), objects


def patch_footprint(
    xyz: np.ndarray, background: np.ndarray, box: Box, margin_m: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Spread copies of the surface around an object over its footprint.

    Args:
        xyz: Gaussian centres (N, 3) in metres.
        background: Indices of the background gaussians (cut_splat).
        box: The object's box.
        margin_m: Margin of the cut; the footprint grows by it.
        rng: Random source for the copy positions (seeded: the same patch every start).
    Returns:
        Index of the copied gaussian and its new centre (M, 3), as dense as the ring.
    """
    lo, hi = box[0][:2] - margin_m, box[1][:2] + margin_m
    points = xyz[background]
    in_ring = (
        np.all((points[:, :2] > lo - RING_M) & (points[:, :2] < hi + RING_M), axis=1)
        & ~np.all((points[:, :2] >= lo) & (points[:, :2] <= hi), axis=1)
        & (np.abs(points[:, 2] - box[0][2]) <= SURFACE_M)
    )
    ring = background[in_ring]
    if not len(ring):
        return ring, np.empty((0, 3))
    inner = float(np.prod(hi - lo))
    count = round(len(ring) * inner / (float(np.prod(hi - lo + 2 * RING_M)) - inner))
    sources = rng.choice(ring, count)
    positions = np.column_stack(
        (rng.uniform(lo, hi, (count, 2)), np.full(count, np.median(xyz[ring, 2])))
    )
    return sources, positions
