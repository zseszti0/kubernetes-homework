# Run with: source ./session.sh
source ./settings.sh
mkdir -p evidence
hazi() { kubectl -n "$NS" "$@"; }
NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
BASE="http://$NODE_IP:$NODEPORT"
echo "Namespace=$NS | image=$REPO | NodePort URL=$BASE"
