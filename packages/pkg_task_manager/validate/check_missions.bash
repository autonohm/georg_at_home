#!/usr/bin/env bash
# P5 gate: every mission of list_missions runs in the sim, started per service; each must end as
# check_missions.py EXPECTED says. Before that the task_manager container is restarted in the
# middle of safety_test: Georg must stop and nothing may start again. Writes per-mission JSON, p5_missions.json and one MCAP.
set -euo pipefail

output_dir=${1:?Usage: check_missions.bash results/YYYY-MM-DD/run}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
here="$repo/packages/pkg_task_manager/validate"
ctl="$repo/projectctl.bash"
probe=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -e "PIB_BACKEND_DOMAIN_ID=$((domain + 1))" -v "$output_dir:/proof"
    -v "$here/check_safety.py:/probe/check_safety.py:ro"
    -v "$here/motion_samples.py:/probe/motion_samples.py:ro"
    -v "$here/check_missions.py:/probe/check_missions.py:ro"
    -v "$here/mission_watcher.py:/probe/mission_watcher.py:ro" -w /probe nav2)

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras drive slam nav2 task_manager pib_bridge gestures; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

wait_for_file() {
    for _ in $(seq 1800); do
        [[ -e "$1" ]] && return 0
        sleep 0.1
    done
    echo "timeout waiting for $1" >&2
    return 1
}

"$ctl" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom/lidar /sim/ground_truth \
    /cmd_vel /cmd_vel/nav /task_manager/heartbeat \
    /mission_runner/heartbeat /safety/velocity_lock /plan /mission_status \
    /navigate_to_pose/_action/status /speech/speak/_action/status \
    /audio/listen/_action/status >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${probe[@]}" python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

# first, while Georg is still at the start: safety_test has a long way to the desk
"${probe[@]}" python3 check_missions.py restart >"$output_dir/restart.probe.log" 2>&1 &
watch=$!
wait_for_file "$output_dir/restart.ready"
date +%s.%N >"$output_dir/restart.trigger"
docker restart task_manager >/dev/null
wait "$watch" || true

"${probe[@]}" python3 check_missions.py list >"$output_dir/missions.txt"
while read -r mission; do
    echo "mission $mission"
    "${probe[@]}" python3 check_missions.py run "$mission" 900 >"$output_dir/$mission.probe.log" 2>&1
done <"$output_dir/missions.txt"

docker stop recorder >/dev/null
"${probe[@]}" python3 check_missions.py report || status=$?
cat "$output_dir/p5_missions.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p5_missions.mcap"
exit "${status:-0}"
