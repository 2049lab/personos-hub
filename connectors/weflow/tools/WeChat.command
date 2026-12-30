#!/bin/zsh
set -eu
cd "${0:A:h}"
runtime_root="$HOME/Library/Application Support/PersonOS/Runtime"
# Prefer the installed app, then older standalone releases in descending version order.
for runtime in \
    "/Applications/PersonOS.app/Contents/Resources/Runtime/Archive/bin/python3.11" \
    "$HOME/Applications/PersonOS.app/Contents/Resources/Runtime/Archive/bin/python3.11" \
    "$runtime_root"/kristal-<->.<->.<->/bin/python(NnOn) \
    "$(command -v python3.11 || true)" "$(command -v python3 || true)"; do
    [[ -f "$runtime" && -x "$runtime" ]] || continue
    if "$runtime" -IB -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
        exec "$runtime" -IB wechat_export.py "$@"
    fi
done
echo "请安装 PersonOS 或 Python 3.11 及更高版本。" >&2
exit 1
