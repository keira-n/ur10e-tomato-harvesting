# Part of a Smart AIoT Tomato Harvesting Project
## ROS2 (Foxy) + RViz + MoveIt Setup
> [!CAUTION]
> This setup is specifically used for Polyscope 5.8.0.0 (Extremely outdated)!

> [!TIP] 
> For more details about which driver version works for your local lab, \
> Consult the official [Universal_Robots_Client_Library](https://github.com/UniversalRobots/Universal_Robots_Client_Library#requirements) and [PolyScope version compatibility](https://github.com/UniversalRobots/Universal_Robots_Client_Library/blob/master/doc/polyscope_compatibility.rst)

## Tomato maturity-stage classifier

See [models/README.md](models/README.md) for standalone model training,
inference, and validation instructions.

The controller package includes a trainable image classifier for six maturity
stages: green, breaker, turning, pink, light red, and red. It uses HSV color
features and an OpenCV random forest, so training and inference work with cropped
images containing a single tomato. Keep the tomato large in the frame and use
consistent lighting; background-heavy images can reduce accuracy. This
classifier does not locate or crop tomatoes in a full scene.

Collect labeled images in this layout, with at least two images per stage:

```text
tomato_dataset/
  green/
  breaker/
  turning/
  pink/
  light_red/
  red/
```

Train the classifier from the ROS workspace after building the package:

```bash
ros2 run tomato_harvesting_controller train_tomato_stage_model \
  --dataset /path/to/tomato_dataset \
  --output /path/to/tomato_stage_classifier.yml
```

Run the classifier on a topic that publishes cropped tomato images:

```bash
ros2 run tomato_harvesting_controller tomato_stage_node \
  --ros-args \
  -p image_topic:=/tomato/crop/image_raw \
  -p model_path:=/path/to/tomato_stage_classifier.yml
```

The node publishes JSON on `/tomato/stage`, for example
`{"confidence": 0.91, "predicted_stage": "red", "stage": "red"}`. Predictions
below the configurable `confidence_threshold` (default `0.55`) use
`"stage": "uncertain"`. No trained weights or labeled image dataset are
included, so train the model on representative camera images before using it.
Training writes a `.yml.json` metadata file beside the model; keep both files
together when starting the ROS node.
