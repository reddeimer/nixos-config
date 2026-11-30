#!/usr/bin/env bash
# Tailscale status for waybar: connected / disconnected (no IP shown).

state=$(tailscale status --json 2>/dev/null | jq -r '.BackendState' 2>/dev/null)

if [ "$state" = "Running" ]; then
    echo "󰒃 connected"
else
    echo "󰦞 disconnected"
fi
