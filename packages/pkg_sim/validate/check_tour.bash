#!/usr/bin/env bash
# P2 gate: start profile sim headless, drive a tour over five Arena places, save JSON and MCAP.
set -euo pipefail

output_dir=${1:?Usage: check_tour.bash results/YYYY-MM-DD/run}
places=(Eingang Esstisch Sofa Schreibtisch Bett)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro"
    -v "$repo/packages/pkg_sim/validate/check_tour.py:/check_tour.py:ro" nav2)

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras drive slam nav2 pib_model task_manager; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$repo/projectctl.bash" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom/lidar /sim/ground_truth \
    /cmd_vel /cmd_vel/nav /map /plan /merged_scan \
    /navigate_to_pose/_action/status /navigate_to_pose/_action/feedback >/dev/null

"${ros_run[@]}" python3 /check_tour.py /maps/Arena.yaml /proof/p2_arena_tour.json "${places[@]}" \
    >"$output_dir/tour.log" 2>&1 || status=$?
docker stop recorder >/dev/null
cat "$output_dir/p2_arena_tour.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p2_arena_tour.mcap"
exit "${status:-0}"
