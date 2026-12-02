#!/usr/bin/env bash
# CPU / RAM / disk usage for waybar, as JSON.
# Bar: percentages · Tooltip: used / total for RAM and disk.

cpu=$(top -bn1 | awk '/Cpu\(s\)/ {print int($2 + $4)}')

read -r mem_pct mem_used mem_total < <(free -b | awk '/Mem:/ {
    printf "%d %.1f %.1f", ($3 / $2) * 100, $3 / 1073741824, $2 / 1073741824
}')

read -r disk_pct disk_used disk_total < <(df -B1 / | awk 'NR==2 {
    gsub("%", "", $5); printf "%d %.0f %.0f", $5, $3 / 1073741824, $2 / 1073741824
}')

text="󰍛 ${cpu}%   ${mem_pct}%  󰋊 ${disk_pct}%"
tooltip="CPU: ${cpu}%\nRAM: ${mem_used} / ${mem_total} GiB\nDisco: ${disk_used} / ${disk_total} GiB"

echo "{\"text\": \"$text\", \"tooltip\": \"$tooltip\"}"
