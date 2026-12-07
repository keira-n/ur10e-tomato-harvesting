# Tomato stage model

This folder documents the tomato maturity classifier used by
`tomato_harvesting_controller`. Training creates the model files here by
default; no pretrained model or image dataset is checked in.

## What it predicts

The classifier assigns a **cropped image containing one tomato** to one of six
labels:

1. `green`
2. `breaker`
3. `turning`
4. `pink`
5. `light_red`
6. `red`

It extracts normalized HSV color histograms and trains an OpenCV random forest.
It is a color-stage classifier, not an object detector: supply a crop from a
camera pipeline that has already found the tomato. Keep the fruit prominent in
the crop and use representative lighting and camera settings.

## Prepare labeled images

Create one directory per exact label name:

```text
tomato_dataset/
  green/
  breaker/
  turning/
  pink/
  light_red/
  red/
```

The trainer reads `.jpg`, `.jpeg`, `.png`, `.bmp`, and `.webp` images in each
directory, including nested directories. Put only correctly labeled tomato
crops in these folders. At least two images per stage are required to train;
for a useful model, collect many varied examples per stage, including
different fruits, viewpoints, backgrounds, and lighting conditions. Avoid
using near-identical frames across collection sessions when assessing
generalization.

## Train

From the ROS 2 workspace after building the package:

```bash
ros2 run tomato_harvesting_controller train_tomato_stage_model \
  --dataset /path/to/tomato_dataset \
  --output models/tomato_stage_classifier.yml
```

The command prints the held-out accuracy and precision/recall/F1 per stage.
It writes both:

- `tomato_stage_classifier.yml` — OpenCV model weights
- `tomato_stage_classifier.yml.json` — stage labels and feature-version metadata

Keep both files together. The reported accuracy is a random per-image holdout
from the supplied dataset, not a guarantee of field performance. Similar
frames may appear in both parts of the split; use a separate set of images
from different fruits or capture sessions for a stronger evaluation.

## Run the ROS 2 node

The camera pipeline must publish **cropped** tomato images as
`sensor_msgs/msg/Image`. Start the node with the trained model:

```bash
ros2 run tomato_harvesting_controller tomato_stage_node \
  --ros-args \
  -p image_topic:=/tomato/crop/image_raw \
  -p model_path:=/path/to/tomato_stage_classifier.yml \
  -p confidence_threshold:=0.55
```

The node publishes JSON strings on `/tomato/stage`, for example:

```json
{"confidence": 0.91, "predicted_stage": "red", "stage": "red"}
```

`predicted_stage` always contains the model's best label. `stage` is
`"uncertain"` when its vote confidence is below `confidence_threshold`.

## Dependencies and checks

The ROS package declares OpenCV, NumPy, `cv_bridge`, and image/message
dependencies in `package.xml`; the Docker image installs the matching ROS
packages. From the package directory, run the focused CPU-only model tests
with:

```bash
python -m unittest discover -s test -p "test_tomato_stage_model.py" -v
```

The ROS node itself requires a sourced ROS 2 installation and a published image
topic. Validate the output on held-out images from your own camera before
connecting predictions to any harvesting action.
