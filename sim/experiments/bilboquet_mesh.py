import struct
from pathlib import Path

import mujoco
import numpy as np

from bilboquet_catch import ASSETS, UP, home_frame

MESHES = Path(__file__).resolve().parents[1] / "so101_sim" / "assets" / "bilboquet"
FLIP = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
LIFT = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
ENVELOPE_BIN_MM, SIMPLIFY_MM, CAPSULE_MM, SECTORS = 0.5, 0.4, 1.0, 24
BALL_DAMPING = 0.0
STATIC_HANDLE = False
WITH_STRING = True
VARIANTS = {
    "finger_kendama": dict(folder="finger_kendama", handle_m=np.eye(3), origin=(0, 0, 0), ball_axis=2, spike_from=None),
    "bowl_3183": dict(folder="cup_and_ball_3183", handle_m=FLIP, origin=(28.45, 60, 28.45), ball_axis=1, spike_from=None),
    "spike_3183": dict(folder="cup_and_ball_3183", handle_m=LIFT, origin=(28.45, 60, 28.45), ball_m=LIFT, ball_axis=1, spike_from=70.0, ball_hole=True),
}


def load_stl(path):
    raw = Path(path).read_bytes()
    count = struct.unpack("<I", raw[80:84])[0]
    dtype = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(raw[84:], dtype=dtype, count=count)["v"].astype(float)


def refine(tris, max_edge):
    while True:
        edges = np.stack([np.linalg.norm(tris[:, (i + 1) % 3] - tris[:, i], axis=1) for i in range(3)], 1)
        big = edges.max(1) > max_edge
        if not big.any():
            return tris
        split, idx = tris[big], edges[big].argmax(1)
        rows = np.arange(len(split))
        a, b, c = split[rows, idx], split[rows, (idx + 1) % 3], split[rows, (idx + 2) % 3]
        mid = (a + b) / 2
        tris = np.concatenate([tris[~big], np.stack([a, mid, c], 1), np.stack([mid, b, c], 1)])


def simplify(points, tol):
    if len(points) < 3:
        return points
    a, b = points[0], points[-1]
    ab, ap = b - a, points - a
    d = np.abs(ab[0] * ap[:, 1] - ab[1] * ap[:, 0]) / (np.linalg.norm(ab) + 1e-12)
    i = int(d.argmax())
    if d[i] <= tol:
        return np.array([a, b])
    return np.concatenate([simplify(points[: i + 1], tol)[:-1], simplify(points[i:], tol)])


def envelope(tris, matrix, origin, spike_from):
    pts = refine((tris - origin) @ matrix.T, ENVELOPE_BIN_MM).reshape(-1, 3)
    if spike_from is not None:
        pts = pts[pts[:, 2] < spike_from]
    idx = (np.hypot(pts[:, 0], pts[:, 1]) / ENVELOPE_BIN_MM).astype(int)
    top = np.full(idx.max() + 1, -np.inf)
    np.maximum.at(top, idx, pts[:, 2])
    keep = np.isfinite(top)
    line = np.stack([(np.arange(len(top)) + 0.5)[keep] * ENVELOPE_BIN_MM, top[keep]], 1)
    line = simplify(line, SIMPLIFY_MM)
    return line, line[line[:, 0] > 8, 1].max()


def add_handle(spec, scale, cfg, tris, body_rot, to_local):
    line, top = envelope(tris, cfg["handle_m"], np.array(cfg["origin"], float), cfg["spike_from"])
    body, count = (spec.worldbody if STATIC_HANDLE else spec.body("gripper")), 0
    for (r1, z1), (r2, z2) in zip(line[:-1], line[1:]):
        for th in np.arange(SECTORS) * 2 * np.pi / SECTORS:
            c, sn = np.cos(th), np.sin(th)
            a = np.array([r1 * c, r1 * sn, z1]) * scale * 1e-3
            b = np.array([r2 * c, r2 * sn, z2]) * scale * 1e-3
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*to_local(a), *to_local(b)], size=[CAPSULE_MM * scale * 1e-3, 0, 0],
                          contype=1, conaffinity=1)
            count += 1
    return top * scale * 1e-3, count


def add_spike(body, scale, cfg, tris, to_local):
    pts = ((tris - np.array(cfg["origin"], float)) @ cfg["handle_m"].T).reshape(-1, 3)
    pts = pts[pts[:, 2] >= cfg["spike_from"] - 1.0]
    bins = ((pts[:, 2] - pts[:, 2].min()) / 2.0).astype(int)
    radial = np.full(bins.max() + 1, 0.0)
    np.maximum.at(radial, bins, np.hypot(pts[:, 0], pts[:, 1]))
    line = simplify(np.stack([pts[:, 2].min() + (np.arange(len(radial)) + 0.5) * 2.0, radial], 1), 0.4)
    for (z1, r1), (z2, r2) in zip(line[:-1], line[1:]):
        a, b = np.array([0, 0, z1]) * scale * 1e-3, np.array([0, 0, z2]) * scale * 1e-3
        body.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*to_local(a), *to_local(b)],
                      size=[max((r1 + r2) / 2, 0.6) * scale * 1e-3, 0, 0], contype=1, conaffinity=1)
    return len(line) - 1


def add_ball_hulls(spec, ball, scale, cfg, tris, origin, n_sec=12, n_slab=6):
    local = refine((tris - origin) @ cfg["ball_m"].T, 2.0)
    mid = local.mean(1)
    sector = ((np.arctan2(mid[:, 1], mid[:, 0]) + np.pi) / (2 * np.pi) * n_sec).astype(int) % n_sec
    low, high = local[:, :, 2].min(), local[:, :, 2].max()
    slab = np.minimum(((mid[:, 2] - low) / (high - low) * n_slab).astype(int), n_slab - 1)
    key, count = sector * n_slab + slab, 0
    for k in np.unique(key):
        verts = np.unique(local[key == k].reshape(-1, 3), axis=0)
        if len(verts) >= 4:
            mesh = spec.add_mesh(name=f"ball{count}")
            mesh.uservert = (verts * scale * 1e-3).flatten()
            ball.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"ball{count}", mass=0, solref=[0.02, 1])
            count += 1
    return count, high * scale * 1e-3


def build(variant, scale, ball_mass, string=0.25, lift=0.04):
    cfg = VARIANTS[variant]
    folder = MESHES / cfg["folder"]
    spec = mujoco.MjSpec.from_file(str(ASSETS))
    spec.option.timestep = 0.001
    for name in ("gripper", "moving_jaw_so101_v1"):
        for geom in spec.body(name).geoms:
            geom.contype, geom.conaffinity = 0, 0
    body_pos, body_rot, tip = home_frame()
    to_local = lambda world: (np.asarray(world) + tip + UP * lift - body_pos) @ body_rot
    handle_tris = load_stl(folder / "handle.stl")
    height, count = add_handle(spec, scale, cfg, handle_tris, body_rot, (lambda w: np.asarray(w) + tip + UP * lift) if STATIC_HANDLE else to_local)
    if cfg.get("ball_hole"):
        count += add_spike(spec.body("gripper"), scale, cfg, handle_tris, to_local)
    spec.body("gripper").add_site(name="anchor", pos=to_local([0, 0, 0]), size=[0.003, 0, 0])
    ball_tris = load_stl(folder / "ball.stl")
    box = ball_tris.reshape(-1, 3)
    ball_origin = (box.min(0) + box.max(0)) / 2
    radius = (box.max(0) - box.min(0)).max() / 2 * scale * 1e-3
    ball = spec.worldbody.add_body(name="ball", pos=list(tip + UP * lift - UP * string))
    ball.add_freejoint()
    ball.mass, ball.inertia, ball.explicitinertial = ball_mass, [0.4 * ball_mass * radius**2] * 3, 1
    ball.ipos, ball.iquat = [0, 0, 0], [1, 0, 0, 0]
    mouth_z = None
    if cfg.get("ball_hole"):
        _, half = add_ball_hulls(spec, ball, scale, cfg, ball_tris, ball_origin)
        mouth_z = -0.97 * half
    else:
        ball.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[radius, 0, 0], mass=0, solref=[0.02, 1], condim=6, friction=[1, 0.005, 0.0001])
    ball.joints[0].damping = [BALL_DAMPING, 0, 0]
    ball.add_site(name="ball_site", pos=[0, 0, 0], size=[0.003, 0, 0])
    if mouth_z is not None:
        ball.add_site(name="mouth_site", pos=[0, 0, mouth_z], size=[0.003, 0, 0])
    if not WITH_STRING:
        return spec.compile(), dict(height=height, radius=radius, string=string, variant=variant, cells=count)
    tendon = spec.add_tendon(name="string", limited=True, range=[0, string + (0 if mouth_z is None else -mouth_z)], width=0.002)
    tendon.solref_limit = [0.002, 1]
    tendon.wrap_site("anchor")
    if mouth_z is not None:
        tendon.wrap_site("mouth_site")
    tendon.wrap_site("ball_site")
    return spec.compile(), dict(height=height, radius=radius, string=string, variant=variant, cells=count, hole=mouth_z is not None)
