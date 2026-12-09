#!/usr/bin/env bash
# P6 gate: the RAI agent (Ollama on the host) solves instructions in the sim. Checks the mode
# rules, three instructions by their tool calls and motion, and a cancel while the agent drives.
# Writes p6_agent.json and one MCAP with the L4 decisions (safety/motion_decisions).
set -euo pipefail

output_dir=${1:?Usage: check_agent.bash results/YYYY-MM-DD/run}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
here="$repo/packages/pkg_task_manager"
ctl="$repo/projectctl.bash"
probe=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -e "PIB_BACKEND_DOMAIN_ID=$((domain + 1))" -v "$output_dir:/proof"
    -v "$here/check_safety.py:/probe/check_safety.py:ro"
    -v "$here/motion_samples.py:/probe/motion_samples.py:ro"
    -v "$here/check_agent.py:/probe/check_agent.py:ro"
    -v "$here/mission_watcher.py:/probe/mission_watcher.py:ro" -w /probe nav2)

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim drive slam nav2 task_manager safety pib_bridge gestures; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$ctl" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom /sim/ground_truth \
    /cmd_vel /cmd_vel/nav /vel_locks/task_manager /plan /mission_status \
    /safety/motion_decisions /navigate_to_pose/_action/status \
    /speech/speak/_action/status >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${probe[@]}" python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

"${probe[@]}" python3 check_agent.py >"$output_dir/probe.log" 2>&1 || status=$?
docker stop recorder >/dev/null
cat "$output_dir/p6_agent.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p6_agent.mcap"
exit "${status:-0}"
