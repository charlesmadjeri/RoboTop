def cube_in_box(cube_xyz, box_xyz, half_width_m: float, max_height_m: float) -> bool:
    cube_x, cube_y, cube_z = cube_xyz
    box_x, box_y, _ = box_xyz
    within_x = abs(cube_x - box_x) <= half_width_m
    within_y = abs(cube_y - box_y) <= half_width_m
    return within_x and within_y and cube_z <= max_height_m


def arm_home(joints: dict[str, float], home: dict[str, float], tolerance_rad: float) -> bool:
    for name, home_angle in home.items():
        if name not in joints:
            return False
        if abs(joints[name] - home_angle) > tolerance_rad:
            return False
    return True
