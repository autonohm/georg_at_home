#!/usr/bin/env bash
# P2 gate: the InteriorGS apartment 0744 with GEORG_PERCEPTION=camera. Georg drives to the kitchen
# counter and the coffee table and finds our objects only with YOLO on the chest camera; JSON with recall and position
# errors, the image with the most boxes, the costmap with the objects and the MCAP.
# The check runs in the evaluation image: it has nav2_msgs and georg_perception_msgs/ListObjects.
set -euo pipefail

output_dir=${1:?Usage: check_object_detection.bash results/YYYY-MM-DD/run}
world=${GEORG_P2_WORLD:-interiorgs/0744_841599}
# x,y,yaw [m, m, rad]: in front of the kitchen counter (apples, bowls), of the coffee table (cup)
waypoints=(-1.7,-6.25,3.1416 5.055,-2.649,-1.5708)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
export GEORG_MAP=$world.yaml GEORG_CHEST_CAMERA=true GEORG_PERCEPTION=camera
# without the splat the camera renders plain map polygons and YOLO sees nothing
splat=$(sed -n 's|^camera_splat: /root/interiorgs/||p' "$repo/packages/pkg_slam/maps/$world.yaml")
docker run --rm -v georg_interiorgs:/root/interiorgs:ro evaluation test -f "/root/interiorgs/$splat" ||
    { echo "splat missing: $splat (pkg_sim README, InteriorGS)"; exit 1; }

stop_all() {
    docker stop p2_recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras slam nav2 object_memory object_detection; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap stop_all EXIT

"$repo/projectctl.bash" up sim
docker run -d --name p2_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom /sim/ground_truth \
    /cmd_vel /map /plan /merged_scan /global_costmap/costmap /chest_camera/color/image_raw/compressed \
    /chest_camera/color/camera_info /yolo/chest/debug_image/compressed /perception/detections \
    /perception/objects_cloud /navigate_to_pose/_action/status >/dev/null
status=0
docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain" \
    -e PYTHONPATH=/sim_checks:/checks/object_detection -v "$output_dir:/proof" \
    -v "$repo/packages/pkg_slam/maps:/maps:ro" -v "$repo/packages/pkg_sim/validate:/sim_checks:ro" \
    -v "$repo/packages/pkg_object_detection:/checks:ro" evaluation \
    python3 /checks/validate/check_object_detection.py "/maps/$world.yaml" /proof "${waypoints[@]}" \
    >"$output_dir/survey.log" 2>&1 || status=$?
stop_all
trap - EXIT
cat "$output_dir/p2_object_detection.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p2_object_detection.mcap"
exit "$status"
