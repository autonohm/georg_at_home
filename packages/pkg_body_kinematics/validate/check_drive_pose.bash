#!/usr/bin/env bash
# P5 gate: arms in the drive pose, the Nav2 footprint follows them (footprint node of pkg_body_kinematics).
# Per world: footprint before/after pib/pose fahren, then a tour through the narrow places – the
# 0.69 m bedroom door of the P4 arena and the doors of the InteriorGS apartment 0744 – with MCAP.
# Needs the images body_kinematics and pib_model of this branch and the InteriorGS data (pkg_sim README).
set -euo pipefail

output_dir=${1:?Usage: check_drive_pose.bash results/YYYY-MM-DD/run}
# the P4 tour (the SLAM map grows on the way, a goal outside it fails at once) without Kleiderschrank:
# its place is 0.18 m from the wall, less than half of any footprint
arena_places=(Sofa Wohnzimmertisch Esstisch Kuehlschrank Waschmaschine Spuelmaschine Spuele Mitte
    Tuer2 Bett Tuer1)
house_places=(Kitchen Bedroom LivingRoom)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
export GEORG_ARM_FOOTPRINT=true
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro")
source "$repo/packages/pkg_sim/validate/nav2_up.bash"

stop_all() {
    docker stop p5_recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras slam nav2 body_kinematics pib_model; do
        docker logs "$container" >"$output_dir/${1}_$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap 'stop_all last' EXIT

# drive_world <world> <places...>: drive pose, footprint check and tour; writes <name>_*.json
drive_world() {
    local world=$1 name=${1##*/} status=0
    shift
    GEORG_MAP=$world.yaml "$repo/projectctl.bash" up sim
    nav2_up "$output_dir/nav2_restarts.log"
    docker run -d --name p5_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
        --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
        ros2 bag record -s mcap -o "/proof/bag_$name" --include-hidden-topics --topics /tf \
        /tf_static /odom/lidar /sim/ground_truth /cmd_vel/nav /map /plan /merged_scan /joint_states \
        /local_costmap/published_footprint /local_costmap/costmap \
        /navigate_to_pose/_action/status >/dev/null
    "${ros_run[@]}" -v "$repo/packages/pkg_body_kinematics/validate:/checks:ro" body_kinematics python3 /checks/check_drive_pose.py \
        "/proof/${name}_drive_pose.json" >"$output_dir/${name}_drive_pose.log" 2>&1 || status=$?
    timeout 2400 "${ros_run[@]}" -v "$repo/packages/pkg_sim/validate:/checks:ro" nav2 python3 \
        /checks/check_tour.py "/maps/$world.yaml" "/proof/${name}_tour.json" "$@" \
        >"$output_dir/${name}_tour.log" 2>&1 || status=$?
    stop_all "$name"
    ln -s "bag_$name/bag_${name}_0.mcap" "$output_dir/p5_$name.mcap"
    return "$status"
}

status=0
drive_world Arena_AtHome "${arena_places[@]}" || status=$?
drive_world interiorgs/0744_841599 "${house_places[@]}" || status=$?
trap - EXIT
cat "$output_dir"/*_drive_pose.json "$output_dir"/*_tour.json
exit "$status"
