#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_NAME="georg"
PACKAGES_DIR="packages"
COMPOSE_FILE="compose.yaml"
# pkg_sim is its own compose project (AGENTS §4); up sim starts it before the stack
SIM_PROJECT="pkg_sim"
SIM_COMPOSE_FILE="packages/pkg_sim/docker-compose.yaml"
MODE_FILE="${GEORG_MODE_FILE:-/etc/georg/mode}"   # overridable for tests
MODES=(mock sim real replay)
# Lichtblick of pkg_viz: the start page loads the task layouts, then connects to foxglove_bridge
LICHTBLICK_URL="http://localhost:8080/lichtblick_start/"

# Space-separated package names to skip, for example:
#SKIP_PACKAGES=("drive" "examples")
SKIP_PACKAGES=("object_detection")

# --------------------------------------------------

readonly BOLD_MAGENTA=$'\033[7;95;1m'
readonly BOLD_GREEN=$'\033[7;92;1m'
readonly BOLD_YELLOW=$'\033[7;93;1m'
readonly BOLD_RED=$'\033[7;91;1m'
readonly RESET=$'\033[0m'

log_fatal() {
    printf '%s  %s  %s\n' "$BOLD_RED" "$1" "$RESET" >&2
    exit 1
}

log_warn() {
    printf '%s  %s  %s\n' "$BOLD_YELLOW" "$1" "$RESET" >&2
}

log_ok() {
    printf '%s  %s  %s\n' "$BOLD_GREEN" "$1" "$RESET"
}

log_state() {
    printf '%s  %s  %s\n' "$BOLD_MAGENTA" "$1" "$RESET"
}

open_url() {
    if grep -qi microsoft /proc/version; then
        # WSL: the Windows default browser; explorer.exe exits 1 even when it opened the URL
        explorer.exe "$1" || true
    elif [[ -n "${DISPLAY:-}" ]] && command -v xdg-open >/dev/null; then
        xdg-open "$1" >/dev/null 2>&1 || true
    fi
}

open_lichtblick() {
    log_ok "Lichtblick: $LICHTBLICK_URL"
    open_url "$LICHTBLICK_URL"
}

open_splat_viewer() {
    # SuperSplat (pkg_viz splat_viewer) with the splat the camera of the current world renders
    local map splat
    map=$(env_setting GEORG_MAP)
    splat=$(sed -n 's/^camera_splat: //p' "$PACKAGES_DIR/pkg_slam/maps/${map:-Splat_library.yaml}" 2>/dev/null)
    [[ -n "$splat" ]] || return 0
    splat=${splat#/root/}
    log_ok "Splat viewer: http://localhost:8082/?load=/$splat"
    open_url "http://localhost:8082/?load=/$splat"
}

is_skipped() {
	  if [[ "${SKIP_PACKAGES[*]:-}" == *"$1"* ]]; then # if array contains x
        return 0
    fi
    return 1
}

is_ignored() {
	  if [ -f "$PACKAGES_DIR/pkg_$1/PKG_IGNORE" ]; then # if file exists
        return 0
    fi
    return 1
}

path_to_package_name() {
    local dir=$1  # packages/pkg_xxx/
    dir=${dir%/}  # packages/pkg_xxx
    dir=${dir##*/}  # pkg_xxx
    printf '%s\n' "${dir#pkg_}"  # xxx
}

check_packages() {
    local dir package skip
    local -a found_packages=()

    shopt -s nullglob
    for dir in "$PACKAGES_DIR"/pkg_*/; do
        package=$(path_to_package_name "$dir")
        if is_ignored "$package"; then
            continue
        fi
        found_packages+=("$package")
    done
    log_ok "found pkgs: ${found_packages[*]:-}"
    # :- expand to empty string if empty

    for skip in ${SKIP_PACKAGES[@]+"${SKIP_PACKAGES[@]}"}; do
        if [[ " ${found_packages[*]} " == *" $skip "* ]]; then
            log_warn "skipping pkg: $skip"
        else
            log_fatal "invalid skipee: $skip"
        fi
    done

    for package in "${found_packages[@]}"; do
        if is_skipped "$package"; then
            continue
        fi

        if [[ ! -f "$PACKAGES_DIR/pkg_$package/docker-compose.yaml" ]]; then
            log_fatal "package $package missing docker-compose.yaml"
        fi

        if [[ ! -f "$PACKAGES_DIR/pkg_$package/README.md" ]]; then
            log_warn "package $package missing README.md"
        fi

        if ! grep -q "$PACKAGES_DIR/pkg_$package/docker-compose.yaml" "$COMPOSE_FILE" &&
            ! grep -q "^name: pkg_$package$" "$PACKAGES_DIR/pkg_$package/docker-compose.yaml"; then
            log_warn "package $package not included in $COMPOSE_FILE"
        fi
    done
}

build_base_image() {
    log_state "build georg-ros image"
    docker build -t georg-ros:jazzy \
        --build-context interfaces="$PACKAGES_DIR/pkg_interfaces" \
        "$PACKAGES_DIR/docker_base_image/"
}

device_mode() {
    # content of /etc/georg/mode, empty if missing
    if [[ -r "$MODE_FILE" ]]; then
        tr -d '[:space:]' < "$MODE_FILE"
    fi
}

check_mode() {
    local mode=$1
    if [[ " ${MODES[*]} " != *" $mode "* ]]; then
        log_fatal "unknown mode '$mode' (choose one of: ${MODES[*]})"
    fi
    if [[ "$mode" == "real" ]] && [[ "$(device_mode)" != "real" ]]; then
        log_fatal "mode 'real' refused: $MODE_FILE is '$(device_mode)', not 'real'. 'real' only runs on the robot."
    fi

}

env_setting() {
    # Compose reads .env as data and lets the shell environment override it.
    docker compose -f - config --environment <<< 'services: {}' | sed -n "s/^$1=//p"
}

sim_domain() {
    local value
    value=$(env_setting GEORG_SIM_DOMAIN_ID)
    value=${value:-30}
    # the next domain is pib-backend's in the simulation (fake_pib_backend)
    [[ "$value" =~ ^[1-9][0-9]{0,2}$ ]] && (( value <= 231 )) ||
        log_fatal "GEORG_SIM_DOMAIN_ID must be an integer from 1 to 231"
    printf '%s\n' "$value"
}

docker_cmd() {
    local mode=$1
    shift
    local domain pib_domain sim_mode=false local_audio=false
    local -a files=(-f "$COMPOSE_FILE")
    domain=$(sim_domain)
    # pib-backend shares the stack's domain, in the sim (fake pib-backend) as on the robot
    pib_domain=$domain
    if [[ -n "$mode" ]]; then
        check_mode "$mode"
    fi
    case "$mode" in
        real)
            domain=0
            pib_domain=0
            local_audio=true
            files+=(-f compose.real.yaml)
            ;;
        sim|replay)
            # replay: time from the recording, no hardware drivers
            sim_mode=true
            # sim: pib/pose moves the simulated motors; on the robot only .env PIB_POSE_ENABLE
            [[ "$mode" == sim ]] && local -x PIB_POSE_ENABLE=true
            ;;
    esac
    local -a profiles=(--profile "${mode:-*}")
    # camera: objects from the camera (pkg_object_detection) instead of the sim world
    if [[ "$(env_setting GEORG_PERCEPTION)" == camera ]]; then
        profiles+=(--profile camera)
    fi
    GEORG_PROFILE="$mode" GEORG_SIM_MODE="$sim_mode" ROS_DOMAIN_ID="$domain" \
        PIB_BACKEND_DOMAIN_ID="$pib_domain" GEORG_LOCAL_AUDIO="$local_audio" \
        docker compose -p "$PROJECT_NAME" "${files[@]}" "${profiles[@]}" "$@"
}

sim_cmd() {
    # docker compose for the pkg_sim project, in the sim domain like docker_cmd sim
    local domain
    local -a files=(-f "$SIM_COMPOSE_FILE")
    # the stack's .env (GEORG_MAP, GEORG_SIMULATOR, HF_TOKEN, ...): compose would look in pkg_sim/
    [[ -f .env ]] && files=(--env-file .env "${files[@]}")
    domain=$(sim_domain)
    # splat (default): camera images from 3D Gaussian Splatting scenes on the GPU;
    # GEORG_CAMERA=engine (MuJoCo image) or off on machines without an NVIDIA GPU
    if [[ "$(env_setting GEORG_CAMERA)" =~ ^(splat|)$ ]]; then
        files+=(-f "${SIM_COMPOSE_FILE%.yaml}.splat.yaml")
    fi
    # GEORG_PERCEPTION=sim_coordinates: sim_perception answers from the sim object list
    local perception
    perception=$(env_setting GEORG_PERCEPTION)
    # down stops every part, also one started with another GEORG_PERCEPTION
    [[ "$1" == down ]] && perception="*"
    ROS_DOMAIN_ID="$domain" PIB_BACKEND_DOMAIN_ID="$domain" \
        docker compose -p "$SIM_PROJECT" "${files[@]}" --profile "${perception:-sim_coordinates}" "$@"
}

uses_sim() {
    # the sim project belongs to mode sim and to "all modes" (empty)
    [[ "$1" == sim || -z "$1" ]]
}

install_completion() {
  SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
  if grep -q "projectctl-completion.bash" "$HOME/.bashrc" ; then
      log_warn "Completion is already installed in bashrc. Skipping"
  else
      echo -e "\n# setup autocomplete for georg_at_home project control script\nsource $SCRIPT_DIR/system-files/projectctl-completion.bash" >> "$HOME/.bashrc"
      log_ok "Completion installed to $HOME/.bashrc. Run \`source $HOME/.bashrc\` or open a new terminal to apply"
  fi
}


usage() {
    cat <<'USAGE'
Usage:
  projectctl [command]

Modes: mock | sim | real | replay   ('real' only if /etc/georg/mode is 'real')

Commands:
  up <mode>           Check packages and bring up the containers of <mode> (in background)
  down [mode]         Bring down the containers of [mode] (all if empty)
  run <mode> <args>   One-off container of a profile (docker compose run)
  build <mode> [svc]  Check packages and build base image and profile containers (or only svc)
  build_base_image    Build base image used for software packages' containers
  start <mode>        Bring up the selected profile with its current configuration
  stop [mode]         Stop the containers of [mode] (all if empty)
  watch <mode>        Sync changed code into the running containers of <mode> (develop: watch)
  logs [service ...]  View logs for the given services (all if empty)
  config <mode>       Show resolved Compose configuration
  mode                Show the device mode from /etc/georg/mode
  status              Show the running containers and their health
  check_pkgs          Validate packages (docker-compose.yaml, README.md, included in compose.yaml)
  install_completion  Install autocompletion for this script (requires bash-completion)
  help                Show this help message
USAGE
}

main() {
    local command=${1:-help}
    local mode=${2:-}

    case "$command" in
        up)
            [[ -n "$mode" ]] || log_fatal "up needs a mode: ${MODES[*]}"
            check_mode "$mode"
            check_packages
            log_state "bringup containers ($mode)"
            if [[ "$mode" == sim ]]; then
                # waits until sim_worlds has built the world, which the stack reads (task_manager)
                sim_cmd up -d
            fi
            docker_cmd "$mode" up -d
            if [[ "$mode" == sim ]]; then
                open_lichtblick
                open_splat_viewer
            fi
            ;;
        down)
            log_state "bringdown containers ${mode:-(all)}"
            docker_cmd "$mode" down
            if uses_sim "$mode"; then
                sim_cmd down
            fi
            ;;
        start)
            [[ -n "$mode" ]] || log_fatal "start needs a mode: ${MODES[*]}"
            log_state "start containers ($mode)"
            if [[ "$mode" == sim ]]; then
                sim_cmd up -d
            fi
            docker_cmd "$mode" up -d
            ;;
        stop)
            log_state "stop containers ${mode:-(all)}"
            docker_cmd "$mode" stop
            if uses_sim "$mode"; then
                sim_cmd stop
            fi
            ;;
        watch)
            # code changes without a build: services with a develop section (the pkg_sim parts)
            [[ -n "$mode" ]] || log_fatal "watch needs a mode: ${MODES[*]}"
            check_mode "$mode"
            if [[ "$mode" == sim ]]; then
                sim_cmd watch --no-up
            else
                docker_cmd "$mode" watch --no-up
            fi
            ;;
        build)
            [[ -n "$mode" ]] || log_fatal "build needs a mode"
            check_mode "$mode"
            check_packages
            build_base_image
            log_state "build containers ${mode:-(all)} ${*:3}"
            # services after the mode build only those, e.g. build sim sim_cameras lichtblick
            local -a stack=() sim=()
            local service
            for service in "${@:3}"; do
                if [[ "$service" == sim_* ]]; then sim+=("$service"); else stack+=("$service"); fi
            done
            if [[ "$mode" == sim ]] && { (( $# < 3 )) || (( ${#sim[@]} )); }; then
                sim_cmd build "${sim[@]}"
            fi
            if (( $# < 3 )) || (( ${#stack[@]} )); then
                docker_cmd "$mode" build "${stack[@]}"
            fi
            ;;
        run)
            # one-off container of a profile, e.g. run sim -d --no-deps --name task_manager task_manager
            [[ -n "$mode" ]] || log_fatal "run needs a mode: ${MODES[*]}"
            check_mode "$mode"
            docker_cmd "$mode" run "${@:3}"
            ;;
        logs)
            shift
            if [[ "${1:-}" == sim_* ]]; then
                sim_cmd logs --follow "$@"
            else
                docker_cmd "" logs --follow "$@"
            fi
            ;;
        mode)
            printf '%s\n' "$(device_mode)"
            ;;
        config)
            [[ -n "$mode" ]] || log_fatal "config needs a mode"
            docker_cmd "$mode" config "${@:3}"
            if [[ "$mode" == sim ]]; then
                sim_cmd config "${@:3}"
            fi
            ;;
        status)
            # containers with restart policy and health (plan P8)
            docker_cmd "" ps --format 'table {{.Service}}\t{{.Status}}'
            sim_cmd ps --format 'table {{.Service}}\t{{.Status}}'
            ;;
        build_base_image|build-base-image)
            build_base_image
            ;;
        check_pkgs|check-pkgs)
            check_packages
            ;;
        install_completion|install-completion)
            install_completion
            ;;
        help|-h|--help)
            usage
            ;;
        *)
            printf 'Unknown command: %s\n\n' "$command" >&2
            usage >&2
            return 2
            ;;
    esac
}

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
main "$@"
