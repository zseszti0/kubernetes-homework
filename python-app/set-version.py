"""Switch the demo source between the initial version and the rolling update."""
import sys
import re
from pathlib import Path
messages = {"1.0": "Hello from Python!", "2.0": "Hello from Python v2!"}
if len(sys.argv) != 2 or sys.argv[1] not in messages:
    raise SystemExit("python3 python-app/set-version.py 1.0|2.0")
version = sys.argv[1]
path = Path(__file__).with_name("app.py")
src = re.sub(r'^VERSION = .*$', f'VERSION = "{version}"', path.read_text(encoding="utf-8"), flags=re.M)
src = re.sub(r'^MESSAGE = .*$', f'MESSAGE = "{messages[version]}"', src, flags=re.M)
path.write_text(src, encoding="utf-8")
print(version, messages[version])
