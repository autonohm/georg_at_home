#!/usr/bin/env bash
# P3 gate: the task manager drives a mission in the Arena; "docker stop task_manager" (SIGINT,
# goal is cancelled) and "docker pause task_manager" (heartbeat stops, twist_mux blocks Nav2)
# must each make Georg brake within 1 s. Writes per-scenario JSON, p3_safety.json and one MCAP.
set -euo pipefail

output_dir=${1:?Usage: check_safety.bash results/YYYY-MM-DD/run}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
ctl="$repo/projectctl.bash"
probe=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_task_manager/validate/check_safety.py:/check_safety.py:ro"
    -v "$repo/packages/pkg_task_manager/validate/motion_samples.py:/motion_samples.py:ro"
    nav2 python3 /check_safety.py)

cleanup() {
    docker unpause task_manager >/dev/null 2>&1 || true
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras drive slam nav2 task_manager; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    # one-off containers from "projectctl run" are not removed by "down"
    docker rm -f task_manager >/dev/null 2>&1 || true
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

wait_for_file() {
    for _ in $(seq 1200); do
        [[ -e "$1" ]] && return 0
        sleep 0.1
    done
    echo "timeout waiting for $1" >&2
    return 1
}

# name, docker command that ends or freezes the task manager
scenario() {
    docker logs task_manager >>"$output_dir/task_manager.log" 2>&1 || true
    docker rm -f task_manager >/dev/null
    "$ctl" run sim -d --no-deps --name task_manager task_manager >/dev/null
    # the task manager starts idle; ros2 service call waits until the service is there
    docker exec task_manager bash -c "source /ws/install/setup.bash && ros2 service call \
        /start_mission georg_task_manager_msgs/srv/StartMission '{mission_id: safety_test}'" \
        >>"$output_dir/$1.start.log"
    docker inspect -f '{{.Name}} stop signal {{.Config.StopSignal}}, timeout {{.Config.StopTimeout}}' \
        task_manager >>"$output_dir/task_manager_container.txt"
    # measure signals ready once Georg drives faster than 0.25 m/s
    "${probe[@]}" measure "$1" >"$output_dir/$1.probe.log" 2>&1 &
    local measure=$!
    wait_for_file "$output_dir/$1.ready"
    date +%s.%N >"$output_dir/$1.trigger"
    docker "$2" task_manager >/dev/null
    wait "$measure" || true
    docker unpause task_manager >/dev/null 2>&1 || true
}

"$ctl" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom/lidar /sim/ground_truth \
    /cmd_vel /cmd_vel/limiter /cmd_vel/nav /task_manager/heartbeat \
    /mission_runner/heartbeat /safety/velocity_lock /plan \
    /navigate_to_pose/_action/status >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${probe[@]}" wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

scenario docker_stop stop
scenario docker_pause pause

docker stop recorder >/dev/null
"${probe[@]}" report docker_stop docker_pause || status=$?
cat "$output_dir/p3_safety.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p3_safety.mcap"
exit "${status:-0}"
