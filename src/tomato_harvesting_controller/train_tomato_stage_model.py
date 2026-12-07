#!/usr/bin/env python3
"""Train the tomato maturity classifier from labeled image folders."""

import argparse
import json

from tomato_stage_model import STAGE_NAMES, train_model


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--dataset',
        required=True,
        help='Folder containing one subfolder per tomato stage',
    )
    parser.add_argument(
        '--output',
        default='models/tomato_stage_classifier.yml',
        help='Path for the trained model file',
    )
    options = parser.parse_args(args)
    result = train_model(options.dataset, options.output)
    print(json.dumps({
        'accuracy': result['accuracy'],
        'model_path': result['model_path'],
        'stages': list(STAGE_NAMES),
        'per_stage': {
            stage: result['report'][stage]
            for stage in STAGE_NAMES
        },
    }, indent=2))


if __name__ == '__main__':
    main()
