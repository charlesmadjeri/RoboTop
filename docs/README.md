# Documentation

Read in this order to learn how the pick and place works.

| Doc | Read it for |
| --- | --- |
| [SUJET.md](SUJET.md) | The project subject and what the repo provides |
| [pick-and-place.md](pick-and-place.md) | The whole cycle: nodes and topics, the cube and the gripper, IK, how a grasp is checked, the simulation test, the limits |
| [BRAIN.md](BRAIN.md) | `so101_brain`: homing pose, gripper check, pick and place states, parameters, errors and heat stop, topics |
| [DRIVER.md](DRIVER.md) | `so101_driver`: real arm and simulation behind the same topics, torque, temperatures, camera |
| [perception-node.md](perception-node.md) | `perception_node`: what it publishes, the camera pose source, hold then lost |
| [perception-detection.md](perception-detection.md) | Finding the cube and the drop box by color |
| [perception-projection.md](perception-projection.md) | From a pixel to a position on the table |
| [perception-tags.md](perception-tags.md) | Camera pose from the ArUco tag |
| [camera-calibration.md](camera-calibration.md) | Calibrating the camera pose of the real arm |
| [real-arm-checklist.md](real-arm-checklist.md) | The first pick on the real arm, and the values to log |
| [lessons-learned.md](lessons-learned.md) | What went wrong while building it, and the rule that follows |

Setup, commands and troubleshooting are in the [README](../README.md). Pull request and board rules are in [CONTRIBUTING.md](../CONTRIBUTING.md).
