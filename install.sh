#!/usr/bin/env bash
set -euo pipefail

PLUGIN_NAME="markdown-picgo-uploader-codex-plugin"
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_ROOT="${CODEX_PLUGIN_HOME:-$HOME/plugins}"
TARGET_DIR="$TARGET_ROOT/$PLUGIN_NAME"
MARKETPLACE_PATH="${CODEX_MARKETPLACE_PATH:-$HOME/.agents/plugins/marketplace.json}"

mkdir -p "$TARGET_ROOT" "$(dirname "$MARKETPLACE_PATH")"

rsync -a --delete \
  --exclude ".git" \
  --exclude "__pycache__" \
  --exclude "*.pyc" \
  --exclude ".DS_Store" \
  --exclude "data.json" \
  --exclude "config.json" \
  --exclude "picgo.log" \
  --exclude "*.bak" \
  "$SOURCE_DIR/" "$TARGET_DIR/"

python3 - "$MARKETPLACE_PATH" "$PLUGIN_NAME" <<'PY'
import json
import sys
from pathlib import Path

marketplace_path = Path(sys.argv[1]).expanduser()
plugin_name = sys.argv[2]
entry = {
    "name": plugin_name,
    "source": {
        "source": "local",
        "path": f"./plugins/{plugin_name}",
    },
    "policy": {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL",
    },
    "category": "Productivity",
}

if marketplace_path.exists():
    data = json.loads(marketplace_path.read_text())
else:
    data = {
        "name": "local-codex-plugins",
        "interface": {"displayName": "Local Codex Plugins"},
        "plugins": [],
    }

data.setdefault("name", "local-codex-plugins")
data.setdefault("interface", {}).setdefault("displayName", "Local Codex Plugins")
plugins = data.setdefault("plugins", [])
plugins[:] = [item for item in plugins if item.get("name") != plugin_name]
plugins.append(entry)
marketplace_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
PY

echo "Installed $PLUGIN_NAME to $TARGET_DIR"
echo "Updated marketplace: $MARKETPLACE_PATH"
