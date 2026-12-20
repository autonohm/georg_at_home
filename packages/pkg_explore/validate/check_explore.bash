#!/usr/bin/env bash
# Exploration gate (P9): sim with the unknown Arena, one explorer, coverage of the reachable
# area over time -> <out>/explore.json + explore.mcap.
#   packages/pkg_explore/validate/check_explore.bash results/<date>/p9_explore_frontier frontier [limit_s]
set -euo pipefail

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
output_dir=$1
explorer=$2  # frontier | lite
limit_s=${3:-600}
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
export ROS_DOMAIN_ID=$domain GEORG_SIM_MODE=true
ctl="$repo/projectctl.bash"
tm="$repo/packages/pkg_task_manager/validate"
explore=(docker compose -p georg -f "$repo/packages/pkg_explore/docker-compose.yaml"
    --profile "explore_$explorer")
run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof")

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    docker rm -f explore_probe >/dev/null 2>&1 || true
    for container in "explore_$explorer" sim_engine_mujoco sim_cameras slam nav2; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "${explore[@]}" down >/dev/null 2>&1 || true
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

# fresh map: the explorer must start in the unknown Arena
"$ctl" down sim >/dev/null 2>&1 || true
"$ctl" up sim
"${run[@]}" -d --name recorder --stop-signal SIGINT --stop-timeout 10 nav2 \
    ros2 bag record -s mcap -o /proof/explore --topics /tf /tf_static /sim/ground_truth \
    /map /cmd_vel/nav /plan /explore/frontiers /explore/selected_frontier \
    /exploration_complete >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${run[@]}" -v "$tm/check_safety.py:/probe/check_safety.py:ro" \
    -v "$tm/motion_samples.py:/probe/motion_samples.py:ro" -w /probe nav2 \
    python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

# probe first: it measures the reachable area, then the explorer starts on its signal
docker run -d --init --name explore_probe --network pib-network -e "ROS_DOMAIN_ID=$domain" \
    -e PYTHONPATH=/probe -v "$output_dir:/proof" -v "$repo/packages/pkg_sim/sim_worlds/sim_worlds:/probe/sim_worlds:ro" \
    -v "$repo/packages/pkg_slam/maps:/maps:ro" -v "$repo/packages/pkg_explore/validate:/probe/explore:ro" \
    -w /probe explore python3 explore/check_explore.py --explorer "$explorer" --limit-s "$limit_s" \
    >/dev/null
timeout 120 bash -c "until [ -e '$output_dir/probe.ready' ]; do sleep 1; done"
"${explore[@]}" up -d "explore_$explorer"
if [ "$explorer" = frontier ]; then
    # starts idle on purpose; this is the start command
    timeout 60 docker exec explore_frontier /ros_entrypoint.sh ros2 service call \
        /control_exploration frontier_exploration_ros2/srv/ControlExploration "{action: 1}" \
        >"$output_dir/start.log"
fi
touch "$output_dir/start"
status=$(docker wait explore_probe)
docker logs explore_probe >"$output_dir/probe.log" 2>&1
docker rm explore_probe >/dev/null
cat "$output_dir/explore.json"
exit "$status"
