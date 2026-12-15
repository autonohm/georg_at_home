#!/usr/bin/env bash
# P3 gate: palm targets for both arms in the sim (fake motors of pkg_pib_model), reach maps of
# both arms, pictures and MCAP. Needs the images body_kinematics and evaluation (matplotlib for the pictures).
set -euo pipefail

output_dir=${1:?Usage: check_arm.bash results/YYYY-MM-DD/run}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_body_kinematics/validate:/checks:ro")

stop_all() {
    docker stop p3_recorder reach_map_right reach_map_left >/dev/null 2>&1 || true
    for container in body_kinematics pib_model; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap stop_all EXIT

"$repo/projectctl.bash" up sim
docker run -d --name p3_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --include-hidden-topics --topics /tf /tf_static \
    /joint_states /pib/joint_states /arm/move_to_pose/_action/status \
    /arm/reach_map_right /arm/reach_map_left >/dev/null
"${ros_run[@]}" body_kinematics python3 /checks/check_arm.py /proof >"$output_dir/check.log" 2>&1 || status=$?
for side in right left; do
    "${ros_run[@]}" -d --name "reach_map_$side" body_kinematics ros2 launch body_kinematics reach_map.launch.py \
        "side:=$side" "export_pcd:=/proof/reach_map_$side.pcd" >/dev/null
    # the map tool keeps publishing after the export: stop it once the file is written
    timeout 1800 bash -c "until docker logs reach_map_$side 2>&1 | grep -q 'Saved map'; do
        sleep 5; done"
    docker logs "reach_map_$side" >"$output_dir/reach_map_$side.log" 2>&1
    docker stop "reach_map_$side" >/dev/null
done
trap - EXIT
stop_all
docker run --rm -v "$output_dir:/proof" -v "$repo/packages/pkg_body_kinematics/validate:/checks:ro" evaluation \
    python3 /checks/render_arm.py /proof
python3 -c "import json, sys; r = json.load(open(sys.argv[1])); print('ok', r['ok']); \
[print(t['name'], t['check_reach'], t.get('position_error_m', ''), t['ok']) for t in r['targets']]" \
    "$output_dir/p3_arm.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p3_arm.mcap"
exit "${status:-0}"
