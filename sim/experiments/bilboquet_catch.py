import itertools
import sys
from pathlib import Path

import mujoco
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "so101_sim" / "assets" / "so101" / "so101_new_calib.xml"
VARIANTS = {
    "finger_kendama": dict(cup_r=0.026, depth=0.025, ball_r=0.012, ball_mass=0.005, string=0.15),
    "cup_and_ball_3183": dict(cup_r=0.0, depth=0.0, ball_r=0.02, ball_mass=0.02, string=0.20, spike=0.05),
}
UP = np.array([0.0, 0.0, 1.0])


def home_frame():
    model = mujoco.MjModel.from_xml_path(str(ASSETS))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    body = model.body("gripper").id
    site = model.site("gripperframe").id
    return data.xpos[body].copy(), data.xmat[body].reshape(3, 3).copy(), data.site_xpos[site].copy()


def build(p):
    spec = mujoco.MjSpec.from_file(str(ASSETS))
    spec.option.timestep = 0.001
    body_pos, body_rot, tip = home_frame()
    local = lambda v: body_rot.T @ (np.asarray(v) - body_pos)
    gripper = spec.body("gripper")
    capsule = mujoco.mjtGeom.mjGEOM_CAPSULE
    top_world = tip + UP * (p.get("spike", p["depth"]))

    def add(a, b, name, solid=True):
        gripper.add_geom(name=name, type=capsule, fromto=[*local(a), *local(b)], size=[0.003, 0, 0],
                         contype=1 if solid else 0, conaffinity=1 if solid else 0)

    if "spike" in p:
        add(tip, top_world, "spike", solid=False)
    else:
        for i, th in enumerate(np.linspace(0, 2 * np.pi, 12, endpoint=False)):
            off = np.array([np.cos(th), np.sin(th), 0]) * p["cup_r"]
            add(tip + off, tip + off + UP * p["depth"], f"wall{i}")
        for i, y in enumerate(np.linspace(-p["cup_r"], p["cup_r"], 7)):
            half = np.sqrt(max(p["cup_r"] ** 2 - y**2, 1e-8))
            add(tip + [-half, y, 0], tip + [half, y, 0], f"floor{i}")
    gripper.add_site(name="anchor", pos=local(tip), size=[0.003, 0, 0])
    ball = spec.worldbody.add_body(name="ball", pos=list(tip - UP * p["string"]))
    ball.add_freejoint()
    ball.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[p["ball_r"], 0, 0], mass=p["ball_mass"], solref=[0.02, 1])
    ball.add_site(name="ball_site", size=[0.003, 0, 0])
    tendon = spec.add_tendon(name="string", limited=True, range=[0, p["string"]], width=0.002)
    tendon.solref_limit = [0.002, 1]
    tendon.wrap_site("anchor")
    tendon.wrap_site("ball_site")
    return spec.compile()


def ball_rel(model, data):
    return data.xpos[model.body("ball").id] - data.site_xpos[model.site("anchor").id]


def caught(model, data, p):
    rel = ball_rel(model, data)
    return bool(np.linalg.norm(rel[:2]) < p["cup_r"] and 0 < rel[2] < p["depth"] + p["ball_r"])


def run(p, freq, amp, wrist, start_in=False):
    model = build(p)
    data = mujoco.MjData(model)
    ids = {n: model.actuator(n).id for n in ("shoulder_lift", "elbow_flex", "wrist_flex")}
    mujoco.mj_forward(model, data)
    if start_in:
        anchor = data.site_xpos[model.site("anchor").id]
        data.qpos[model.nq - 7 : model.nq - 4] = anchor + UP * (p["ball_r"] + 0.004 if "spike" not in p else p["spike"] + 0.03)
    held = 0.0
    skewered = False
    last_z = ball_rel(model, data)[2]
    for k in range(int(3.5 / model.opt.timestep)):
        t = k * model.opt.timestep
        phase = amp * np.sin(2 * np.pi * freq * t) * (t < 1 / freq)
        data.ctrl[ids["shoulder_lift"]] = phase
        data.ctrl[ids["elbow_flex"]] = -phase
        data.ctrl[ids["wrist_flex"]] = wrist * phase
        mujoco.mj_step(model, data)
        rel = ball_rel(model, data)
        skewered |= "spike" in p and bool(np.linalg.norm(rel[:2]) < 0.01 and 0.01 < rel[2] < p["spike"] and rel[2] < last_z)
        last_z = rel[2]
        if t > 2.5 and "spike" not in p:
            held += caught(model, data, p)
    score = float(skewered) if "spike" in p else held / int(1.0 / model.opt.timestep)
    return score, bool(np.isfinite(data.qpos).all())


def random_search(trials, seed=0):
    rng = np.random.default_rng(seed)
    for name, p in VARIANTS.items():
        hits, best = 0, 0.0
        for _ in range(trials):
            score, _ok = run(p, rng.uniform(0.6, 2.0), rng.uniform(0.2, 0.8), rng.uniform(-1, 1))
            hits += score > 0.5
            best = max(best, score)
        print(f"random {name} trials={trials} catches={hits} best={best:.2f}")


def main():
    if len(sys.argv) > 1:
        return random_search(int(sys.argv[1]))
    for name, p in VARIANTS.items():
        held, ok = run(p, 1.0, 0.0, 0.0, start_in=True)
        print(f"control_{name} held={held:.2f} stable={ok}")
    print("variant freq_hz amp_rad wrist_ratio score stable")
    for name, p in VARIANTS.items():
        for freq, amp, wrist in itertools.product((0.8, 1.0, 1.3), (0.4, 0.6), (-0.5, 0.0, 0.5)):
            held, ok = run(p, freq, amp, wrist)
            print(f"{name} {freq} {amp} {wrist} {held:.2f} {ok}")


if __name__ == "__main__":
    sys.exit(main())
