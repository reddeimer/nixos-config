#!/usr/bin/env bash
# Toggle a popup window from waybar: close it if it is open, otherwise launch it.
# Usage: toggle-window.sh <app-id regex> <command...>

pattern="$1"
shift

id=$(niri msg --json windows | jq -r --arg p "$pattern" \
    'first(.[] | select(.app_id | test($p)) | .id) // empty')

if [ -n "$id" ]; then
    niri msg action close-window --id "$id"
else
    exec "$@"
fi
