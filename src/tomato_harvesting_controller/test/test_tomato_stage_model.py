"""Tests for tomato-stage feature extraction, training, and inference."""

import os
import tempfile
import unittest

import cv2
import numpy as np

from tomato_stage_model import (
    STAGE_NAMES,
    extract_features,
    load_model,
    predict_stage,
    train_model,
)


class TomatoStageModelTest(unittest.TestCase):
    """Verify model input validation, persistence, and inference."""

    def test_extract_features_rejects_empty_image(self):
        with self.assertRaises(ValueError):
            extract_features(None)

    def test_train_save_and_predict(self):
        stage_colors = {
            'green': (45, 130, 45),
            'breaker': (40, 125, 150),
            'turning': (30, 115, 205),
            'pink': (65, 75, 220),
            'light_red': (35, 45, 220),
            'red': (25, 30, 155),
        }
        with tempfile.TemporaryDirectory() as dataset_dir:
            for stage in STAGE_NAMES:
                stage_dir = os.path.join(dataset_dir, stage)
                os.makedirs(stage_dir)
                color = stage_colors[stage]
                for index in range(3):
                    image = np.full(
                        (48, 48, 3),
                        tuple(min(255, channel + index * 2)
                              for channel in color),
                        dtype=np.uint8,
                    )
                    path = os.path.join(stage_dir, '%d.png' % index)
                    self.assertTrue(cv2.imwrite(path, image))

            model_path = os.path.join(dataset_dir, 'model.yml')
            report = train_model(dataset_dir, model_path)
            self.assertTrue(os.path.isfile(report['model_path']))
            classifier = load_model(model_path)
            predicted, confidence, probabilities = predict_stage(
                classifier, np.full((48, 48, 3), stage_colors['red'],
                                    dtype=np.uint8)
            )

        self.assertEqual(predicted, 'red')
        self.assertGreater(confidence, 0.0)
        self.assertEqual(set(probabilities), set(STAGE_NAMES))


if __name__ == '__main__':
    unittest.main()
