#!/usr/bin/env bash
# Replay gate (P8): a recorded run is played again (profile replay) and slam_toolbox maps
# live on it. Checks map, map -> odom and the replayed span -> p8_replay.json, plus an MCAP
# of what the live stack made of it. The source recording is only read.
set -euo pipefail

output_dir=${1:?Usage: check_replay.bash results/YYYY-MM-DD/run <recording below results/>}
source_bag=${2:?Usage: check_replay.bash results/YYYY-MM-DD/run <recording below results/>}
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
test -f "$repo/results/$source_bag/metadata.yaml" || { echo "no recording results/$source_bag" >&2; exit 2; }
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
domain=${GEORG_SIM_DOMAIN_ID:-30}
ctl="$repo/projectctl.bash"
run=(docker run --init --network pib-network -e "ROS_DOMAIN_ID=$domain" -v "$output_dir:/proof")

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    docker rm -f replay_probe >/dev/null 2>&1 || true
    for container in replay slam; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down replay >/dev/null 2>&1
}
trap cleanup EXIT

# the player waits 10 s (--delay) for SLAM, recorder and probe
GEORG_REPLAY_BAG="$source_bag" "$ctl" up replay
"${run[@]}" -d --name recorder --rm --stop-signal SIGINT --stop-timeout 10 replay \
    ros2 bag record -s mcap --use-sim-time -o /proof/bag --topics /clock /map /tf /tf_static \
    /merged_scan /odom/lidar /sim/ground_truth /plan /mission_status /safety/motion_decisions >/dev/null
"${run[@]}" -d --name replay_probe -v "$repo/results/$source_bag:/source:ro" \
    -v "$repo/packages/pkg_replay/validate/check_replay.py:/probe/check_replay.py:ro" -w /probe replay \
    python3 check_replay.py >/dev/null

status=$(docker wait replay_probe)
docker logs replay_probe >"$output_dir/probe.log" 2>&1
docker stop recorder >/dev/null
cat "$output_dir/p8_replay.json"
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p8_replay.mcap"
exit "$status"
