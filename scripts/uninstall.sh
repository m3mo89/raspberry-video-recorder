#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf .venv
echo 'Virtual environment removed; recordings and system packages preserved.'
