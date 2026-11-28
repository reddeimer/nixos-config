#!/usr/bin/env bash

if ! command -v tailscale >/dev/null 2>&1; then
    echo "󰦞 VPN"
    exit
fi

status=$(tailscale status --json 2>/dev/null)

if [ $? -eq 0 ] && [ -n "$status" ]; then
    backend=$(echo "$status" | jq -r '.BackendState')

    if [ "$backend" = "Running" ]; then
        ip=$(tailscale ip -4 2>/dev/null)

        echo "󰒃 $ip"
        exit
    fi
fi

echo "󰦞 VPN"
