#!/usr/bin/env bash
# Area screenshot: copy it to the clipboard right away, then open satty to annotate.
# In satty: Enter = copy + save to ~/Pictures/Screenshots and close, Esc = copy and close.

geometry=$(slurp) || exit 0

tmp=$(mktemp --suffix=.png)
trap 'rm -f "$tmp"' EXIT

grim -g "$geometry" "$tmp"
wl-copy --type image/png < "$tmp"

satty --filename "$tmp" \
    --output-filename ~/Pictures/Screenshots/satty-"$(date +%Y-%m-%d_%H-%M-%S)".png \
    --copy-command wl-copy \
    --actions-on-enter save-to-clipboard,save-to-file,exit \
    --actions-on-escape save-to-clipboard,exit
