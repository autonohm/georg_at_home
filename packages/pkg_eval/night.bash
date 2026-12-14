#!/usr/bin/env bash
# Night run (P8): all sim scenarios (pkg_eval config/scenarios.yaml) N times, each in its own
# world variant -> scenarios.csv, night.json. The recorder keeps a snapshot buffer and writes
# an MCAP only when a run fails (failed/). For the Windows task scheduler:
#   wsl.exe -d Ubuntu -- bash -lc '~/georg/packages/pkg_eval/night.bash'
set -euo pipefail

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
output_dir=${1:-$repo/results/$(date +%F)/night}
repeats=${2:-10}
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir" "$output_dir/worlds"
output_dir=$(realpath "$output_dir")
export GEORG_MAP=Arena.yaml
# the sim starts in the unchanged world; the runner adds the variants next to it
cp "$repo/packages/pkg_slam/maps/$GEORG_MAP" "$output_dir/worlds/"
export GEORG_SIM_WORLDS_DIR="$output_dir/worlds"
domain=${GEORG_SIM_DOMAIN_ID:-30}
ctl="$repo/projectctl.bash"
tm="$repo/packages/pkg_task_manager/validation"
run=(docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain"
    -e "PIB_BACKEND_DOMAIN_ID=$((domain + 1))" -v "$output_dir:/proof")

cleanup() {
    docker stop recorder >/dev/null 2>&1 || true
    for container in sim drive slam nav2 task_manager safety object_memory pib_bridge gestures; do
        docker logs "$container" >>"$output_dir/$container.log" 2>&1 || true
    done
    "$ctl" down sim >/dev/null 2>&1
}
trap cleanup EXIT

"$ctl" up sim
# 300 MB per topic buffer holds a whole run (scans ~0.15 MB/s)
"${run[@]}" -d --name recorder --stop-signal SIGINT --stop-timeout 10 nav2 \
    ros2 bag record -s mcap --snapshot-mode --max-cache-size 300000000 -o /proof/failed \
    --topics /tf /tf_static /odom /sim/ground_truth /merged_scan /map /cmd_vel/nav /plan \
    /mission_status /safety/motion_decisions /perception/detections >/dev/null
# Nav2 bringup sometimes aborts when TF comes late (REVIEW N4); do not wait forever
timeout 300 "${run[@]}" -v "$tm/check_safety.py:/probe/check_safety.py:ro" \
    -v "$tm/motion_samples.py:/probe/motion_samples.py:ro" -w /probe nav2 \
    python3 check_safety.py wait-nav2 >"$output_dir/wait_nav2.log" 2>&1

"${run[@]}" -v "$repo/packages/pkg_slam/maps:/maps:ro" -v "$output_dir/worlds:/worlds" \
    -v "$repo/packages/pkg_eval/scenario_run.py:/probe/scenario_run.py:ro" \
    -v "$tm/mission_watcher.py:/probe/mission_watcher.py:ro" \
    -v "$tm/motion_samples.py:/probe/motion_samples.py:ro" -w /probe evaluation \
    python3 scenario_run.py --repeats "$repeats" "${@:3}" >"$output_dir/probe.log" 2>&1 || status=$?
cat "$output_dir/night.json"
exit "${status:-0}"
