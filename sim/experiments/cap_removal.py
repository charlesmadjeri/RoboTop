import sys

import mujoco
import numpy as np

THRESHOLD = 20.0

XML = """<mujoco><option timestep="0.001" integrator="implicitfast"/>
<worldbody>
<geom type="plane" size="1 1 0.1"/>
<body name="bottle" pos="0 0 0.1"><geom type="cylinder" size="0.03 0.1" mass="0.5"/></body>
<body name="cap" pos="0 0 0.205"><freejoint/><geom type="cylinder" size="0.013 0.005" mass="0.003"/></body>
<body name="tool" mocap="true" pos="0 0 0.17"><geom type="box" size="0.01 0.01 0.005" contype="0" conaffinity="0"/></body>
</worldbody>
<equality><weld name="seal" body1="bottle" body2="cap" relpose="0 0 0.105 1 0 0 0" solref="0.004 1" solimp="0.99 0.999 0.001"/>
<weld name="pull" body1="tool" body2="cap" relpose="0 0 0 1 0 0 0" active="false" solref="0.004 1" solimp="0.99 0.999 0.001"/></equality>
</mujoco>"""


def run(rate):
    model = mujoco.MjModel.from_xml_string(XML)
    data = mujoco.MjData(model)
    seal = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, "seal")
    pull = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_EQUALITY, "pull")
    cap = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "cap")
    data.eq_active[pull] = 1
    released_at = None
    for k in range(int(2.0 / model.opt.timestep)):
        data.mocap_pos[0] = (0, 0, 0.205 + rate * k * model.opt.timestep)
        mujoco.mj_step(model, data)
        if data.eq_active[seal]:
            force = seal_force(model, data, seal)
            if force > THRESHOLD:
                data.eq_active[seal] = 0
                released_at = force
    return released_at, bool(data.xpos[cap][2] > 0.25), bool(np.isfinite(data.qpos).all())


def seal_force(model, data, eq_id):
    rows = np.where((data.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & (data.efc_id == eq_id))[0]
    return float(np.linalg.norm(data.efc_force[rows[:3]])) if len(rows) else 0.0


def main():
    print("rate_m_s released_force_N threshold_N cap_left_neck stable")
    for rate in (0.005, 0.02, 0.05, 0.1, 0.2):
        released, left, ok = run(rate)
        print(f"{rate} {released} {THRESHOLD} {left} {ok}")


if __name__ == "__main__":
    sys.exit(main())
