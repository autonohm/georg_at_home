# pkg_interfaces

All `.msg`/`.srv`/`.action` of the project. Built into the base image
(`packages/docker_base_image`), so every container has them. No container of its own (`PKG_IGNORE`).

Owner: Lenny Kossyk

| ROS package | Content | Used by |
|---|---|---|
| `georg_arm_msgs` | `Reach.msg`, `CheckReach.srv`, `MoveArm.action` | `pkg_body_kinematics` |
| `georg_examples_msgs` | `Countdown.action` | `pkg_examples` |
| `georg_gesture_msgs` | `PibGesturesInterface`, `PibFaceFollowInterface`, `PibPose` actions | `pkg_task_manager`, `pkg_pib_model` |
| `georg_safety_msgs` | `MotionDecision.msg` | `pkg_safety`, `pkg_task_manager` |
| `georg_perception_msgs` | `Detect.srv`, `ListObjects.srv`, `DescribeScene.srv`, `LocateObject.action` | `pkg_sim`, `pkg_object_memory`, `pkg_object_detection`, `pkg_task_manager`, `pkg_mission_runner` |
| `georg_sim_msgs` | `ResetSim.action`, `SetObject.srv` | `pkg_sim` |
| `georg_speech_msgs` | `Speak`, `Listen` actions | `pkg_pib_bridge`, `pkg_task_manager` |
| `georg_task_manager_msgs` | `StartMission`, `CancelMission`, `ListMissions`, `SetMode`, `Instruct`, `GetPlacePose` services, `MissionStatus`, `TaskEvent` | `pkg_task_manager`, `pkg_mission_runner` |

After changing an interface: `./projectctl.bash build_base_image`, then rebuild the containers that use it.
