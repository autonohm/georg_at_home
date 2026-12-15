#!/usr/bin/env bash
# P1 gate: a MolmoSpaces house with the unchanged stack (sim, SLAM, Nav2). Per seed: rates of
# lidar and cameras and one picture per camera; seed 1 also drives a tour over the room places
# and records the MCAP. Needs the assets: python3 -m georg_sim.molmo_world fetch (README).
set -euo pipefail

output_dir=${1:?Usage: check_molmo.bash results/YYYY-MM-DD/run}
house=${GEORG_MOLMO_HOUSE:-val_10}
places=(Kitchen Bedroom LivingRoom)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
export GEORG_CHEST_CAMERA=true
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro"
    -v "$repo/packages/pkg_sim/validate:/checks:ro")

stop_all() {
    docker stop p1_recorder >/dev/null 2>&1 || true
    for container in sim drive slam nav2; do
        docker logs "$container" >"$output_dir/${1}_$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap 'stop_all last' EXIT

for seed in 1 2; do
    world=Molmo_${house}_s${seed}
    export GEORG_MAP=$world.yaml
    # without the assets the camera renders plain map polygons
    scene=$(sed -n 's|^camera_scene: /root/molmo/||p' "$repo/packages/pkg_slam/maps/$world.yaml")
    test -f "$repo/packages/pkg_sim/assets/molmo/$scene" || { echo "camera scene missing: $scene"; exit 1; }
    "$repo/projectctl.bash" up sim
    "${ros_run[@]}" sim python3 /checks/check_cameras.py /proof "$world" || status=$?
    if [[ $seed == 1 ]]; then
        docker run -d --name p1_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
            --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
            ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom \
            /sim/ground_truth /cmd_vel /map /plan /merged_scan /oak/rgb/image_raw/compressed \
            /chest_camera/color/image_raw/compressed /chest_camera/color/camera_info \
            /navigate_to_pose/_action/status >/dev/null
        "${ros_run[@]}" nav2 python3 /checks/check_tour.py "/maps/$world.yaml" \
            "/proof/p1_molmo_tour.json" "${places[@]}" >"$output_dir/tour.log" 2>&1 || status=$?
        docker stop p1_recorder >/dev/null
    fi
    stop_all "$world"
done
trap - EXIT
cat "$output_dir"/*_sensors.json "$output_dir/p1_molmo_tour.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p1_molmo_tour.mcap"
exit "${status:-0}"
