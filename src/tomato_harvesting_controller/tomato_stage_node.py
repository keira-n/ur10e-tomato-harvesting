#!/usr/bin/env python3
"""Classify tomato maturity stages from a ROS 2 camera image topic."""

import json

from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String

from tomato_stage_model import load_model, predict_stage


class TomatoStageNode(Node):
    """Publish tomato maturity predictions for incoming camera images."""

    def __init__(self):
        super().__init__('tomato_stage_detector')
        self.declare_parameter('image_topic', '/tomato/crop/image_raw')
        self.declare_parameter(
            'model_path', 'models/tomato_stage_classifier.yml'
        )
        self.declare_parameter('confidence_threshold', 0.55)
        model_path = self.get_parameter('model_path').value
        self.classifier = load_model(model_path)
        self.bridge = CvBridge()
        self.publisher = self.create_publisher(String, '/tomato/stage', 10)
        self.subscription = self.create_subscription(
            Image,
            self.get_parameter('image_topic').value,
            self.image_callback,
            10,
        )
        self.get_logger().info(
            'Classifying images from %s; publishing /tomato/stage' %
            self.get_parameter('image_topic').value
        )

    def image_callback(self, message):
        try:
            image = self.bridge.imgmsg_to_cv2(
                message, desired_encoding='bgr8'
            )
        except CvBridgeError as exc:
            self.get_logger().error('Could not convert camera image: %s' % exc)
            return

        predicted, confidence, _ = predict_stage(self.classifier, image)
        threshold = float(self.get_parameter('confidence_threshold').value)
        result = {
            'stage': predicted if confidence >= threshold else 'uncertain',
            'predicted_stage': predicted,
            'confidence': confidence,
        }
        output = String()
        output.data = json.dumps(result, sort_keys=True)
        self.publisher.publish(output)


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = TomatoStageNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
