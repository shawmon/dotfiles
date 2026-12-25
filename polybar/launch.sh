#!/bin/sh
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
"$HOME/.local/bin/i3-variety" &
exec flock -on "$XDG_RUNTIME_DIR/corners-${DISPLAY##*/}.lock" python3 "$HOME/.config/polybar/corners.py"
