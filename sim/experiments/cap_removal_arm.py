import sys

import mujoco
import numpy as np

from bilboquet_catch import ASSETS, UP
from bilboquet_closed_loop import ARM_DOFS, ik_step

POP_ANGLE = 0.35
DURATION = 6.0
DT = 0.001


def tip_at_rest():
    model = mujoco.MjModel.from_xml_path(str(ASSETS))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return data.site_xpos[model.site("gripperframe").id].copy(), data.xpos[model.body("gripper").id].copy(), data.xmat[model.body("gripper").id].reshape(3, 3).copy()


def seal_torque(model, data, eq_id):
    rows = np.where((data.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY) & (data.efc_id == eq_id))[0]
    return float(np.abs(data.efc_force[rows]).sum()) if len(rows) else 0.0


def build(handle, direction):
    tip, body_pos, body_rot = tip_at_rest()
    fulcrum = tip - direction * handle
    spec = mujoco.MjSpec.from_file(str(ASSETS))
    spec.option.timestep = DT
    lever = spec.worldbody.add_body(name="lever", pos=list(fulcrum))
    axis = np.cross(direction, UP)
    joint = lever.add_joint(name="seal", type=mujoco.mjtJoint.mjJNT_HINGE, axis=list(axis), range=[0, 1.0], limited=True)
    lever.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0, 0, 0, *(direction * handle)], size=[0.004, 0, 0], mass=0.02, contype=0, conaffinity=0)
    bottle = spec.worldbody.add_body(name="bottle", pos=list(fulcrum - UP * 0.1))
    bottle.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.03, 0.1, 0], mass=0.5, contype=0, conaffinity=0)
    lock = spec.add_equality(type=mujoco.mjtEq.mjEQ_JOINT, name="lock", name1="seal", objtype=mujoco.mjtObj.mjOBJ_JOINT)
    lock.data[:5] = [0, 0, 0, 0, 0]
    lock.solref, lock.solimp = [0.004, 1], [0.99, 0.999, 0.001, 0.5, 2]
    pin = spec.add_equality(type=mujoco.mjtEq.mjEQ_CONNECT, name1="gripper", name2="lever", objtype=mujoco.mjtObj.mjOBJ_BODY)
    pin.data[:3] = body_rot.T @ (tip - body_pos)
    return spec.compile(), fulcrum


def run(handle, breakaway, direction, rate):
    model, fulcrum = build(handle, direction)
    lock = model.equality("lock").id
    data, shadow = mujoco.MjData(model), mujoco.MjData(model)
    site, seal = model.site("gripperframe").id, model.joint("seal").qposadr[0]
    mujoco.mj_forward(model, data)
    rot_ref = data.site_xmat[site].reshape(3, 3).copy()
    jacp, jacr, qdes = np.zeros((3, model.nv)), np.zeros((3, model.nv)), np.zeros(ARM_DOFS)
    limit = model.actuator_forcerange[:ARM_DOFS, 1]
    peak, heat, popped_at, held = np.zeros(ARM_DOFS), 0.0, None, 0.0
    for k in range(int(DURATION / DT)):
        t = k * DT
        if k % 5 == 0:
            angle = min(rate * t, 1.0)
            target = fulcrum + handle * (np.cos(angle) * direction + np.sin(angle) * UP)
            ik_step(model, data, site, target, rot_ref, jacp, jacr, qdes, shadow)
        mujoco.mj_step(model, data)
        if data.eq_active[lock]:
            held = max(held, seal_torque(model, data, lock))
            if held > breakaway:
                data.eq_active[lock] = 0
        load = np.abs(data.actuator_force[:ARM_DOFS]) / limit
        peak = np.maximum(peak, load)
        heat += float(np.sum(load**2)) * DT
        if popped_at is None and data.qpos[seal] >= POP_ANGLE:
            popped_at = t
    return dict(popped=popped_at, peak=peak, heat=heat, held=held, finite=bool(np.isfinite(data.qpos).all()))


def main():
    direction = np.array([1.0, 0.0, 0.0])
    print("handle_m breakaway_Nm seal_torque_Nm popped_s worst_joint worst_load heat_load2_s stable")
    for handle in (0.08, 0.12, 0.2):
        for breakaway in (0.8, 1.33, 2.0):
            r = run(handle, breakaway, direction, rate=0.15)
            names = ["pan", "lift", "elbow", "wrist", "roll"]
            worst = int(np.argmax(r["peak"]))
            print(f"{handle} {breakaway} {r['held']:.2f} {r['popped']} {names[worst]} {r['peak'][worst]:.2f} {r['heat']:.2f} {r['finite']}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
