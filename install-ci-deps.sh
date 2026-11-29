#!/bin/bash
# Install the dependencies used by CI and focused reviews.
set -e

# Review checkouts have no Git metadata for setuptools-scm. Python imports the
# checked-out swapper package directly when the focused runner starts here.
python -m pip install -U -r requirements-test.txt
