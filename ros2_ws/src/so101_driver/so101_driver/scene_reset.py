def handle_reset_scene(robot, request, response):
    robot.randomize_object()
    response.success = True
    response.message = "cube respawned at random"
    return response
