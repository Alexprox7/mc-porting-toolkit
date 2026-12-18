#!/usr/bin/env bash
# Builds the TEST-ONLY functional test jar against Mojang-named jars, then (with -r) remaps it to intermediary
# for production copies of the modpack.
# Usage: build.sh -p <Loom project of the port> [-v 1.21.4] [-cp "port-dev.jar;other.jar"] [-s src dir] [-r]
#   -p   a Loom project that depends on fabric-client-gametest-api-v1 (its remapped copy is used to compile)
#   -cp  the port's own dev jars and libraries the test imports (named, from build/devlibs or build/libs)
#   -s   source folder (default: src next to this script); res-fabric.mod.json is taken from its parent
#   -r   also write the -intermediary.jar for production (run-prod / Prism test copies)
# Add the port's mod ids to "depends" in res-fabric.mod.json, so the test never runs without the port.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; . "$HERE/lib.sh" 2>/dev/null || . "$HERE/../lib.sh"
V=1.21.4; P=""; EXTRA=""; SRC="$HERE/src"; REMAP=""
while [ $# -gt 0 ]; do case "$1" in
  -p) P="$2"; shift 2 ;; -v) V="$2"; shift 2 ;; -cp) EXTRA=";$2"; shift 2 ;; -s) SRC="$(cd "$2" && pwd)"; shift 2 ;;
  -r) REMAP=1; shift ;; *) echo "unknown option $1"; exit 1 ;; esac; done
[ -n "$P" ] || { sed -n 2,10p "$0"; exit 1; }
MC=$(mcjar "$V")
GT=$(find "$P/.gradle/loom-cache/remapped_mods" -name "fabric-client-gametest-api-v1-*.jar" ! -name "*sources*" 2>/dev/null | head -1)
[ -n "$GT" ] || { echo "no remapped fabric-client-gametest-api-v1 in $P/.gradle (add it to the project and build once)"; exit 1; }
CP="$MC;$(cygpath -m "$GT");$(gjar net.fabricmc fabric-loader 0.17.0)$EXTRA"
# libraries Minecraft itself needs to resolve signatures
for j in $(find "$G/com.mojang" "$G/com.google.guava" "$G/it.unimi.dsi" "$G/org.joml" "$G/org.apache.commons/commons-lang3" -name "*.jar" ! -name "*sources*"); do CP="$CP;$j"; done
OUT="$(dirname "$SRC")"; NAME="mcport-functional-test-TEST-ONLY"
rm -rf "$OUT/out" && mkdir "$OUT/out"
trap 'rm -rf "$OUT/out"' EXIT
(cd "$SRC" && "$JDK/bin/javac" -proc:none --release 21 -nowarn -cp "$CP" -d "$OUT/out" $(find . -name "*.java"))
cp "$OUT/res-fabric.mod.json" "$OUT/out/fabric.mod.json"
(cd "$OUT/out" && "$JDK/bin/jar" cf "../$NAME.jar" .)
rm -rf "$OUT/out"
echo "built $OUT/$NAME.jar (Mojang names: dev client only)"
if [ -n "$REMAP" ]; then
  TR=$(gjar net.fabricmc tiny-remapper 0.11.1)
  ASM=""; for a in asm asm-commons asm-tree asm-util asm-analysis; do ASM="$ASM;$(gjar org.ow2.asm $a 9.8)"; done
  MIO=$(gjar net.fabricmc mapping-io)
  IFS=";" read -ra LIBS <<< "$CP" # the class hierarchy is needed to remap inherited members
  "$JDK/bin/java" -cp "$TR$ASM;$MIO" net.fabricmc.tinyremapper.Main "$OUT/$NAME.jar" "$OUT/$NAME-intermediary.jar" "$(mcmap "$V")" named intermediary "${LIBS[@]}"
  echo "remapped -> $OUT/$NAME-intermediary.jar (production)"
fi
