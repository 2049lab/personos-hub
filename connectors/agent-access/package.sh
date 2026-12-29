#!/bin/bash
# Preserve the marketplace path registered by v1 and the CLI path used by generic MCP clients.
set -euo pipefail
resources="${1:?Expected staging Resources directory}"
mkdir -p "$resources"
resources=$(cd "$resources" && pwd -P)
cd "$(dirname "$0")"
market="$resources/AgentPlugins"
generic="$resources/Connectors"
mkdir -p "$market" "$generic/plugins/personos-local"
for entry in .agents .claude-plugin plugins plugin.py; do
  ditto "$entry" "$market/$entry"
done
cp {README.md,install-codex.sh} "$generic/"
cp plugins/personos-local/{personos,access,agent}.py "$generic/plugins/personos-local/"
