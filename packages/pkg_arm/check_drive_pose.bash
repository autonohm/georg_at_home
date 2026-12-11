#!/usr/bin/env bash
# P5 gate: arms in the drive pose, the Nav2 footprint follows them (footprint node of pkg_arm),
# Georg drives through the 0.69 m bedroom door of the P4 arena to the bed. MCAP with footprint.
# Needs the images arm and pib_model of this branch and the arena scene (pkg_sim README).
set -euo pipefail

output_dir=${1:?Usage: check_drive_pose.bash results/YYYY-MM-DD/run}
world=Arena_AtHome_thor
# Kleiderschrank stays out: its place is 0.18 m from the wall, less than half of any footprint
places=(Mitte Tuer2 Bett Tuer1)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
export GEORG_MAP=$world.yaml GEORG_ARM_FOOTPRINT=true
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro")
source "$repo/packages/pkg_sim/nav2_up.bash"

stop_all() {
    docker stop p5_recorder >/dev/null 2>&1 || true
    for container in sim slam nav2 arm pib_model; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap stop_all EXIT

"$repo/projectctl.bash" up sim
nav2_up "$output_dir/nav2_restarts.log"
docker run -d --name p5_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom /sim/ground_truth \
    /cmd_vel /map /plan /merged_scan /joint_states /local_costmap/published_footprint \
    /local_costmap/costmap /navigate_to_pose/_action/status >/dev/null
status=0
"${ros_run[@]}" -v "$repo/packages/pkg_arm:/checks:ro" arm python3 /checks/check_drive_pose.py \
    /proof/p5_drive_pose.json >"$output_dir/drive_pose.log" 2>&1 || status=$?
timeout 1200 "${ros_run[@]}" -v "$repo/packages/pkg_sim:/checks:ro" nav2 python3 \
    /checks/check_tour.py "/maps/$world.yaml" /proof/p5_tour.json "${places[@]}" \
    >"$output_dir/tour.log" 2>&1 || status=$?
stop_all
trap - EXIT
cat "$output_dir/p5_drive_pose.json" "$output_dir/p5_tour.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p5_drive_pose.mcap"
exit "$status"
