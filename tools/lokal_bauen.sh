#!/usr/bin/env bash
# Baut die APK ohne Gradle und ohne Google-Server, nur mit Ubuntu-Paketen:
#   aapt apksigner zipalign dalvik-exchange libandroid-23-java kotlin openjdk-17-jdk-headless
# Der normale Weg ist der GitHub-Build (.github/workflows/build.yml).
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=${1:-1.0.0}; CODE=${2:-100}
SDK=/usr/lib/android-sdk/platforms/android-23/android.jar
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64; export PATH="$JAVA_HOME/bin:$PATH"
B=local-build; rm -rf $B; mkdir -p $B/{gen,cls,dex}
S=app/src/main
sed 's/<manifest /<manifest package="ch.reinhard.adventskalender" /' $S/AndroidManifest.xml > $B/AndroidManifest.xml
aapt2 compile --dir $S/res -o $B/res.zip
aapt2 link -o $B/roh.apk -I $SDK --manifest $B/AndroidManifest.xml -A $S/assets --java $B/gen \
  --min-sdk-version 26 --target-sdk-version 35 --version-code "$CODE" --version-name "$VERSION" $B/res.zip
kotlinc $S/java $B/gen -cp $SDK -jvm-target 1.8 -no-jdk -d $B/cls
javac -nowarn -source 8 -target 8 -cp $SDK -d $B/cls $(find $B/gen -name R.java)
STD=$(ls /usr/share/java/kotlin-stdlib-1*.jar /usr/share/java/kotlin-stdlib.jar 2>/dev/null | head -1)
dalvik-exchange --dex --min-sdk-version=26 --output=$B/dex/classes.dex $B/cls "$STD"
(cd $B/dex && zip -q ../roh.apk classes.dex)
zipalign -f -p 4 $B/roh.apk $B/ausgerichtet.apk
OUT=$B/Adventskalender-$VERSION.apk
apksigner sign --ks app/adventskalender.keystore --ks-key-alias adventskalender \
  --ks-pass pass:adventskalender-familie --key-pass pass:adventskalender-familie --out "$OUT" $B/ausgerichtet.apk
apksigner verify --verbose --min-sdk-version 26 "$OUT" | head -5
echo "Fertig: $OUT"
