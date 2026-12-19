"""Run once inside a clean copy. Only standard Python 3 is needed."""
from pathlib import Path
import re
import os

os.chdir(Path(__file__).resolve().parent)
config = Path("settings.sh")
if config.exists():
    raise SystemExit("A settings.sh már létezik. Nézd meg a beállításokat a cat settings.sh paranccsal.")
ns = input("Neptun-kód: ").strip().lower()
account = input("Docker Hub felhasználónév: ").strip().lower()
if not re.fullmatch(r"[a-z0-9]{6}", ns) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", account):
    raise SystemExit("Ellenőrizd a hatjegyű Neptun-kódot és a Docker Hub nevet.")
port = int(input("RandomPort-1, belső Service [18473]: ").strip() or 18473)
node = int(input("RandomPort-2, NodePort [31573]: ").strip() or 31573)
if not (1 <= port <= 65535 and 30000 <= node <= 32767 and node != port):
    raise SystemExit("Két külön portot adj meg. A példa az alapértelmezett NodePort-tartományra készült.")
repo = account + "/python-homework"
files = [*Path("k8s").glob("*.yaml"), Path("nginx/nginx.conf"),
         Path("helm/webapp/values.yaml"), Path("helm/webapp/Chart.yaml")]
repl = {"abc123": ns, "18473": str(port), "31573": str(node), "python-homework": repo}
for path in files:
    text = re.sub(r"abc123|18473|31573|python-homework", lambda m: repl[m[0]], path.read_text(encoding="utf-8"))
    path.write_text(text, encoding="utf-8")
config.write_text(f"NS={ns}\nREPO={repo}\nPORT={port}\nNODEPORT={node}\n", encoding="utf-8")
print(config.read_text())
