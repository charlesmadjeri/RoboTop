import sys
import time

import mujoco
import numpy as np

LENGTH = 0.30
BALL_R = 0.02
BALL_MASS = 0.03
SEGMENTS = 10


def capsule_chain():
    seg = LENGTH / SEGMENTS
    return (
        f'<body name="s0" pos="0 0 0"><joint type="ball" damping="1e-5"/>'
        f'<geom type="capsule" fromto="0 0 0 0 0 {-seg}" size="0.002" mass="0.0004" contype="0" conaffinity="0"/>'
        + "".join(
            f'<body name="s{i}" pos="0 0 {-seg}"><joint type="ball" damping="1e-5"/>'
            f'<geom type="capsule" fromto="0 0 0 0 0 {-seg}" size="0.002" mass="0.0004" contype="0" conaffinity="0"/>'
            for i in range(1, SEGMENTS)
        )
        + f'<body name="ball" pos="0 0 {-seg}"><joint type="ball"/>'
        f'<geom type="sphere" size="{BALL_R}" mass="{BALL_MASS}" rgba="1 0 0 1"/></body>'
        + "</body>" * SEGMENTS
    )


def chain_model(dt):
    return f"""<mujoco><option timestep="{dt}" integrator="implicitfast"/>
<worldbody><body name="handle" mocap="true" pos="0 0 1"><geom type="box" size="0.01 0.01 0.03" contype="0" conaffinity="0"/>
{capsule_chain()}</body></worldbody></mujoco>"""


def tendon_model(dt):
    return f"""<mujoco><option timestep="{dt}" integrator="implicitfast"/>
<worldbody><body name="handle" mocap="true" pos="0 0 1"><site name="h" size="0.003"/></body>
<body name="ball" pos="0.2 0 1"><freejoint/><geom type="sphere" size="{BALL_R}" mass="{BALL_MASS}"/>
<site name="b" size="0.003"/></body></worldbody>
<tendon><spatial name="string" range="0 {LENGTH}" limited="true" solreflimit="0.002 1" width="0.002"><site site="h"/><site site="b"/></spatial></tendon>
</mujoco>"""


def ball_pos(model, data):
    return data.xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "ball")]


def swing(xml, seconds=4.0, start=(0.2, 0, 0)):
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    if model.njnt and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE:
        data.qpos[:3] = (0.2, 0, 1.0)
    mujoco.mj_forward(model, data)
    stretch = -1.0
    t0 = time.perf_counter()
    for k in range(int(seconds / model.opt.timestep)):
        t = k * model.opt.timestep
        data.mocap_pos[0] = (0.15 * np.sin(2 * np.pi * 2.5 * t) * (t < 0.5), 0, 1.0)
        mujoco.mj_step(model, data)
        stretch = max(stretch, np.linalg.norm(ball_pos(model, data) - data.mocap_pos[0]) - LENGTH)
    cost = (time.perf_counter() - t0) / seconds
    finite = bool(np.isfinite(data.qpos).all())
    return stretch, cost, finite


def toss(xml, dt, lift=3.0, amplitude=0.25):
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    if model.njnt and model.jnt_type[0] == mujoco.mjtJoint.mjJNT_FREE:
        data.qpos[:3] = (0.0, 0, 1.0 - LENGTH)
    mujoco.mj_forward(model, data)
    peak = -9.0
    for k in range(int(2.0 / dt)):
        t = k * dt
        data.mocap_pos[0] = (0, 0, 1.0 + amplitude * np.sin(2 * np.pi * lift * t) * (t < 0.4))
        mujoco.mj_step(model, data)
        peak = max(peak, ball_pos(model, data)[2] - 1.0)
    return peak, bool(np.isfinite(data.qpos).all())


def main():
    print("model dt stretch_m realtime_cost finite toss_peak_above_handle_m")
    for name, build in (("capsule_chain", chain_model), ("tendon", tendon_model)):
        for dt in (0.0005, 0.001, 0.002, 0.005):
            xml = build(dt)
            stretch, cost, finite = swing(xml)
            peak, ok = toss(xml, dt)
            print(f"{name} {dt} {stretch:.4f} {cost:.3f} {finite and ok} {peak:.3f}")


if __name__ == "__main__":
    sys.exit(main())
