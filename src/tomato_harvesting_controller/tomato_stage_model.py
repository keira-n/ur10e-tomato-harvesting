"""Train and run a color-based tomato maturity classifier."""

import json
import os

import cv2
import numpy as np


STAGE_NAMES = (
    'green',
    'breaker',
    'turning',
    'pink',
    'light_red',
    'red',
)
FEATURE_VERSION = 1
IMAGE_SIZE = (96, 96)
IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')


def _classification_report(expected, predicted):
    """Build per-stage precision, recall, F1, and support values."""
    report = {}
    for stage_index, stage in enumerate(STAGE_NAMES):
        true_positive = int(np.sum(
            (expected == stage_index) & (predicted == stage_index)
        ))
        false_positive = int(np.sum(
            (expected != stage_index) & (predicted == stage_index)
        ))
        false_negative = int(np.sum(
            (expected == stage_index) & (predicted != stage_index)
        ))
        precision = (
            true_positive / float(true_positive + false_positive)
            if true_positive + false_positive else 0.0
        )
        recall = (
            true_positive / float(true_positive + false_negative)
            if true_positive + false_negative else 0.0
        )
        f1 = (
            2.0 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        report[stage] = {
            'precision': precision,
            'recall': recall,
            'f1-score': f1,
            'support': int(np.sum(expected == stage_index)),
        }
    return report


def extract_features(image):
    """Return normalized HSV color features for a BGR tomato image."""
    if image is None or image.ndim != 3 or image.shape[2] != 3:
        raise ValueError('Expected a non-empty BGR image with three channels')
    if image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError('Expected a non-empty BGR image with three channels')

    resized = cv2.resize(image, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    histograms = []
    for channel, bins, value_range in (
        (0, 18, (0, 180)),
        (1, 8, (0, 256)),
        (2, 8, (0, 256)),
    ):
        histogram = cv2.calcHist([hsv], [channel], None, [bins], value_range)
        histogram = cv2.normalize(histogram, histogram, norm_type=cv2.NORM_L1)
        histograms.append(histogram.flatten())

    hue = hsv[:, :, 0]
    saturation = hsv[:, :, 1]
    vivid = saturation >= 40
    color_ratios = np.array([
        np.mean(vivid & (hue < 12)),
        np.mean(vivid & (hue >= 12) & (hue < 35)),
        np.mean(vivid & (hue >= 35) & (hue < 90)),
        np.mean(vivid & (hue >= 90)),
    ], dtype=np.float32)
    return np.concatenate(histograms + [color_ratios]).astype(np.float32)


def _read_dataset(dataset_dir):
    """Read the required stage folders and return image features and labels."""
    features = []
    labels = []
    for stage in STAGE_NAMES:
        stage_dir = os.path.join(dataset_dir, stage)
        if not os.path.isdir(stage_dir):
            raise ValueError('Missing stage folder: %s' % stage_dir)
        paths = []
        for root, _, filenames in os.walk(stage_dir):
            paths.extend(
                os.path.join(root, filename)
                for filename in filenames
                if filename.lower().endswith(IMAGE_EXTENSIONS)
            )
        if len(paths) < 2:
            raise ValueError(
                'Stage "%s" must contain at least two labeled images' % stage
            )

        for path in sorted(paths):
            image = cv2.imread(path, cv2.IMREAD_COLOR)
            if image is None:
                raise ValueError('Could not read image: %s' % path)
            features.append(extract_features(image))
            labels.append(stage)
    return np.asarray(features), np.asarray(labels)


def train_model(dataset_dir, model_path):
    """Train an OpenCV random forest and save it with a per-stage report."""
    features, labels = _read_dataset(dataset_dir)
    random = np.random.RandomState(42)
    train_indices = []
    test_indices = []
    for stage in STAGE_NAMES:
        stage_indices = np.flatnonzero(labels == stage)
        random.shuffle(stage_indices)
        test_count = max(1, int(round(len(stage_indices) * 0.2)))
        test_indices.extend(stage_indices[:test_count])
        train_indices.extend(stage_indices[test_count:])

    stage_indices = np.asarray(
        [STAGE_NAMES.index(label) for label in labels],
        dtype=np.int32,
    )
    classifier = cv2.ml.RTrees_create()
    classifier.setMaxDepth(15)
    classifier.setMinSampleCount(2)
    classifier.setMaxCategories(len(STAGE_NAMES))
    classifier.setTermCriteria(
        (cv2.TERM_CRITERIA_MAX_ITER, 200, 0.0)
    )
    trained = classifier.train(
        features[train_indices],
        cv2.ml.ROW_SAMPLE,
        stage_indices[train_indices].reshape(-1, 1),
    )
    if not trained:
        raise RuntimeError('OpenCV could not train the tomato-stage model')
    _, prediction_results = classifier.predict(features[test_indices])
    predictions = prediction_results[:, 0].astype(np.int32)
    expected = stage_indices[test_indices]

    model_dir = os.path.dirname(os.path.abspath(model_path))
    if not os.path.isdir(model_dir):
        os.makedirs(model_dir)
    classifier.save(model_path)
    metadata_path = model_path + '.json'
    with open(metadata_path, 'w', encoding='utf-8') as metadata_file:
        json.dump({
            'stage_names': STAGE_NAMES,
            'feature_version': FEATURE_VERSION,
        }, metadata_file)
    return {
        'accuracy': float(np.mean(expected == predictions)),
        'report': _classification_report(expected, predictions),
        'model_path': os.path.abspath(model_path),
    }


def load_model(model_path):
    """Load a compatible classifier saved by :func:`train_model`."""
    with open(model_path + '.json', 'r', encoding='utf-8') as metadata_file:
        metadata = json.load(metadata_file)
    if (metadata.get('stage_names') != list(STAGE_NAMES)
            or metadata.get('feature_version') != FEATURE_VERSION):
        raise ValueError('Model file is not a compatible tomato-stage model')
    classifier = cv2.ml.RTrees_load(model_path)
    if classifier is None or classifier.empty():
        raise ValueError('Could not load tomato-stage model: %s' % model_path)
    return classifier


def predict_stage(classifier, image):
    """Return the predicted stage, confidence, and class probabilities."""
    features = extract_features(image).reshape(1, -1)
    _, prediction = classifier.predict(features)
    predicted_index = int(prediction[0, 0])
    votes = classifier.getVotes(features, 0)
    class_probabilities = dict.fromkeys(STAGE_NAMES, 0.0)
    if votes.shape[0] >= 2:
        vote_labels = votes[0].astype(np.int32)
        vote_counts = votes[1].astype(np.float32)
        total_votes = float(np.sum(vote_counts))
        if total_votes > 0.0:
            for label, count in zip(vote_labels, vote_counts):
                if 0 <= label < len(STAGE_NAMES):
                    class_probabilities[STAGE_NAMES[label]] = (
                        float(count) / total_votes
                    )
    if not any(class_probabilities.values()):
        class_probabilities[STAGE_NAMES[predicted_index]] = 1.0
    predicted_stage = STAGE_NAMES[predicted_index]
    return (
        predicted_stage,
        float(class_probabilities[predicted_stage]),
        class_probabilities,
    )
