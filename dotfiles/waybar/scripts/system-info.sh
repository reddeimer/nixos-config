#!/usr/bin/env bash

cpu=$(top -bn1 | awk '/Cpu\(s\)/ {print int($2 + $4)}')

memory=$(free | awk '/Mem:/ {
    printf "%d", ($3 / $2) * 100
}')

storage=$(df / | awk 'NR==2 {gsub("%","",$5); print $5}')

echo "󰍛 ${cpu}%   ${memory}%  󰋊 ${storage}%"
