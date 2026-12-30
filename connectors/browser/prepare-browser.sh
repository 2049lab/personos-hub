#!/bin/bash
# Stage the unpacked extension outside Hub. Only the two pinned browser builds
# and their notices are needed at runtime, never npm or node_modules.
set -euo pipefail
if [[ $# -ne 1 || -z "$1" ]]; then
    echo "Usage: $0 <extension-directory>" >&2
    exit 2
fi
source_dir="$(cd "$(dirname "$0")" && pwd -P)"
hub="$(cd "$source_dir/../.." && pwd -P)"
target="$1"
if [[ -d "$target" && "$(cd "$target" && pwd -P)" == / ]]; then
    echo "Choose a dedicated extension directory." >&2
    exit 2
fi
parent="$target"
while [[ ! -d "$parent" ]]; do parent="$(dirname "$parent")"; done
case "$(cd "$parent" && pwd -P)/" in
    "$hub/"*) echo "Choose a destination outside the Hub checkout." >&2; exit 2 ;;
esac
for folder in "$target" "$target/icons" "$target/vendor" "$target/_locales" "$target/_locales/en" "$target/_locales/zh_CN"; do
    if [[ -L "$folder" ]]; then echo "Refusing a symlink as output directory." >&2; exit 2; fi
done

work="$(mktemp -d "${TMPDIR:-/tmp}/personos-browser.XXXXXX")"
trap 'rm -rf "$work"' EXIT
cp "$source_dir"/package{,-lock}.json "$work/"
(
    cd "$work"
    npm ci --ignore-scripts --no-audit --no-fund --prefer-offline
    shopt -s nullglob
    for license in node_modules/*/LICENSE* node_modules/@*/*/LICENSE*; do
        printf '\n%s\n\n' "$(basename "$(dirname "$license")")"
        cat "$license"
    done > NOTICES.txt
)

mkdir -p "$target/icons" "$target/vendor"
install -m 644 "$hub/LICENSE" "$target/"
for locale in en zh_CN; do
    mkdir -p "$target/_locales/$locale"
    install -m 644 "$source_dir/_locales/$locale/messages.json" "$target/_locales/$locale/"
done
install -m 644 "$source_dir"/{article,extract,watch,worker}.js "$source_dir"/{core,images,native,i18n}.mjs \
    "$source_dir"/{panel,reader}.{js,css,html} "$source_dir/manifest.json" "$target/"
install -m 644 "$source_dir"/icons/personos-{16,32,48,128}.png "$source_dir/icons/mark.svg" "$target/icons/"
install -m 644 "$work/node_modules/defuddle/dist/index.full.js" "$target/vendor/defuddle.js"
install -m 644 "$work/node_modules/markdown-it/dist/markdown-it.min.js" "$target/vendor/markdown-it.js"
install -m 644 "$work/NOTICES.txt" "$target/vendor/NOTICES.txt"
# Remove scripts left by earlier builds.
rm -f -- "$target/weread.js" "$target/visits.mjs" "$target/visit-worker.mjs"
