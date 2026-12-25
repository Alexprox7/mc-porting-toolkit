#!/usr/bin/env bash
# One command for a test in a copy of the modpack: waits for its turn, refills run-prod, launches, prints the result lines.
# Usage: run_modpack.sh -p <Loom project> [-o log] [-T seconds] [-J "-Dprop=..."] [-G <gradle arg>]... -- <prepare-prod.sh options>
#   e.g. run_modpack.sh -p port -J "-Dmcport.test.only=raid" -- -j port/build/libs/mymod.jar -t port/build/libs/mymod-gametest.jar
# The turn is the folder .turno-minecraft next to the ports (env TURN): one Minecraft at a time for all the chats. It holds who
# has it; it is released on every exit. A turn left by a dead session is reported, never removed: check, then delete it by hand.
# The full modpack takes more than 10 minutes: run it in the background and wait for the "== done" line.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; TURN="${TURN:-$HERE/../../.turno-minecraft}"
P=""; LOG=""; LIMIT=3000; JVM=""; G=()
while [ $# -gt 0 ]; do case "$1" in
  -p) P="$2"; shift 2 ;; -o) LOG="$2"; shift 2 ;; -T) LIMIT="$2"; shift 2 ;; -J) JVM="$2"; shift 2 ;; -G) G+=("$2"); shift 2 ;;
  --) shift; break ;; *) echo "unknown option $1"; exit 1 ;; esac; done
[ -f "$P/gradlew" ] && [ $# -gt 0 ] || { sed -n 2,9p "$0"; exit 1; }
LOG="${LOG:-$P/modpack-$(date +%m%d-%H%M%S).log}"   # a new name each time: an old log read while waiting looks like a new failure
w=0; until mkdir "$TURN" 2>/dev/null; do
  [ $((w % 30)) = 0 ] && echo "waiting for the turn, held by: $(cat "$TURN/owner" 2>/dev/null || echo unknown)"; w=$((w+1)); sleep 10; done
trap 'rm -f "$TURN/owner"; rmdir "$TURN"' EXIT
echo "$(basename "$(realpath "$P")") pid $$ since $(date '+%F %T')" > "$TURN/owner"
bash "$HERE/prepare-prod.sh" -c -r "$P/run-prod" "$@"
export JAVA_HOME="${JAVA_HOME:?set JAVA_HOME to a JDK 21}"
export JAVA_TOOL_OPTIONS="-Dfabric.client.gametest -Dfabric.client.gametest.disableNetworkSynchronizer=true -Xmx6G $JVM"
rc=0; (cd "$P" && timeout "$LIMIT" ./gradlew runProductionModpackClient --console=plain "${G[@]}") > "$LOG" 2>&1 || rc=$?
grep -E "TEST\] .*(FAIL|SUMMARY|RESULT|ALL PASSED)|AUDIT\] RESULT|[Gg]ame crashed|has crashed|Incompatible mods|Mixin apply failed|^BUILD" "$LOG" | cut -c1-300 | awk '!s[$0]++' | tail -40 || true
bash "$HERE/check_log.sh" "$LOG" || [ $rc != 0 ] || rc=3   # green tests do not see a mod that broke in its own thread
grep -qE "TEST\] .*(FAIL|SUMMARY|RESULT|ALL PASSED)|AUDIT\] RESULT" "$LOG" || echo "== INCOMPLETE: no final result line, the suite stopped halfway"
echo "== done: exit $rc$([ $rc = 124 ] && echo ' (timeout)'; [ $rc = 3 ] && echo ' (tests ended, but the log has broken mixins or endless errors)'), PASS $(grep -c 'TEST\] PASS' "$LOG" || true), log $LOG"
exit $rc
