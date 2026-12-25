#!/usr/bin/env bash
# All the static checks of a compiled port in one go, in parallel, for every module of the Gradle build.
# Usage: static_all.sh <Gradle project> [-v 1.21.4] [-g] [-m <mods folder>]     run it after a build; -g: ask Gradle for the classpath again
# Reads fabric.mod.json for mixin configs and access widener. Writes only to a temp folder (path printed at the end).
# -m: mixins on other mods are checked against its jars (default: the project's run-prod/mods, the last copy of the modpack).
# Exit 1 if a check fails. check_traps and lost_overrides are lists to read, not failures.
HERE="$(cd "$(dirname "$0")" && pwd)"; . "$HERE/lib.sh"; export JAVA_HOME="$JDK"
P=""; V=1.21.4; FRESH=""; MODS=""
while [ $# -gt 0 ]; do case "$1" in -v) V="$2"; shift 2 ;; -g) FRESH=1; shift ;; -m) MODS="$2"; shift 2 ;; -*) echo "unknown option $1"; exit 1 ;; *) P="$1"; shift ;; esac; done
[ -f "$P/gradlew" ] || { sed -n 2,7p "$0"; exit 1; }
P="$(cd "$P" && pwd)"; MODS="${MODS:-$P/run-prod/mods}"; if [ -d "$MODS" ]; then MODS=(--mods "$(cygpath -m "$MODS")"); else MODS=(); fi; MC="$(mcjar "$V")" || exit 1
OUT="${TMPDIR:-/tmp}/static_all-$(echo "$P" | md5sum | cut -c1-8)"; mkdir -p "$OUT"; rm -rf "$OUT"/m[0-9]*
if [ -n "$FRESH" ] || [ ! -s "$OUT/cp.txt" ] || [ -n "$(find "$P" -maxdepth 2 -name '*.gradle' -newer "$OUT/cp.txt")" ]; then
  cat > "$OUT/cp.gradle" <<'G'
allprojects { afterEvaluate { p -> if (p.extensions.findByName('sourceSets')) p.tasks.register('mcportClasspath') {
  doLast { println 'MCPORT-CP|' + p.projectDir + '|' + p.sourceSets.main.runtimeClasspath.files.findAll { it.exists() }.join(File.pathSeparator) } } } }
G
  (cd "$P" && ./gradlew -I "$(cygpath -m "$OUT/cp.gradle")" mcportClasspath --offline -q --console=plain) > "$OUT/gradle.log" 2>&1 || { tail -20 "$OUT/gradle.log"; exit 1; }
  grep '^MCPORT-CP|' "$OUT/gradle.log" | tr -d '\r' > "$OUT/cp.txt"
fi
n=0; jobs=()
run() { local name="$1"; shift; ( "$@" > "$OUT/m$n/$name.txt" 2>&1; echo $? > "$OUT/m$n/$name.rc" ) & jobs+=("$n/$name"); }
while IFS='|' read -r _ dir cp; do
  D="$(cygpath -m "$dir")"; J="$D/src/main/java"; R="$D/src/main/resources"; C="$D/build/classes/java/main"
  [ -d "$C" ] || { echo "== $D: not compiled, skipped"; continue; }
  n=$((n+1)); mkdir -p "$OUT/m$n"; echo "$D" > "$OUT/m$n/dir"; echo "$cp" > "$OUT/m$n/cp"
  mapfile -t CFG < <(python -X utf8 -c "
import json,sys
m=json.load(open(sys.argv[1]+'/fabric.mod.json',encoding='utf-8'),strict=False)
print(m.get('accessWidener',''))
for x in m.get('mixins',[]): print(sys.argv[1]+'/'+(x if isinstance(x,str) else x['config']))" "$R" 2>/dev/null | tr -d '\r')
  run check_clash bash "$HERE/check_clash.sh" "$MC" "$C"
  run check_traps python -X utf8 "$HERE/check_traps.py" "$D"
  run lost_overrides "$JDK/bin/java" "$(cygpath -m "$HERE/CheckLostOverrides.java")" "$C" "$(cygpath -m "$OUT/m$n/cp")"
  [ -z "${CFG[0]}" ] || run check_aw python -X utf8 "$HERE/check_aw.py" "$R/${CFG[0]}" --mc "$V"
  if [ ${#CFG[@]} -gt 1 ]; then
    IFS="$SEP" read -ra JARS <<< "$cp"; JARS=($(printf '%s\n' "${JARS[@]}" | grep '\.jar$' | grep -v 'minecraft-merged' | tr '\\' '/' | grep -E 'remapped_mods|devlibs|dev-libs' | grep -v ' '))
    run mixincheck python -X utf8 "$HERE/mixincheck.py" "$J" "${CFG[@]:1}" --mc "$V" "${MODS[@]}" -- "${JARS[@]}"
    run check_shadows python -X utf8 "$HERE/check_shadows.py" "$J" --mc "$V"
    run check_locals python -X utf8 "$HERE/check_locals.py" "$J" --mc "$V"
    run check_ordinals python -X utf8 "$HERE/check_ordinals.py" "$J" --jar "$MC"
  fi
done < "$OUT/cp.txt"
wait; bad=0; last=""
[ $n -gt 0 ] || { echo "no compiled module in $P"; exit 1; }
for j in "${jobs[@]}"; do
  m="$OUT/m${j%%/*}"; k="${j#*/}"; rc=$(cat "$m/$k.rc"); [ "$last" = "$m" ] || { echo "== $(cat "$m/dir")"; last="$m"; }
  case "$k" in check_traps|lost_overrides) s=READ; grep -q Traceback "$m/$k.txt" && { s=BROKEN; bad=1; } ;; *) s=ok; [ "$rc" = 0 ] || { s="FAIL"; bad=1; } ;; esac
  printf '%-15s %-6s %s\n' "$k" "$s" "$(tail -1 "$m/$k.txt" | cut -c1-160)"
  [ "$s" = ok ] || head -25 "$m/$k.txt" | cut -c1-260 | sed 's/^/    /'
done
echo "full output: $OUT"; exit $bad
