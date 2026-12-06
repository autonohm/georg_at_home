# Open issues

Branch `taskmanager_rai`. IDs: **E** environment, **T** task manager, **G** gestures,
**V** voice, **N** navigation, **S** stack. Status `open`, `done` or `info`.

## Environment

| ID | Issue | Status |
| --- | --- | --- |
| E1 | Docker Desktop on the development Mac does not answer (`~/.docker/run/docker.sock` ping times out, backend process up for 10+ days). Restarting it would stop every container on that Mac, so it was not touched. Sim runs on the Mac use the pixi environment instead (`dev/macos`). | open – Lenny: restart Docker Desktop on the Mac if Docker runs are wanted there |
| E2 | Plan target is the Windows PC (Docker Desktop + WSL2, GTX 1080 Ti). The containers were not built or run there during this work. | open – first run on the PC: `docs/rai/STATUS.md` "Was Lenny prüfen sollte" |

## Found during the inventory (P0)

| ID | Issue | Status |
| --- | --- | --- |
| T1 | `Gesture` task sets goal fields `gesture`, `camera_vector` that `PibGesturesInterface` does not have → AttributeError at run time | open – P3/P4 |
| T2 | `Listening` task uses `Listen` whose import is commented out → NameError | open – removed in P4 (replaced by `Listen`) |
| T3 | `FaceTracking` mission: `If(lambda s: str(x).find("yes") is not None)` is always true | open – P4 |
| T4 | Mission 2 (`Test_Mapping`) returns `0` instead of a task list | open – dropped in P4 |
| T5 | `wait_for_action_result` waits forever for a lost goal response and for the cancel confirmation | open – P1 |
| T6 | SIGTERM (`docker stop`) is not handled: the running Nav2 goal keeps driving | open – P1 |
| T7 | Launch file also starts `task_manager_bt` (py_trees variant) | open – P4 |
| G1 | FaceFollow: client uses `pib_facefollow_interface`, server offers `face_follow_interface`; server is not started by any launch file | open – P3 |
| S1 | Base image clones `georg_interfaces` and pib-backend `datatypes` unpinned (`main`) | open – P3 |
| S2 | `pib-audio/src/datatypes` is a second package named `datatypes` (clashes with pib-backend's) | open – removed in P4 |
