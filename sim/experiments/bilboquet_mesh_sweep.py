import sys

import mujoco
import numpy as np

from bilboquet_catch import UP
from bilboquet_closed_loop import ARM_DOFS, LEAD, ik_step
from bilboquet_mesh import VARIANTS, build

RNG = np.random.default_rng(1)


def touching(model, data, ball, gripper):
    for c in data.contact[: data.ncon]:
        pair = {model.geom_bodyid[c.geom1], model.geom_bodyid[c.geom2]}
        if pair == {ball, gripper}:
            return True
    return False


def episode(variant, scale, mass, control=False):
    model, info = build(variant, scale, mass)
    data = mujoco.MjData(model)
    shadow = mujoco.MjData(model)
    site, ball, gripper = model.site("anchor").id, model.body("ball").id, model.body("gripper").id
    mujoco.mj_forward(model, data)
    start = data.site_xpos[site].copy()
    rot_ref = data.site_xmat[site].reshape(3, 3).copy()
    lateral = np.zeros(2) if control else RNG.uniform(-0.03, 0.03, 2)
    rise = 0.02 if control else RNG.uniform(0.04, 0.10)
    top, radius = info["height"], info["radius"]
    adr = model.nq - 7
    data.qpos[adr : adr + 3] = start + [lateral[0], lateral[1], top + radius + rise]
    jacp, jacr = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    qdes, dof = np.zeros(ARM_DOFS), model.nv - 6
    held, steps = 0, int(3.0 / model.opt.timestep)
    for k in range(steps):
        if k % 5 == 0:
            pos, vel = data.xpos[ball], data.qvel[dof : dof + 3]
            target = start.copy()
            target[:2] = start[:2] + np.clip(pos[:2] - start[:2] + vel[:2] * LEAD, -0.06, 0.06)
            gap = pos[2] - data.site_xpos[site][2] - (top + 0.3 * radius)
            if vel[2] < 0 and gap < 3 * radius:
                target[2] = data.site_xpos[site][2] + vel[2] * np.clip(1 - gap / (3 * radius), 0, 1) * 0.01
            if not touching(model, data, ball, gripper):
                ik_step(model, data, site, target, rot_ref, jacp, jacr, qdes, shadow)
        mujoco.mj_step(model, data)
        if k > steps - 1000:
            axis_off = np.linalg.norm(data.xpos[ball][:2] - data.site_xpos[site][:2])
            held += touching(model, data, ball, gripper) and axis_off < 0.4 * radius
    return held / 1000, bool(np.isfinite(data.qpos).all())


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    scales = {"finger_kendama": (1.0, 1.5, 2.0), "bowl_3183": (0.5, 0.75, 1.0), "spike_3183": (0.5, 0.75, 1.0)}
    masses = {"finger_kendama": (0.005, 0.015, 0.04), "bowl_3183": (0.02, 0.05, 0.1), "spike_3183": (0.02, 0.05, 0.1)}
    for name in VARIANTS:
        if name != "finger_kendama":
            continue
        print(f"control {name} {episode(name, 1.0, masses[name][0], control=True)}", flush=True)
    print("variant scale ball_mass_g catches")
    for name in VARIANTS:
        if name != "finger_kendama":
            continue
        for scale in scales[name]:
            for mass in masses[name]:
                wins = sum(episode(name, scale, mass)[0] > 0.9 for _ in range(trials))
                print(f"{name} {scale} {mass * 1000:.0f} {wins}/{trials}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
