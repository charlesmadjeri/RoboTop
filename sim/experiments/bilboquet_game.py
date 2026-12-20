import sys
import time

import mujoco
import numpy as np

from bilboquet_catch import UP
from bilboquet_closed_loop import ARM_DOFS, LEAD, ik_step
from bilboquet_mesh import build
from bilboquet_mesh_sweep import touching

SETTLE, TOTAL, TAIL = 0.4, 4.5, 0.6
MOUTH_UP = [0.0, 1.0, 0.0, 0.0]


def launch_target(start, p, t):
    if t < p["pump_time"]:
        return start + [p["pump_amp"] * np.sin(2 * np.pi * p["pump_freq"] * t), 0.0, 0.0]
    u = np.clip((t - p["pump_time"]) / p["duration"], 0.0, 1.0)
    return start + [p["swing"] * np.sin(np.pi * u), p["side"] * np.sin(np.pi * u), p["lift"] * u**2]


def catch_target(model, data, ball, site, start, top, radius):
    pos, vel = data.xpos[ball], data.qvel[model.nv - 6 : model.nv - 3]
    target = start.copy()
    target[:2] = start[:2] + np.clip(pos[:2] - start[:2] + vel[:2] * LEAD, -0.06, 0.06)
    gap = pos[2] - data.site_xpos[site][2] - (top + 0.3 * radius)
    if gap < -radius:
        return start.copy()
    if vel[2] < 0 and gap < 3 * radius:
        target[2] = data.site_xpos[site][2] + vel[2] * np.clip(1 - gap / (3 * radius), 0, 1) * 0.01
    return target


def play(variant, scale, mass, p, rng, noise=True, string=0.25):
    model, info = build(variant, scale, mass, string=string)
    data, shadow = mujoco.MjData(model), mujoco.MjData(model)
    site, ball, grip = model.site("anchor").id, model.body("ball").id, model.body("gripper").id
    mujoco.mj_forward(model, data)
    start, rot_ref = data.site_xpos[site].copy(), data.site_xmat[site].reshape(3, 3).copy()
    top, radius, adr = info["height"], info["radius"], model.nq - 7
    jitter = rng.uniform(-0.004, 0.004, 2) if noise else np.zeros(2)
    data.qpos[adr : adr + 3] = start + [jitter[0], jitter[1], -info["string"] * 0.97]
    if info["hole"]:
        data.qpos[adr + 3 : adr + 7] = MOUTH_UP
    q = {k: v * (1 + rng.uniform(-0.04, 0.04)) if noise else v for k, v in p.items()}
    q["pump_time"] = p["pump_time"]
    launch_end = SETTLE + q["pump_time"] + q["duration"]
    total = TOTAL + q["pump_time"]
    jacp, jacr, qdes = np.zeros((3, model.nv)), np.zeros((3, model.nv)), np.zeros(ARM_DOFS)
    tol = (0.25 if info["hole"] else 0.4) * radius
    held, steps, peak = 0, int(total / model.opt.timestep), -9.0
    for k in range(steps):
        t = k * model.opt.timestep
        if k % 5 == 0 and t >= SETTLE:
            if t < launch_end:
                target = launch_target(start, q, t - SETTLE)
            else:
                target = catch_target(model, data, ball, site, start, top, radius)
            if t < launch_end or not touching(model, data, ball, grip):
                ik_step(model, data, site, target, rot_ref, jacp, jacr, qdes, shadow)
        mujoco.mj_step(model, data)
        rel = data.xpos[ball] - data.site_xpos[site]
        peak = max(peak, data.xpos[ball][2] - start[2] - top)
        if t > total - TAIL:
            held += touching(model, data, ball, grip) and np.hypot(rel[0], rel[1]) < tol and rel[2] > 0.5 * top
    return held / int(TAIL / model.opt.timestep), peak


def sample(rng):
    freq, cycles = rng.uniform(1.0, 3.0), int(rng.integers(0, 4))
    return dict(swing=rng.uniform(-0.15, 0.15), side=rng.uniform(-0.05, 0.05), lift=rng.uniform(0.05, 0.35), duration=rng.uniform(0.12, 0.45),
                pump_amp=rng.uniform(0.02, 0.10), pump_freq=freq, pump_time=cycles / freq)


def evaluate(variant, scale, mass, search, trials, string, seed=0):
    rng = np.random.default_rng(seed)
    scored = []
    for _ in range(search):
        p = sample(rng)
        held, peak = play(variant, scale, mass, p, rng, noise=False, string=string)
        scored.append((held, peak, p))
    scored.sort(key=lambda r: (r[0], r[1]), reverse=True)
    best = scored[0]
    wins = sum(play(variant, scale, mass, best[2], rng, string=string)[0] > 0.9 for _ in range(trials))
    top_peak = max(r[1] for r in scored)
    flights = sum(r[1] > 0 for r in scored)
    print(f"{variant} scale {scale} mass_g {mass * 1000:.0f} string_cm {string * 100:.0f} max_peak_mm {top_peak * 1000:.0f} launches_above_rim {flights}/{search} best_search_held {best[0]:.2f} repeat_catches {wins}/{trials} params { {k: round(v, 3) for k, v in best[2].items()} }", flush=True)


if __name__ == "__main__":
    variant, scale, mass, search, trials, string = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
    t0 = time.time()
    evaluate(variant, scale, mass, search, trials, string)
    print("seconds", round(time.time() - t0))
