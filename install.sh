#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
app="$HOME/.local/share/omarchy-collage"
units="$HOME/.config/systemd/user"
hook="$HOME/.config/omarchy/hooks/theme-set.d"
static=0
refresh=0
while (($#)); do
  case "$1" in
    --static) static=1; shift ;;
    --refresh) refresh=1; shift ;;
    *) break ;;
  esac
done
commands=(cc magick python hyprctl omarchy-theme-bg-set systemctl)
if (( ! static )); then
  commands+=(ffmpeg ffprobe owe omarchy-shell)
fi
for cmd in "${commands[@]}"; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
done
/usr/bin/python -c 'import requests, PIL'
mkdir -p "$app/state" "$units" "$hook"
install -m644 sources.tsv motion-sources.tsv download.py download_motion.py "$app/"
download_args=()
if (( refresh )); then download_args+=(--refresh); fi
/usr/bin/python "$app/download.py" "${download_args[@]}" "$@"
if (( ! static )); then
  /usr/bin/python "$app/download_motion.py" "${download_args[@]}" "$@"
else
  themes=("$@")
  if (( ! $# )); then mapfile -t themes < <(cut -f1 sources.tsv | sort -u); fi
  for theme in "${themes[@]}"; do rm -f "$app/motion/$theme/enabled"; done
fi
cc -O3 backdrop.c -lm -o "$app/backdrop.new"
mv "$app/backdrop.new" "$app/backdrop"
install -m644 backdrop.c corners.py crops.json themes motion.py fallback.py "$app/"
install -m755 rotate animation "$app/"
install -m644 systemd/*.service systemd/*.timer "$units/"
if (( ! static )); then
  install -Dm644 systemd/omarchy-collage.conf "$units/owed.service.d/omarchy-collage.conf"
fi
install -m755 theme-hook "$hook/90-collage"
systemctl --user daemon-reload
systemctl --user enable --now omarchy-collage.timer omarchy-collage-corners.service
