#!/usr/bin/env bash
# Agent gates: the RAI agent (Ollama on the host) solves instructions in the sim.
# check_agent (P6): mode rules, three instructions by tool calls and motion, a cancel while
# driving -> p6_agent.json. check_find (P7): "Finde die Flasche" -> p7_find.json.
# One MCAP with the L4 decisions (safety/motion_decisions) next to the JSON.
set -euo pipefail

output_dir=${1:?Usage: check_agent.bash results/YYYY-MM-DD/run [check_agent|check_find]}
probe_name=${2:-check_agent}
case "$probe_name" in
    check_agent) report=p6_agent ;;
    check_find) report=p7_find ;;
    *) echo "unknown probe $probe_name" >&2; exit 2 ;;
esac
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
here="$repo/packages/pkg_task_manager/validate"
ctl="$repo/projectctl.bash"
run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -e "PIB_BACKEND_DOMAIN_ID=$((domain + 1))" -v "$output_dir:/proof"
    -v "$repo/packages/pkg_slam/maps:/maps:ro" -v "$here/check_safety.py:/probe/check_safety.py:ro"
    -v "$here/motion_samples.py:/probe/motion_samples.py:ro"
    -v "$here/$probe_name.py:/probe/$probe_name.py:ro"
    -v "$here/mission_watcher.py:/probe/mission_watcher.py:ro" -w /probe)
# the task manager image knows every georg interface; Nav2's simple commander is only in nav2
probe=("${run[@]}" task_manager)

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras drive slam nav2 task_manager safety object_memory pib_bridge gestures; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$ctl" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom/lidar /sim/ground_truth /merged_scan \
    /cmd_vel /cmd_vel/nav /task_manager/heartbeat \
    /mission_runner/heartbeat /safety/velocity_lock /plan /mission_status \
    /safety/motion_decisions /navigate_to_pose/_action/status \
    /speech/speak/_action/status >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${run[@]}" nav2 python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

"${probe[@]}" python3 "$probe_name.py" >"$output_dir/probe.log" 2>&1 || status=$?
docker stop recorder >/dev/null
cat "$output_dir/$report.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/$report.mcap"
exit "${status:-0}"
