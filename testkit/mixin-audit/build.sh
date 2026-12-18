#!/usr/bin/env bash
# Builds mcport-mixin-audit-TEST-ONLY.jar. No Minecraft names are compiled in: the same jar works in dev and
# production and on any Minecraft version with Fabric Loader >= 0.16 (Fabric API reached by reflection).
set -e
cd "$(dirname "$0")"; . ../lib.sh
CP="$(gjar net.fabricmc fabric-loader 0.16.14);$(gjar net.fabricmc sponge-mixin 0.15.5+mixin.0.8.7)"
rm -rf out && mkdir out
"$JDK/bin/javac" -proc:none --release 21 -cp "$CP" -d out src/mcport/audit/AuditMod.java
cp res/fabric.mod.json out/ && (cd out && "$JDK/bin/jar" cf ../mcport-mixin-audit-TEST-ONLY.jar .)
rm -rf out
echo "built $(pwd)/mcport-mixin-audit-TEST-ONLY.jar"
