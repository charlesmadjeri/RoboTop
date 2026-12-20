import sys

import mujoco
import numpy as np

from bilboquet_catch import UP, VARIANTS, build, caught

ARM_DOFS = 5
LEAD = 0.08
GAIN = 0.5
MAX_STEP = 0.03
ROT_WEIGHT = 0.3
RNG = np.random.default_rng(0)


def scaled(p, scale, mass_factor):
    q = dict(p)
    for key in ("cup_r", "depth", "ball_r", "string", "spike"):
        if key in q:
            q[key] = p[key] * scale
    q["ball_mass"] = p["ball_mass"] * scale**3 * mass_factor
    return q


def ik_step(model, data, site, target, rot_ref, jacp, jacr, qdes, shadow):
    shadow.qpos[:ARM_DOFS] = qdes
    mujoco.mj_kinematics(model, shadow)
    mujoco.mj_comPos(model, shadow)
    mujoco.mj_jacSite(model, shadow, jacp, jacr, site)
    cur = shadow.site_xmat[site].reshape(3, 3)
    rot_err = np.cross(cur @ (rot_ref.T @ UP), UP)
    err = np.concatenate([target - shadow.site_xpos[site], ROT_WEIGHT * rot_err])
    jac = np.vstack([jacp[:, :ARM_DOFS], ROT_WEIGHT * jacr[:, :ARM_DOFS]])
    dq = jac.T @ np.linalg.solve(jac @ jac.T + 1e-4 * np.eye(6), err)
    qdes += np.clip(GAIN * dq, -MAX_STEP, MAX_STEP)
    qdes[:] = np.clip(qdes, model.actuator_ctrlrange[:ARM_DOFS, 0], model.actuator_ctrlrange[:ARM_DOFS, 1])
    data.ctrl[:ARM_DOFS] = qdes


def episode(p):
    model = build(p)
    data = mujoco.MjData(model)
    site = model.site("anchor").id
    ball = model.body("ball").id
    mujoco.mj_forward(model, data)
    start = data.site_xpos[site].copy()
    rot_ref = data.site_xmat[site].reshape(3, 3).copy()
    lateral = RNG.uniform(-0.04, 0.04, 2) * p["string"] / 0.15
    height = RNG.uniform(0.5, 0.8) * p["string"]
    data.qpos[model.nq - 7 : model.nq - 4] = start + [lateral[0], lateral[1], height]
    jacp, jacr = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    qvel = model.nv - 6
    qdes = np.zeros(ARM_DOFS)
    shadow = mujoco.MjData(model)
    held, steps = 0, int(3.0 / model.opt.timestep)
    for k in range(steps):
        if k % 5 == 0:
            pos, vel = data.xpos[ball], data.qvel[qvel : qvel + 3]
            target = start.copy()
            target[:2] = start[:2] + np.clip(pos[:2] - start[:2] + vel[:2] * LEAD, -0.06, 0.06)
            if pos[2] - data.site_xpos[site][2] < p["ball_r"] * 3 + p["depth"]:
                target[2] = data.site_xpos[site][2] + vel[2] * 0.03
            ik_step(model, data, site, target, rot_ref, jacp, jacr, qdes, shadow)
        mujoco.mj_step(model, data)
        if k > steps - 1000:
            held += caught(model, data, p)
    return held / 1000, bool(np.isfinite(data.qpos).all())


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    print("variant scale mass_factor ball_mass_g catch_rate_over_trials")
    for name, base in VARIANTS.items():
        if "spike" in base:
            continue
        for scale in (1.0, 1.25, 1.5, 1.75, 2.0):
            for mass in (0.5, 1.0, 2.0):
                p = scaled(base, scale, mass)
                wins = sum(episode(p)[0] > 0.9 for _ in range(trials))
                print(f"{name} {scale} {mass} {p['ball_mass'] * 1000:.1f} {wins}/{trials}")


if __name__ == "__main__":
    sys.exit(main())
