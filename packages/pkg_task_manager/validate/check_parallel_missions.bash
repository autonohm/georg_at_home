#!/usr/bin/env bash
# Prove runtime XML edits, parallel tasks and Nav2 cancellation in an isolated Arena stack.
set -euo pipefail

output_dir=${1:?Usage: check_parallel_missions.bash results/YYYY-MM-DD/run}
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd "$here/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MISSIONS_DIR="$output_dir/missions"
mkdir "$GEORG_MISSIONS_DIR"
export ROS_DOMAIN_ID=${GEORG_MISSION_PROOF_DOMAIN_ID:-73}
[[ "$ROS_DOMAIN_ID" =~ ^[1-9][0-9]{0,2}$ ]] && (( ROS_DOMAIN_ID < 231 ))
export PIB_BACKEND_DOMAIN_ID=$((ROS_DOMAIN_ID + 1))
export GEORG_SIM_MODE=true GEORG_MAP=Arena.yaml GEORG_SIMULATOR=sim2d GEORG_CHEST_CAMERA=false
export GEORG_PERCEPTION=sim_coordinates GEORG_LOCAL_AUDIO=false GEORG_PROFILE=sim
task_image=${GEORG_MISSION_PROOF_TASK_IMAGE:-task_manager}
drive_image=${GEORG_MISSION_PROOF_DRIVE_IMAGE:-drive}
runner_image=${GEORG_MISSION_PROOF_RUNNER_IMAGE:-mission_runner}
project="georg_mission_proof_$$"
stack=(docker compose -p "$project" -f "$output_dir/compose.json" --profile sim)
network="${project}_pib-network"

docker compose --project-directory "$repo" -f "$repo/compose.yaml" --profile sim config --format json |
    python3 -c '
import json, re, sys
from pathlib import Path

config = json.load(sys.stdin)
services = ("sim", "pib_model", "drive", "slam", "nav2", "safety", "pib_bridge", "mission_runner", "task_manager")
config["services"] = {name: config["services"][name] for name in services}
config["services"]["task_manager"]["image"] = sys.argv[1]
config["services"]["drive"]["image"] = sys.argv[2]
config["services"]["mission_runner"]["image"] = sys.argv[3]
for service in config["services"].values():
    for field in ("container_name", "ports", "build"):
        service.pop(field, None)
config["networks"]["pib-network"].pop("name", None)
probe = {"type": "bind", "source": sys.argv[4], "target": "/probe", "read_only": True}
proof = {"type": "bind", "source": sys.argv[5], "target": "/proof"}
config["services"]["task_manager"].setdefault("volumes", []).extend([probe, proof])
# The loaded sim missed the 20 ms Nav2 planner acknowledgements during replanning.
nav2_params = Path(sys.argv[6]) / "packages/pkg_nav2/config/parameters/nav2_params.yaml"
params = re.sub(r"(?m)^    default_cancel_timeout:.*\n", "", nav2_params.read_text())
params, replaced = re.subn(r"(?m)^    default_server_timeout:.*$",
                           "    default_server_timeout: 1000\n    default_cancel_timeout: 1000", params)
assert replaced == 1, "expected one Nav2 action acknowledgement timeout"
nav2_proof = Path(sys.argv[5]) / "nav2_params.yaml"
nav2_proof.write_text(params)
config["services"]["nav2"].setdefault("volumes", []).extend([
    probe, {"type": "bind", "source": str(nav2_proof),
            "target": "/config/parameters/nav2_params.yaml", "read_only": True}
])
json.dump(config, sys.stdout, indent=2)
' "$task_image" "$drive_image" "$runner_image" "$here" "$output_dir" "$repo" > "$output_dir/compose.json"

cleanup() {
    docker kill --signal SIGINT "${project}_recorder" "${project}_speech" >/dev/null 2>&1 || true
    "${stack[@]}" logs --no-color >"$output_dir/stack.log" 2>&1 || true
    "${stack[@]}" down >/dev/null 2>&1 || true
}
trap cleanup EXIT
"${stack[@]}" up -d --no-build --pull never sim pib_model drive slam safety pib_bridge task_manager

timeout 180 "${stack[@]}" exec -T task_manager /ros_entrypoint.sh python3 - >"$output_dir/wait_tf.log" 2>&1 <<'PYTHON'
import time
import rclpy
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener

rclpy.init()
node = rclpy.create_node("mission_proof_tf")
buffer = Buffer()
listener = TransformListener(buffer, node)
deadline = time.monotonic() + 85
while not buffer.can_transform("map", "base_link", Time()):
    assert time.monotonic() < deadline, "map -> base_link unavailable"
    rclpy.spin_once(node, timeout_sec=0.25)
rclpy.shutdown()
PYTHON
"${stack[@]}" up -d --no-build --pull never nav2
timeout 180 "${stack[@]}" exec -T --workdir /probe nav2 \
    /ros_entrypoint.sh python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

snapshot() {
    for service in mission_runner task_manager; do
        docker inspect --format '{{.Id}} {{.State.StartedAt}} {{.Image}}' "$("${stack[@]}" ps -q "$service")"
    done
}

snapshot >"$output_dir/containers_before.txt"
docker run -d --name "${project}_recorder" --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network "$network" -e ROS_DOMAIN_ID -v "$output_dir:/proof" "$task_image" \
    ros2 bag record -s mcap -o /proof/bag --include-hidden-topics --topics \
    /mission_status /task_manager/task_events /safety/motion_decisions /odom/lidar /sim/ground_truth \
    /navigate_to_pose/_action/status /speech/speak/_action/status >/dev/null
docker run -d --name "${project}_speech" --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network "$network" -e "ROS_DOMAIN_ID=$PIB_BACKEND_DOMAIN_ID" -v "$output_dir:/proof" "$task_image" \
    ros2 bag record -s mcap -o /proof/speech --topics /fake_pib_backend/spoken >/dev/null

timeout 240 "${stack[@]}" exec -T --workdir /probe -e "PIB_BACKEND_DOMAIN_ID=$PIB_BACKEND_DOMAIN_ID" \
    task_manager /ros_entrypoint.sh python3 check_parallel_missions.py 2>&1 | tee "$output_dir/probe.log"

cat "$output_dir/parallel_missions.json"
snapshot >"$output_dir/containers_after.txt"
cmp "$output_dir/containers_before.txt" "$output_dir/containers_after.txt"
docker kill --signal SIGINT "${project}_recorder" "${project}_speech" >/dev/null
timeout 90 bash -c 'until [[ -s "$1" && -s "$2" ]]; do sleep 0.2; done' \
    _ "$output_dir/bag/metadata.yaml" "$output_dir/speech/metadata.yaml"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/parallel_missions.mcap"
