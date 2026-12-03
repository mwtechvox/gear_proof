#!/usr/bin/env sh
set -eu

npm install --ignore-scripts --no-audit --no-fund
exec npm run dev -- --host 0.0.0.0
