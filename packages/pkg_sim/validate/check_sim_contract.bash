#!/usr/bin/env bash
# Check the running sim (projectctl up sim) against pkg_sim/sim_contract.yaml; breaks go to stdout and the log.
set -euo pipefail

output_dir=${1:?Usage: check_sim_contract.bash results/YYYY-MM-DD/run [engine node ...]}
shift
engine_nodes=("$@")
[ ${#engine_nodes[@]} -gt 0 ] || engine_nodes=(georg_sim sim_objects fake_pib_motors)  # the engine today
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
domain=${GEORG_SIM_DOMAIN_ID:-30}
docker inspect sim >/dev/null 2>&1 || { echo "sim is not running: projectctl.bash up sim" >&2; exit 2; }
mkdir -p "$output_dir"

docker run --rm --init --network pib-network -e "ROS_DOMAIN_ID=$domain" \
    -v "$repo/packages/pkg_sim/validate:/validate:ro" -v "$repo/packages/pkg_sim/sim_contract.yaml:/sim_contract.yaml:ro" \
    -w /validate "$(docker inspect sim --format '{{.Config.Image}}')" \
    bash -c 'source /ws/install/setup.bash && python3 check_sim_contract.py /sim_contract.yaml "$@"' _ "${engine_nodes[@]}" \
    | tee "$output_dir/sim_contract.log"
