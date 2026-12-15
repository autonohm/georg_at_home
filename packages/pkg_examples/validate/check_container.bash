#!/usr/bin/env bash
# Verify the installed ROS example nodes and save the proof from this run.
set -euo pipefail

output_dir=${1:?Usage: check_container.bash results/YYYY-MM-DD/run}
mkdir -p "$(dirname "$output_dir")"
mkdir "$output_dir"
output_dir=$(realpath "$output_dir")
package_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
sed 's/max_reach_m: 0.6/max_reach_m: 0.42/' "$package_dir/examples/config/params.yaml" \
    >"$output_dir/params.yaml"
container=$(docker run --detach --init --network none --stop-signal SIGINT --stop-timeout 5 \
    -e ROS_DOMAIN_ID=42 -v "$output_dir:/proof" \
    -v "$output_dir/params.yaml:/ws/install/examples/share/examples/config/params.yaml:ro" examples)
trap 'docker rm -f "$container" >/dev/null' EXIT

docker exec -i "$container" /ros_entrypoint.sh bash -se <<'ROS'
set -eu
namespace=/georg/examples
action="$namespace/countdown"
timeout --preserve-status -s INT -k 5 45 ros2 bag record -s mcap -o /proof/bag --include-hidden-topics --topics \
    "$namespace/object_position" "$namespace/grasp_hand" \
    "$action/_action/feedback" "$action/_action/status" >/proof/recorder.log 2>&1 &
recorder=$!
trap 'kill -INT "$recorder"; wait "$recorder"' EXIT
timeout 15 bash -c 'until grep -Fq "Subscribed to topic" /proof/recorder.log; do
    kill -0 "$1" && sleep 0.1 || exit 1
done' _ "$recorder"

timeout 15 ros2 topic echo --once "$namespace/grasp_hand" std_msgs/msg/String >/proof/hand.log &
listener=$!
timeout 15 ros2 topic pub -r 4 "$namespace/object_position" geometry_msgs/msg/Point \
    '{x: 0.3, y: 0.1, z: 0.0}' >/proof/position.log &
publisher=$!
wait "$listener"
kill "$publisher"
timeout 10 ros2 param get "$namespace/grasp_hand_selector" max_reach_m >/proof/parameter.log
grep -Fx 'Double value is: 0.42' /proof/parameter.log
grep -Fx 'data: left' /proof/hand.log

timeout 15 ros2 action send_goal "$action" georg_examples_msgs/action/Countdown \
    '{start: 2}' --feedback >/proof/success.log
grep -F 'Goal finished with status: SUCCEEDED' /proof/success.log

timeout --preserve-status -s INT 7 ros2 run examples countdown_client_node --ros-args \
    -r "__ns:=$namespace" -r __node:=cancel_probe -p start:=1 -p cancel_after_s:=0.5 >/proof/cancel.log 2>&1
grep -F 'Goal canceled, remaining=1' /proof/cancel.log
ROS

docker stop "$container" >/dev/null
test "$(docker inspect --format '{{.State.ExitCode}}' "$container")" = 0
docker logs "$container" >"$output_dir/launch.log" 2>&1
test "$(grep -c 'process has finished cleanly' "$output_dir/launch.log")" = 3
test -s "$output_dir/bag/bag_0.mcap"
ln -s bag/bag_0.mcap "$output_dir/p1_examples.mcap"
printf '%s\n' '{"topic":"left","max_reach_m":0.42,"action":"succeeded","cancel":"canceled","sigint":"clean"}' \
    >"$output_dir/p1_examples.json"
