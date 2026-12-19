#!/usr/bin/env bash
# Only for the manual phase, before Helm owns these resources.
set -euo pipefail
cd "$(dirname "$0")"
source ./settings.sh
case "${1:-}" in
  low)    interval=20; duration=0.1; concurrent=1 ;;
  medium) interval=5;  duration=1;   concurrent=2 ;;
  high)   interval=1;  duration=10;  concurrent=10 ;;
  *) echo "Használat: ./load.sh low|medium|high" >&2; exit 2 ;;
esac
kubectl -n "$NS" create configmap load-generator-config \
  --from-literal=BACKEND_URL="http://python-backend:$PORT" \
  --from-literal=REQUEST_INTERVAL="$interval" \
  --from-literal=COMPUTE_DURATION="$duration" \
  --from-literal=CONCURRENT_REQUESTS="$concurrent" \
  --dry-run=client -o yaml | kubectl -n "$NS" apply -f -
kubectl -n "$NS" rollout restart deployment/python-load-generator
kubectl -n "$NS" rollout status deployment/python-load-generator --timeout=180s
kubectl -n "$NS" get cm load-generator-config -o jsonpath='{.data}'
echo
kubectl -n "$NS" logs deployment/python-load-generator --tail=6
