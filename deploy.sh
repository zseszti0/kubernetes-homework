#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v helm >/dev/null || { echo "A Helm hiányzik." >&2; exit 1; }
[[ -f settings.sh ]] || { echo "Előbb futtasd: python3 configure.py" >&2; exit 1; }
source ./settings.sh
helm upgrade --install webapp ./helm/webapp --namespace "$NS" --create-namespace \
  --wait --timeout 5m
helm status webapp --namespace "$NS"
