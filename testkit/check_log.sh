#!/usr/bin/env bash
# check_log.sh <game log>: failures that the tests do not see, because the mod broke in a thread of its own. Exit 1 if found.
# A mixin that fails when its class is loaded late; the same ERROR 2000 times (a queue that retries forever); a warning above 50 MB.
# shortcut: 2000 is above the noisiest healthy modpack log so far (398, structures); raise it if a healthy mod goes beyond.
[ -f "$1" ] || { sed -n 2,3p "$0"; exit 1; }
bad=0
m="$(grep -aoE 'Mixin transformation of [^ ]+ failed|InvalidInjectionException: .{0,200}' "$1" | sort | uniq -c | sort -rn | head -5)"
[ -z "$m" ] && grep -aqE 'MixinTransformerError' "$1" && m="$(grep -a -m3 MixinTransformerError "$1" | cut -c1-250)"
[ -z "$m" ] || { bad=1; echo "BROKEN MIXIN:"; echo "$m"; }
r="$(LC_ALL=C awk '/\/(ERROR|FATAL)\]/ { sub(/^\[[^]]*\] */, ""); gsub(/[0-9]+/, "#"); k = substr($0, 1, 200); if (k in c) c[k]++; else if (n < 20000) { n++; c[k] = 1 } }
  END { for (k in c) if (c[k] >= 2000) print c[k] " times: " k }' "$1")"
[ -z "$r" ] || { bad=1; echo "ENDLESS ERROR:"; echo "$r" | sort -rn | head -5; }
s=$(($(wc -c < "$1") / 1048576)); [ $s -lt 50 ] || echo "WARN log of $s MB: something writes without end"
exit $bad
