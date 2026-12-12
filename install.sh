#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
app="$HOME/.local/share/omarchy-collage"
units="$HOME/.config/systemd/user"
hook="$HOME/.config/omarchy/hooks/theme-set.d"
for cmd in cc magick python hyprctl omarchy-theme-bg-set systemctl; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
done
/usr/bin/python -c 'import requests, PIL'
mkdir -p "$app" "$units" "$hook"
cc -O3 backdrop.c -lm -o "$app/backdrop.new"
mv "$app/backdrop.new" "$app/backdrop"
install -m644 backdrop.c corners.py crops.json themes sources.tsv download.py "$app/"
install -m755 rotate "$app/"
/usr/bin/python "$app/download.py" "$@"
install -m644 systemd/* "$units/"
install -m755 theme-hook "$hook/90-collage"
systemctl --user daemon-reload
systemctl --user enable --now omarchy-collage.timer omarchy-collage-corners.service
