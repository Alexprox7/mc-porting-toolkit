#!/usr/bin/env bash
# Shared helpers for the testkit scripts (Git Bash). Source it: . "$(dirname "$0")/lib.sh"
# Everything is looked up in the local Gradle caches: nothing is downloaded.
JDK="${JAVA_HOME:-$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")}"   # a JDK 21
SEP=";"
if ! command -v cygpath >/dev/null; then   # Linux (cloud sessions): same paths, ":" in the classpath
  cygpath() { echo "${@: -1}"; }; SEP=":"
fi
command -v python >/dev/null || python() { python3 "$@"; }
H="$(cygpath -m "$HOME")"
G="$H/.gradle/caches/modules-2/files-2.1"
LOOM="$H/.gradle/caches/fabric-loom"

# gjar <group> <artifact> [version]: newest cached jar (or the given version), sources excluded
gjar() {
  local v="${3:-$(ls "$G/$1/$2" 2>/dev/null | sort -V | tail -1)}"
  local j; j=$(find "$G/$1/$2/$v" -name "$2-*.jar" ! -name "*-sources.jar" 2>/dev/null | head -1)
  [ -n "$j" ] || { echo "missing in Gradle cache: $1:$2:${3:-latest}" >&2; return 1; }
  echo "$j"
}

# mcjar <mc version>: Minecraft merged jar with Mojang names (prefers plain officialMojangMappings, hash.2198)
mcjar() {
  local d="$LOOM/minecraftMaven/net/minecraft/minecraft-merged"
  local j; j=$(ls "$d"/"$1"-loom.mappings.*hash.2198-v2/*.jar 2>/dev/null | grep -v sources | head -1)
  [ -n "$j" ] || j=$(ls "$d"/"$1"-loom.mappings.*/*.jar 2>/dev/null | grep -v sources | head -1)
  [ -n "$j" ] || { echo "no Minecraft $1 jar in the Loom cache: build a $1 project once" >&2; return 1; }
  echo "$j"
}

# mcmap <mc version>: Loom tiny v2 mappings (intermediary + named) for that version
mcmap() {
  local m; m=$(ls "$LOOM/$1"/loom.mappings.*hash.2198-v2/mappings.tiny 2>/dev/null | head -1)
  [ -n "$m" ] || m=$(ls "$LOOM/$1"/loom.mappings.*/mappings.tiny 2>/dev/null | head -1)
  [ -n "$m" ] || { echo "no $1 mappings in the Loom cache" >&2; return 1; }
  echo "$m"
}
