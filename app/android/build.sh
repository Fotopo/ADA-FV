#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
sdk="${ANDROID_HOME:-$HOME/Android/Sdk}"
tools="$sdk/build-tools/34.0.0"
platform="$sdk/platforms/android-34/android.jar"
web="$here/../visor/analisis_srne.html"
icon="$here/res/drawable-nodpi/ic_launcher.png"
build="$here/build"
assets="$build/assets"
keystore="${ADA_FV_KEYSTORE:-$HOME/.android/debug.keystore}"

# Android build-tools 34's D8 is compatible with JDK 11, not newer local JDK 27.
if [[ -z "${JAVA_HOME:-}" && -x /usr/lib/jvm/java-11-openjdk/bin/java ]]; then
  export JAVA_HOME=/usr/lib/jvm/java-11-openjdk
  export PATH="$JAVA_HOME/bin:$PATH"
fi

if [[ ! -f "$platform" || ! -x "$tools/aapt2" || ! -x "$tools/d8" ]]; then
  echo "Android SDK platform 34 and build-tools 34.0.0 are required." >&2
  exit 1
fi
if [[ ! -f "$web" ]]; then
  echo "Monitor HTML not found: $web" >&2
  exit 1
fi
if [[ ! -f "$icon" ]]; then
  echo "Launcher icon not found: $icon" >&2
  exit 1
fi

rm -rf "$build/classes"
mkdir -p "$assets" "$build/classes" "$build/compiled" "$here/output"
cp "$web" "$assets/monitor.html"
javac --release 8 -classpath "$platform" -d "$build/classes" \
  "$here"/src/org/adafv/srne/*.java
"$tools/d8" --min-api 24 --lib "$platform" \
  --output "$build" "$build"/classes/org/adafv/srne/*.class
"$tools/aapt2" compile "$icon" -o "$build/compiled"
"$tools/aapt2" link --manifest "$here/AndroidManifest.xml" \
  -I "$platform" --min-sdk-version 24 --target-sdk-version 28 \
  --version-code 9 --version-name 1.8 \
  -A "$assets" -o "$build/unsigned.apk" \
  -R "$build/compiled/drawable-nodpi_ic_launcher.png.flat"
(
  cd "$build"
  zip -q -u unsigned.apk classes.dex
)
"$tools/zipalign" -f -p 4 "$build/unsigned.apk" "$build/aligned.apk"

if [[ ! -f "$keystore" ]]; then
  mkdir -p "$(dirname "$keystore")"
  keytool -genkeypair -noprompt -keystore "$keystore" -alias androiddebugkey \
    -storepass android -keypass android -keyalg RSA -keysize 2048 \
    -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
fi
"$tools/apksigner" sign --ks "$keystore" --ks-key-alias androiddebugkey \
  --ks-pass pass:android --key-pass pass:android \
  --out "$here/output/ada-fv-monitor.apk" "$build/aligned.apk"
"$tools/apksigner" verify "$here/output/ada-fv-monitor.apk"
echo "APK: $here/output/ada-fv-monitor.apk"
