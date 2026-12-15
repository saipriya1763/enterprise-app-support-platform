#!/usr/bin/env bash
set -euo pipefail
mkdir -p ./logs/archive
find ./logs -maxdepth 1 -name "*.log" -size +5M -exec mv {} ./logs/archive/ \;
