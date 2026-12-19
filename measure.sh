#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./settings.sh
mkdir -p evidence
[[ ${1:-} =~ ^[a-z0-9-]+$ ]] || { echo "Adj meg egy rövid nevet, például low"; exit 1; }
samples=${2:-1}
[[ $samples =~ ^[1-9][0-9]?$ ]] || exit 2
for ((i=1;i<=samples;i++)); do
  date -Is
  kubectl -n "$NS" get hpa python-hpa
  kubectl -n "$NS" get deployment python-backend
  kubectl -n "$NS" top pods || echo "A metrikák még nem érhetők el."
  if (( i < samples )); then sleep 15; fi
done | tee -a "evidence/$1.txt"
