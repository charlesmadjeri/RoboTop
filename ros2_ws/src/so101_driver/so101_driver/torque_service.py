from so101_driver.torque import set_torque


def handle_set_torque(robot, request, response):
    if not hasattr(robot, "bus"):
        response.success = False
        response.message = "no torque on the simulation"
        return response
    try:
        set_torque(robot, request.data)
    except Exception as error:
        response.success = False
        response.message = f"torque not changed: {error}"
        return response
    response.success = True
    response.message = "torque enabled" if request.data else "torque disabled"
    return response
