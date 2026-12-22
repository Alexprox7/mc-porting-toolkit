#!/usr/bin/env bash
# javap on Minecraft with Mojang names. Usage: jp.sh [-v 1.21.4] [-cp extra.jar;...] [-g grep] class [class...]
# Example: jp.sh -v 1.21.4 -g "hurt" net.minecraft.world.entity.Entity
. "$(dirname "$0")/lib.sh"
V=1.21.4; EXTRA=""; GREP=""
while [ $# -gt 0 ]; do case "$1" in
  -v) V="$2"; shift 2 ;; -cp) EXTRA=";$2"; shift 2 ;; -g) GREP="$2"; shift 2 ;; *) break ;; esac; done
[ $# -gt 0 ] || { sed -n 2,3p "$0"; exit 1; }
MC=$(mcjar "$V") || exit 1
if [ -n "$GREP" ]; then "$JDK/bin/javap" -p -cp "$MC$EXTRA" "$@" | grep -E "$GREP"; else "$JDK/bin/javap" -p -cp "$MC$EXTRA" "$@"; fi
