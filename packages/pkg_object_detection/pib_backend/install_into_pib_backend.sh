#!/usr/bin/env bash
# Install georg_at_home's own YOLO model (georg_yolov8n_26) into the pib-backend camera.
#
# Safe to run again. Run it after every pib-backend update, `docker compose pull`
# or `setup-pib.sh --models`: those reset the camera image or the model manifest.
#
#   ./install_into_pib_backend.sh            install, restart ros-camera, check the model is listed
#   ./install_into_pib_backend.sh --check    only check the model is listed, change nothing
#   ./install_into_pib_backend.sh --test     check, then start the model once, print detections, stop it
#
# Installing restarts ros-camera: the camera is off for about a minute (face tracking pauses).
# --test briefly rebuilds the camera pipeline but does not restart the container.
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PKG_DIR=$(dirname "$SCRIPT_DIR")

MODEL_ID=georg_yolov8n_26
MODEL_SRC="$PKG_DIR/Modell/Konvertiertes_Model/best.rvc2.tar.xz"
# depthai's default for a superblob archive; the camera rejects start requests
# with any other non-zero shave count for this model.
SHAVES=8

PIB_BACKEND_DIR=${PIB_BACKEND_DIR:-/home/pib/app/pib-backend}
PIB_MODEL_STORE=${PIB_MODEL_STORE:-/home/pib/app/pib-models}
CAMERA_IMAGE=${CAMERA_IMAGE:-${PIB_IMAGE_PREFIX:-ghcr.io/pib-rocks/pib-backend}-ros-camera:${PIB_IMAGE_TAG:-develop}}
# Copy of the unmodified upstream image; our image is always built on top of it.
UPSTREAM_TAG=georg/pib-ros-camera-upstream:latest

MODEL_DST_REL="$MODEL_ID/$MODEL_ID.rvc2.tar.xz"
MODEL_DST="$PIB_MODEL_STORE/$MODEL_DST_REL"
MANIFEST="$PIB_MODEL_STORE/manifest.yaml"

MODE=install
case "${1:-}" in
    "") ;;
    --test) MODE=test ;;
    --check) MODE=check ;;
    -h|--help) sed -n 2,14p "$0"; exit 0 ;;
    *) echo "unknown option: $1 (use --test, --check or --help)" >&2; exit 2 ;;
esac

log() { printf '\033[1;34m>> %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

camera_container() {
    (cd "$PIB_BACKEND_DIR" && docker compose ps -q ros-camera 2>/dev/null) | head -1
}

# Run a ROS 2 command inside the camera container (ROS environment sourced).
camera_ros() {
    local container
    container=$(camera_container)
    [[ -n "$container" ]] || fail "ros-camera is not running"
    docker exec "$container" /ros_entrypoint.sh "$@"
}

install_model_file() {
    [[ -f "$MODEL_SRC" ]] || fail "model file missing: $MODEL_SRC"
    mkdir -p "$(dirname "$MODEL_DST")"
    if cmp -s "$MODEL_SRC" "$MODEL_DST"; then
        log "model file already in the store: $MODEL_DST"
    else
        cp "$MODEL_SRC" "$MODEL_DST"
        log "copied model file to $MODEL_DST"
    fi
}

# Replace (or add) our entry between the georg_at_home markers at the end of
# manifest.yaml. The models list is the file's last key, so appending works.
install_manifest_entry() {
    [[ -f "$MANIFEST" ]] || fail "manifest missing: $MANIFEST (run pib-backend setup --models first)"
    local sha size
    sha=$(sha256sum "$MODEL_DST" | cut -d' ' -f1)
    size=$(stat -c %s "$MODEL_DST")
    python3 - "$MANIFEST" "$MODEL_ID" "$MODEL_DST_REL" "$sha" "$size" "$SHAVES" <<'EOF'
import os, re, sys, tempfile
import yaml

manifest, model_id, rel, sha, size, shaves = sys.argv[1:]
begin, end = "# >>> georg_at_home", "# <<< georg_at_home"
text = open(manifest, encoding="utf-8").read()
text = re.sub(rf"\n?{re.escape(begin)}.*?{re.escape(end)}[^\n]*\n?", "\n", text, flags=re.S)
if yaml.safe_load(text)["models"] is None:
    sys.exit("manifest has an empty models list")
block = f"""{begin} (packages/pkg_object_detection/pib_backend/install_into_pib_backend.sh)
- model_id: {model_id}
  task: object_detection
  publish_topic: detections/{model_id}
  source_upstream: georg_at_home pkg_object_detection (YOLOv8n trained on 26 household classes)
  licence: AGPL-3.0, Ultralytics YOLOv8; https://github.com/ultralytics/ultralytics/blob/main/LICENSE
  file: {rel}
  sha256: {sha}
  size_bytes: {size}
  shaves: {shaves}
  input_width: 640
  input_height: 640
  format: nnarchive
  openvino_version: '2022.1'
  notes: Luxonis NN archive (superblob + config.json, YOLO head). Labels and builder in oak_d_lite/georg_models.py.
{end}
"""
text = text.rstrip("\n") + "\n" + block
ids = [m.get("model_id") for m in yaml.safe_load(text)["models"]]
if ids.count(model_id) != 1:
    sys.exit(f"manifest would list {model_id} {ids.count(model_id)} times")
fd, tmp = tempfile.mkstemp(dir=os.path.dirname(manifest), prefix=".manifest.")
with os.fdopen(fd, "w", encoding="utf-8") as out:
    out.write(text)
os.chmod(tmp, os.stat(manifest).st_mode & 0o777)
os.replace(tmp, manifest)
EOF
    log "manifest entry written: $MANIFEST"
}

build_camera_image() {
    docker image inspect "$CAMERA_IMAGE" >/dev/null 2>&1 || fail "camera image not found: $CAMERA_IMAGE"
    local label
    label=$(docker image inspect "$CAMERA_IMAGE" --format '{{index .Config.Labels "georg.custom-models"}}')
    if [[ -z "$label" || "$label" == "<no value>" ]]; then
        # Current image is upstream (first run, or after a pull/update): remember it.
        docker tag "$CAMERA_IMAGE" "$UPSTREAM_TAG"
        log "saved upstream camera image as $UPSTREAM_TAG"
    fi
    docker image inspect "$UPSTREAM_TAG" >/dev/null 2>&1 \
        || fail "$UPSTREAM_TAG missing; pull the camera image again (docker compose pull ros-camera) and rerun"
    log "building $CAMERA_IMAGE on top of $UPSTREAM_TAG"
    docker build --quiet \
        -f "$SCRIPT_DIR/Dockerfile.camera" \
        --build-arg BASE_IMAGE="$UPSTREAM_TAG" \
        -t "$CAMERA_IMAGE" \
        "$SCRIPT_DIR" >/dev/null
}

restart_camera() {
    log "recreating ros-camera (camera is off for about a minute)"
    (cd "$PIB_BACKEND_DIR" && docker compose up -d --no-deps --force-recreate ros-camera)
}

# Wait until the camera lists the model and reports it available.
check_listed() {
    log "waiting for the camera to list $MODEL_ID"
    local out=""
    for _ in $(seq 1 30); do
        out=$(camera_ros timeout 10 ros2 service call /list_models datatypes/srv/ListModels "{}" 2>/dev/null || true)
        if [[ "$out" == *"model_id='$MODEL_ID'"* ]]; then
            local entry
            # this model's ModelInfo(...) only: cut where the next entry starts
            entry=$(grep -o "model_id='$MODEL_ID'.*" <<<"$out" | sed 's/datatypes\.msg\.ModelInfo(.*//')
            if [[ "$entry" == *"available=True"* ]]; then
                log "OK: $MODEL_ID is listed and available"
                return 0
            fi
            fail "$MODEL_ID is listed but not available: $entry"
        fi
        sleep 4
    done
    local container
    container=$(camera_container)
    [[ -n "$container" ]] && docker logs --tail 20 "$container" 2>&1 | grep -iE "georg|model store|error" || true
    fail "$MODEL_ID not listed by /list_models"
}

# Start the model once, wait for one message on its topic, stop it again.
run_test() {
    local owner=georg-install-check result
    log "starting $MODEL_ID (the camera pipeline restarts briefly)"
    result=$(camera_ros timeout 90 ros2 service call /start_model datatypes/srv/StartModel \
        "{model_id: '$MODEL_ID', shaves: 0, owner: '$owner'}" 2>&1 | grep -o "success=.*" || true)
    echo "$result"
    if [[ "$result" != *"success=True"* ]]; then
        fail "start_model failed (see message above)"
    fi
    log "waiting for /detections/$MODEL_ID (hold e.g. a cup or an apple in front of the camera)"
    camera_ros timeout 20 ros2 topic echo --once "/detections/$MODEL_ID" datatypes/msg/DetectionArray \
        2>/dev/null | grep -E "^model_id|label:|score:" | head -12 || echo "(no message within 20 s)"
    camera_ros timeout 60 ros2 service call /stop_model datatypes/srv/StopModel \
        "{model_id: '$MODEL_ID', owner: '$owner'}" 2>&1 | grep -o "success=.*" || true
}

case "$MODE" in
    check)
        check_listed
        ;;
    test)
        check_listed
        run_test
        ;;
    install)
        install_model_file
        install_manifest_entry
        build_camera_image
        restart_camera
        check_listed
        ;;
esac
