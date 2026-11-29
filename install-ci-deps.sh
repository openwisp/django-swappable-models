#!/bin/bash
# Install the dependencies used by CI and focused reviews.
set -e

python -m pip install -U -r requirements-test.txt
python -m pip install -e .
