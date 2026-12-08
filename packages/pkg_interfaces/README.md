# pkg_interfaces

All `.msg`/`.srv`/`.action` of the project. Built into the base image
(`packages/docker_base_image`), so every container has them. No container of its own (`PKG_IGNORE`).

Owner: Lenny Kossyk

| ROS package | Content | Used by |
|---|---|---|
| `georg_examples_msgs` | `Countdown.action` | `pkg_examples` |

After changing an interface: `./projectctl.bash build_base_image`, then rebuild the containers that use it.
