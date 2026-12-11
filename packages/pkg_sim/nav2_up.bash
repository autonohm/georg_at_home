# Sourced by the sim gates. Nav2 aborts its bringup when the map frame of SLAM comes late (O16).
# nav2_up <log file>: wait until Nav2 is active, restart it once if the bringup aborted.
nav2_up() {
    local log=$1 since=0 line
    for attempt in 1 2; do
        line=$(timeout 300 bash -c "until docker logs --since $since nav2 2>&1 |
            grep -o -m1 'Managed nodes are active\|Aborting bringup'; do sleep 2; done") || true
        [[ $line == "Managed nodes are active" ]] && return 0
        echo "nav2 bringup ${line:-silent} (attempt $attempt)" | tee -a "$log"
        since=$(date +%s)
        docker restart nav2 >/dev/null
    done
    return 1
}
