#!/usr/bin/env bash
# The fixture's real check: the survey cites this file, and the hired role runs it.
set -e
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tests -p 'test_*.py' >/dev/null
echo "fixture-check ok"
