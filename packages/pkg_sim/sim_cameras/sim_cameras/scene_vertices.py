"""World vertices of MuJoCo geoms, the input for floor-plan footprints.

- vertex_sets: mesh vertices or primitive corners of geoms in world coordinates
"""

import numpy as np

import mujoco


def vertex_sets(model: mujoco.MjModel, data: mujoco.MjData, geoms: list[int]) -> list[np.ndarray]:
    """World vertices of geoms: mesh vertices, or the 8 corners around a primitive.

    Args:
        model: Compiled model.
        data: Data after mj_forward (geom poses).
        geoms: Geom ids.
    Returns:
        One (n, 3) array in metres per geom that has a volume (planes have none).
    """
    sets = []
    for i in geoms:
        local = _local_vertices(model, i)
        if local is not None:
            sets.append(data.geom_xpos[i] + local @ data.geom_xmat[i].reshape(3, 3).T)
    return sets


def _local_vertices(model: mujoco.MjModel, geom: int) -> np.ndarray | None:
    kind, size = int(model.geom_type[geom]), model.geom_size[geom]  # numpy int, not the enum
    if kind == mujoco.mjtGeom.mjGEOM_MESH:
        mesh = model.geom_dataid[geom]
        start = model.mesh_vertadr[mesh]
        return model.mesh_vert[start : start + model.mesh_vertnum[mesh]]
    half = {
        int(mujoco.mjtGeom.mjGEOM_BOX): size,
        int(mujoco.mjtGeom.mjGEOM_ELLIPSOID): size,
        int(mujoco.mjtGeom.mjGEOM_SPHERE): [size[0]] * 3,
        int(mujoco.mjtGeom.mjGEOM_CYLINDER): [size[0], size[0], size[1]],
        int(mujoco.mjtGeom.mjGEOM_CAPSULE): [size[0], size[0], size[1] + size[0]],
    }.get(kind)
    if half is None:
        return None  # planes and height fields lie on the floor
    signs = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    return signs * np.asarray(half)
