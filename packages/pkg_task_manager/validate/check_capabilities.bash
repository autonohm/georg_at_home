#!/usr/bin/env bash
# P4 gate: every capability the task manager will use, once in the Arena simulation, cancel
# included: speak and listen (pib_bridge -> fake pib-backend), poses (fake pib motors), face
# follow (pkg_gestures), detect and locate (sim_perception). Writes p4_capabilities.json and
# one MCAP.
set -euo pipefail

output_dir=${1:?Usage: check_capabilities.bash results/YYYY-MM-DD/run}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
domain=${GEORG_SIM_DOMAIN_ID:-30}
ctl="$repo/projectctl.bash"

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim_engine_mujoco sim_cameras nav2 pib_bridge pib_model gestures task_manager; do
        docker logs "$container" >"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$ctl" up sim
docker run -d --name recorder --rm --init --stop-signal SIGINT --stop-timeout 10 \
    --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" nav2 \
    ros2 bag record -s mcap -o /proof/bag --include-hidden-topics --topics /tf /tf_static \
    /sim/ground_truth /joint_states /speech/speak/_action/status /audio/listen/_action/status \
    /pib/pose/_action/status /pib/pose/_action/feedback /perception/locate_object/_action/status \
    /face_follow_interface/_action/status \
    /navigate_to_pose/_action/status /rosout >/dev/null
docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof" \
    -v "$repo/packages/pkg_task_manager/validate/check_capabilities.py:/check_capabilities.py:ro" \
    nav2 python3 /check_capabilities.py | tee "$output_dir/probe.log" || status=$?
docker stop recorder >/dev/null
cat "$output_dir/p4_capabilities.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p4_capabilities.mcap"
exit "${status:-0}"
