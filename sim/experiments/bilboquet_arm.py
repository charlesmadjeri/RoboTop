import sys
from pathlib import Path

import mujoco
import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "so101_sim" / "assets" / "so101"
LENGTH = 0.20
BALL_R = 0.02


def build():
    spec = mujoco.MjSpec.from_file(str(ASSETS / "so101_new_calib.xml"))
    spec.option.timestep = 0.001
    ball = spec.worldbody.add_body(name="ball", pos=[0.3, 0, 0.4])
    ball.add_freejoint()
    ball.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[BALL_R, 0, 0], mass=0.03, contype=0, conaffinity=0)
    ball.add_site(name="ball_site", size=[0.003, 0, 0])
    tendon = spec.add_tendon(name="string", limited=True, range=[0, LENGTH], width=0.002)
    tendon.solref_limit = [0.002, 1]
    tendon.wrap_site("gripperframe")
    tendon.wrap_site("ball_site")
    return spec.compile()


def name_id(model, kind, name):
    return mujoco.mj_name2id(model, kind, name)


def run(freq, amplitude):
    model = build()
    data = mujoco.MjData(model)
    lift = name_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "shoulder_lift")
    elbow = name_id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "elbow_flex")
    site = name_id(model, mujoco.mjtObj.mjOBJ_SITE, "gripperframe")
    ball = name_id(model, mujoco.mjtObj.mjOBJ_BODY, "ball")
    mujoco.mj_forward(model, data)
    data.qpos[model.nq - 7 : model.nq - 4] = data.site_xpos[site] + [0, 0, -LENGTH]
    peak = -9.0
    saturated = 0
    steps = int(4.0 / model.opt.timestep)
    for k in range(steps):
        t = k * model.opt.timestep
        phase = amplitude * np.sin(2 * np.pi * freq * t)
        data.ctrl[lift] = phase
        data.ctrl[elbow] = -phase
        mujoco.mj_step(model, data)
        peak = max(peak, data.xpos[ball][2] - data.site_xpos[site][2])
        saturated += bool(np.any(np.abs(data.actuator_force[:5]) >= 0.98 * model.actuator_forcerange[:5, 1]))
    return peak, saturated / steps, bool(np.isfinite(data.qpos).all())


def main():
    print("freq_hz amplitude_rad ball_peak_above_gripper_m saturated_fraction stable")
    for freq in (0.5, 1.0, 1.5, 2.0, 3.0):
        for amplitude in (0.3, 0.6):
            peak, sat, ok = run(freq, amplitude)
            print(f"{freq} {amplitude} {peak:.3f} {sat:.2f} {ok}")


if __name__ == "__main__":
    sys.exit(main())
