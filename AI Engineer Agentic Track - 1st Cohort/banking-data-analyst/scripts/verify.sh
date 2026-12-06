#!/usr/bin/env bash
set -euo pipefail
python -m banking_agent.seed
python -m unittest discover -s tests -v
