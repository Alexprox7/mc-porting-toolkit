#!/usr/bin/env bash
# check_clash.sh <mojang-named MC jar> <mod classes dir or dev jar>...   see CheckInterfaceClash.java
J="${JAVA_HOME:?set JAVA_HOME to a JDK 21}/bin/java"; CP=""
for a in asm asm-tree; do CP="$CP$(cygpath -m "$(find ~/.gradle -name "$a-9*.jar" -not -name "*sources*" | sort | tail -1)");"; done
"$J" -cp "$CP" "$(cygpath -m "$(dirname "$0")")/CheckInterfaceClash.java" "$@"
