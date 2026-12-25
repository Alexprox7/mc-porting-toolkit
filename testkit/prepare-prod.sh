#!/usr/bin/env bash
# Fills a run-prod folder (for Loom's production run task) with COPIES of the modpack mods, the port's jars and
# optional TEST-ONLY jars. The modpack instance is only read, never written. Merged from the VS2/Eureka and
# Immersive Portals versions.
# Usage: prepare-prod.sh -r <run-prod dir> -j <port.jar> [-j ...] [-s base|sodium|iris|dh|full] [-t test.jar ...]
#   -j  the port's jars and any other updated jar (e.g. a new PowerKeys build): a modpack jar with the same
#       mod id (fabric.mod.json "id") is replaced
#   -s  which modpack mods to copy (cumulative): base = Fabric API only ... full = all enabled mods + config,
#       shaderpacks and resource packs as the player has them (default: full)
#   -t  TEST-ONLY jars (mixin audit, functional test -intermediary); with any -t the Fabric client gametest
#       module is added too, since the Fabric API jar players download does not contain it
#   -c  clean: delete the whole run folder first (worlds, logs, options). Use it for every new launch: a second
#       launch of the same full-modpack folder stalled before the title screen (Rats port, 12/2026). Only for a
#       folder whose name starts with "run"
#   -g  version of that module in the Gradle cache (default 4.1.1+6816ccd404, the one for MC 1.21.4)
# Env: SRC = the instance's minecraft folder (required)
set -e
. "$(dirname "$0")/lib.sh"
SRC="${SRC:?set SRC to the minecraft folder of your Prism instance}"
RUN=""; CLEAN=0; SET=full; JARS=(); TESTS=(); GTV="4.1.1+6816ccd404"
while [ $# -gt 0 ]; do case "$1" in
  -r) RUN="$2"; shift 2 ;; -j) JARS+=("$2"); shift 2 ;; -s) SET="$2"; shift 2 ;; -t) TESTS+=("$2"); shift 2 ;;
  -g) GTV="$2"; shift 2 ;; -c) CLEAN=1; shift ;; *) echo "unknown option $1"; exit 1 ;; esac; done
[ -n "$RUN" ] && [ ${#JARS[@]} -gt 0 ] || { sed -n 2,17p "$0"; exit 1; }
RUN="$(realpath -m "$RUN")"   # resolved without creating it: check first, write after
case "$RUN/" in *PrismLauncher/instances/*|"$SRC"/*) echo "refusing: $RUN is inside a Prism instance; use a run-prod folder of the port"; exit 1 ;; esac
[ -d "$SRC/mods" ] || { echo "modpack not found: $SRC"; exit 1; }
OLD="$(cat "$RUN/modpack-$SET.txt" 2>/dev/null || true)"   # read before cleaning
if [ $CLEAN = 1 ]; then
  case "$(basename "$RUN")" in run*) rm -rf "$RUN"; echo "cleaned $RUN" ;; *) echo "refusing -c: $RUN does not start with run"; exit 1 ;; esac
fi
MODS="$RUN/mods"; mkdir -p "$MODS"; rm -f "$MODS"/*.jar

case "$SET" in
  base)   PAT='^fabric-api-' ;;
  sodium) PAT='^fabric-api-|^sodium-fabric-' ;;
  iris)   PAT='^fabric-api-|^sodium-fabric-|^iris-fabric-' ;;
  dh)     PAT='^fabric-api-|^sodium-fabric-|^iris-fabric-|^DistantHorizons-' ;;
  full)   PAT='.' ;;
  *) echo "unknown set $SET"; exit 1 ;;
esac
n=0; for f in "$SRC"/mods/*.jar; do   # *.jar only: mods disabled in Prism (.jar.disabled) stay out
  if basename "$f" | grep -qE "$PAT"; then cp "$f" "$MODS/"; n=$((n+1)); fi
done
(cd "$MODS" && md5sum ./*.jar | sed "s# [ *]\./#  #" | sort -k2) > "$RUN/modpack-$SET.txt"
if [ -n "$OLD" ] && ! DIFF="$(diff <(echo "$OLD") "$RUN/modpack-$SET.txt")"; then   # an updated mod can move what a compat mixin hooks
  echo "MODPACK CHANGED since the last launch here (< before, > now):"; echo "$DIFF" | grep '^[<>]' | sed -E 's/ [0-9a-f]{32} +/ /'
fi
modid() { unzip -p "$1" fabric.mod.json 2>/dev/null | tr -d '\r' | grep -m1 -oE '"id"[[:space:]]*:[[:space:]]*"[^"]+"' | sed -E 's/.*"([^"]+)"$/\1/'; }
for j in "${JARS[@]}"; do
  id=$(modid "$j")
  if [ -n "$id" ]; then   # a newer build of a mod already in the modpack (e.g. PowerKeys) replaces it
    for m in "$MODS"/*.jar; do
      if [ "$(modid "$m")" = "$id" ]; then echo "replacing modpack $(basename "$m") ($id)"; rm -f "$m"; n=$((n-1)); fi
    done
  fi
  cp "$j" "$MODS/"
done
if [ ${#TESTS[@]} -gt 0 ]; then
  for j in "${TESTS[@]}"; do cp "$j" "$MODS/"; done
  cp "$(gjar net.fabricmc.fabric-api fabric-client-gametest-api-v1 "$GTV")" "$MODS/"
fi

rm -rf "$RUN/config" "$RUN/shaderpacks" "$RUN/resourcepacks"
if [ "$SET" = full ]; then
  cp -r "$SRC/config" "$RUN/config"
  for d in shaderpacks resourcepacks; do if [ -d "$SRC/$d" ]; then cp -r "$SRC/$d" "$RUN/$d"; fi; done
elif [ "$SET" = iris ] || [ "$SET" = dh ]; then
  if [ -d "$SRC/shaderpacks" ]; then cp -r "$SRC/shaderpacks" "$RUN/shaderpacks"; fi
  mkdir -p "$RUN/config"
  for f in iris.properties sodium-options.json; do if [ -f "$SRC/config/$f" ]; then cp "$SRC/config/$f" "$RUN/config/"; fi; done
  if [ "$SET" = dh ]; then
    if [ -d "$SRC/config/DistantHorizons" ]; then cp -r "$SRC/config/DistantHorizons" "$RUN/config/"; fi
    if [ -f "$SRC/config/DistantHorizons.toml" ]; then cp "$SRC/config/DistantHorizons.toml" "$RUN/config/"; fi
  fi
fi
echo "set=$SET: $n modpack jars + ${#JARS[@]} port jar(s) + ${#TESTS[@]} test jar(s) in $MODS"
