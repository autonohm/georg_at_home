#!/usr/bin/env bash
# P4 gate: the rebuilt RoboCup@Home arena (THOR furniture) with the unchanged stack (sim, SLAM,
# Nav2). Overview pictures of the scene, rates and pictures of lidar and cameras, a tour over the
# arena places with MCAP. Needs the scene: python3 -m georg_sim.arena_world (README).
set -euo pipefail

output_dir=${1:?Usage: check_arena.bash results/YYYY-MM-DD/run}
world=Arena_AtHome_thor
# every place of Arena_AtHome.yaml; Bett and Kleiderschrank lie behind the 0.69 m bedroom door
places=(Sofa Wohnzimmertisch Esstisch Kuehlschrank Waschmaschine Spuelmaschine Spuele Mitte
    Tuer2 Bett Kleiderschrank Tuer1)
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
export GEORG_MAP=$world.yaml GEORG_CHEST_CAMERA=true
# without the assets the camera renders plain map polygons
scene=$(sed -n 's|^camera_scene: /root/molmo/||p' "$repo/packages/pkg_slam/maps/$world.yaml")
test -f "$repo/packages/pkg_sim/assets/molmo/$scene" || { echo "camera scene missing: $scene"; exit 1; }
ros_run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro"
    -v "$repo/packages/pkg_sim:/checks:ro")

stop_all() {
    docker stop p4_recorder >/dev/null 2>&1 || true
    for container in sim drive slam nav2; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap stop_all EXIT

# Nav2 aborts its bringup when the map frame of SLAM comes late (O16): restart it once
nav2_up() {
    local since=0 line
    for attempt in 1 2; do
        line=$(timeout 300 bash -c "until docker logs --since $since nav2 2>&1 |
            grep -o -m1 'Managed nodes are active\|Aborting bringup'; do sleep 2; done") || true
        [[ $line == "Managed nodes are active" ]] && return 0
        echo "nav2 bringup ${line:-silent} (attempt $attempt)" | tee -a "$output_dir/nav2_restarts.log"
        since=$(date +%s)
        docker restart nav2 >/dev/null
    done
    return 1
}

docker run --rm -e MUJOCO_GL=egl -v "$output_dir:/proof" -v "$repo/packages/pkg_slam/maps:/maps:ro" \
    -v "$repo/packages/pkg_sim:/checks:ro" -v "$repo/packages/pkg_sim/assets/molmo:/root/molmo:ro" \
    sim python3 /checks/check_arena_views.py "/maps/$world.yaml" /proof
"$repo/projectctl.bash" up sim
status=0
"${ros_run[@]}" sim python3 /checks/check_cameras.py /proof "$world" || status=$?
nav2_up
docker run -d --name p4_recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /odom /sim/ground_truth \
    /cmd_vel /map /plan /merged_scan /oak/rgb/image_raw/compressed \
    /chest_camera/color/image_raw/compressed /navigate_to_pose/_action/status >/dev/null
# check_tour waits for Nav2 without a limit; Nav2 aborts its bringup when SLAM is late (p4_arena_2)
timeout 2400 "${ros_run[@]}" nav2 python3 /checks/check_tour.py "/maps/$world.yaml" \
    /proof/p4_arena_tour.json "${places[@]}" >"$output_dir/tour.log" 2>&1 || status=$?
stop_all
trap - EXIT
cat "$output_dir/${world}_sensors.json" "$output_dir/p4_arena_tour.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p4_arena_tour.mcap"
exit "$status"
