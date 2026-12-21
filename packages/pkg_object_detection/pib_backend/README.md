# Own YOLO model in the pib-backend camera
Question: anderer Name ? bissl verwirred auch. Same idee wie in ndr anderen frage angestellt echtes backend so ? 
Runs our YOLOv8n (26 household classes, `../Modell/Konvertiertes_Model/best.rvc2.tar.xz`)
on the OAK-D Lite through pib-backend's `ros-camera`, next to pib's stock models.

| | |
| --- | --- |
| model_id | `georg_yolov8n_26` |
| topic | `/detections/georg_yolov8n_26` (`datatypes/msg/DetectionArray`) |
| start / stop | `/start_model`, `/stop_model` with `shaves: 0` |
| task manager | `StartObjectDetection(model_id=GEORG_MODEL_ID)`, `DescribeScene(model_id=GEORG_MODEL_ID)`, mission 11 |

Classes: apple, banana, orange, cup, bowl, fork, knife, spoon, toothbrush, toothpaste,
soap, handcreme, tissue, sponge, spongecloth, dishwashertab, cornflakes, instantnoodles,
nuts, crisps, pringles, redbull, cola, water, milk, icetea.

## Install / reinstall

```bash
./install_into_pib_backend.sh          # install, restart ros-camera, check the model is listed
./install_into_pib_backend.sh --test   # check, then start the model once, print detections, stop it
./install_into_pib_backend.sh --check  # only check
```

Run it again after every pib-backend update, `docker compose pull`, or
`setup-pib.sh --models`. Those reset the camera image or `manifest.yaml`, and the
model then disappears from `/list_models`. Restarting `ros-camera` stops the camera for
about a minute.

## Why a plain file swap does not work

pib-backend's camera code hardcodes its YOLOv6n: 80 COCO class names in index order,
the output tensor names (`output1_yolov6`), and a `.blob` file. Our model has 26 classes,
`output1_yolov6r2` outputs and a superblob archive. Swapping the file would be
rejected (size/outputs) or mislabel every box (our class 0 is `apple`, COCO's is `person`).

## What the script changes

Nothing in the pib-backend git tree. It changes:

1. **Model store** (`/home/pib/app/pib-models`): copies the archive to
   `georg_yolov8n_26/` and adds one entry between `# >>> georg_at_home` markers at the end
   of `manifest.yaml`.
2. **Camera image**: builds `Dockerfile.camera` on top of the unmodified upstream
   image (saved as `georg/pib-ros-camera-upstream:latest`) and tags the result with
   the name compose uses (`ghcr.io/pib-rocks/pib-backend-ros-camera:develop`). The
   image adds `georg_models.py` and four lines at the end of `oak_d_lite/task_archives.py`
   that register the model's archive builder and class names.
3. **ros-camera**: recreated with `docker compose up -d --no-deps --force-recreate ros-camera`.

To undo: `docker tag georg/pib-ros-camera-upstream:latest ghcr.io/pib-rocks/pib-backend-ros-camera:develop`,
remove the marked block from `manifest.yaml`, recreate `ros-camera`.

## Shaves

The archive is a superblob; depthai runs it with its default shave count, entered as
`shaves: 8` in the manifest. A start request must use `shaves: 0` (or 8).
Other models running at the same time share the 16 shaves of the OAK-D Lite.

## Quick test on a laptop (OAK-D Lite via USB)
- connect the OAK-D lite via USB to computer

- run the following prompts to install the luxonis stuff: 
    ```git clone --depth 1 https://github.com/luxonis/oak-examples.git
    cd oak-examples/neural-networks/generic-example
    python3 -m venv venv
    source venv/bin/activate
    python3 -m pip install -r requirements.txt```

- move the `best.rvc2.tar.xz` file from `../Modell/Konvertiertes_Model/` to \oak-examples\neural-networks\generic-example

- run python3 main.py --model "./best.rvc2.tar.xz" from this directory: oak-examples/neural-networks/generic-example
