#!/usr/bin/env bash
# MuJoCo gate: in world 0744 Georg knocks a vase off the dining table and lifts his arm; JSON, PNGs, MCAP.
set -euo pipefail

output_dir=${1:?Usage: check_physics.bash results/YYYY-MM-DD/sim_vase_falls}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=interiorgs/0744_841599.yaml GEORG_CAMERAS=chest
domain=${GEORG_SIM_DOMAIN_ID:-30}

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras pib_bridge drive; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$repo/projectctl.bash" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$repo/projectctl.bash" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --topics /tf /tf_static /sim/objects /sim/ground_truth \
    /joint_states /cmd_vel /chest_camera/color/image_raw/compressed >/dev/null

docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" \
    -v "$repo/packages/pkg_sim/validate:/validate:ro" -w /validate \
    -v "$repo/packages/pkg_pib_model/pib_model/config/pib_poses.yaml:/pib_poses.yaml:ro" \
    sim_engine_mujoco bash -c 'source /ws/install/setup.bash && python3 check_physics.py /proof /pib_poses.yaml' \
    >"$output_dir/physics.log" 2>&1 || status=$?
docker stop recorder >/dev/null
cat "$output_dir/physics.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/$(basename "$output_dir").mcap"
exit "${status:-0}"
