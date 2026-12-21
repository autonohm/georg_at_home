# Georg YOLO on the OAK-D Lite

Adds Georg’s 26-class YOLOv8n model to pib-backend’s `ros-camera` alongside its stock models.

[Chest RGB-D pipeline](../README.md) · [OAK archive](../Modell/Konvertiertes_Model/) · [Installer](install_into_pib_backend.sh)

| Interface | Value |
|---|---|
| Model ID | `georg_yolov8n_26` |
| Output | `/detections/georg_yolov8n_26` · `datatypes/msg/DetectionArray` |
| Control | `/start_model` and `/stop_model`. Start with `shaves: 0` or `8` (8 of 16 on the device) |

## Install on the backend host

Run in this directory. Installation restarts `ros-camera` and interrupts face tracking for about a minute.

```bash
./install_into_pib_backend.sh --check  # list check only
./install_into_pib_backend.sh          # install or restore after a backend update, pull or model reset
./install_into_pib_backend.sh --test   # start once, print detections and stop
```

<details>
<summary>Class order and model format</summary>

- apple, banana, orange, cup, bowl, fork, knife, spoon, toothbrush, toothpaste, soap, handcreme, tissue, sponge, spongecloth, dishwashertab, cornflakes, instantnoodles, nuts, crisps, pringles, redbull, cola, water, milk, icetea
- The stock YOLOv6n loader expects 80 COCO classes, `output1_yolov6` and a blob. Georg uses `output1_yolov6r2` and a superblob archive. A file swap alone mislabels class 0 (apple vs person).

</details>

<details>
<summary>What changes and how to undo it</summary>

- Model store · `/home/pib/app/pib-models/georg_yolov8n_26/` and a marked `georg_at_home` block in `manifest.yaml`.
- [Camera image](Dockerfile.camera) · registers [Georg’s archive builder and labels](georg_models.py) in `oak_d_lite/task_archives.py`. The backend Git checkout stays unchanged.
- Rollback with default tags · `docker tag georg/pib-ros-camera-upstream:latest ghcr.io/pib-rocks/pib-backend-ros-camera:develop`
- Remove the marked manifest block. In the backend Compose directory run `docker compose up -d --no-deps --force-recreate ros-camera`.

</details>

<details>
<summary>USB test on a laptop</summary>

1. Connect the OAK-D Lite and clone [oak-examples](https://github.com/luxonis/oak-examples).
2. In `neural-networks/generic-example`, create a virtual environment and install `requirements.txt`.
3. Copy `best.rvc2.tar.xz` there and run `python3 main.py --model ./best.rvc2.tar.xz`.

</details>
