#!/usr/bin/env bash
set -euo pipefail
ROOT="/home/antigravity/engmaster-2027/android-twa"
BT="/opt/android-sdk/build-tools/35.0.0"
PLATFORM="/opt/android-sdk/platforms/android-35/android.jar"
BUILD="$ROOT/build_direct"
rm -rf "$BUILD"
mkdir -p "$BUILD"/{res_flat,gen,classes,dex}

# 1. Compile Android resources
"$BT/aapt2" compile --dir "$ROOT/app/src/main/res" -o "$BUILD/res_flat/res.zip"

# 2. Link resources + AndroidManifest.xml -> unsigned base APK + R.java
"$BT/aapt2" link \
  -I "$PLATFORM" \
  --manifest "$ROOT/app/src/main/AndroidManifest.xml" \
  -R "$BUILD/res_flat/res.zip" \
  --java "$BUILD/gen" \
  --auto-add-overlay \
  -o "$BUILD/app-unaligned.apk"

# 3. Compile Java sources (Java 11 bytecode for Android D8)
javac --release 11 \
  -cp "$PLATFORM" \
  -d "$BUILD/classes" \
  "$BUILD/gen/run/cloud/engmasterkh/twa/R.java" \
  "$ROOT/src/run/cloud/engmasterkh/twa/TwaLauncherActivity.java"

# 4. Convert .class -> classes.dex
"$BT/d8" --release --min-api 23 --lib "$PLATFORM" \
  --output "$BUILD/dex" \
  $(find "$BUILD/classes" -name "*.class")

# 5. Add classes.dex into APK
(cd "$BUILD/dex" && zip -q -u "$BUILD/app-unaligned.apk" classes.dex)

# 6. Zipalign (4-byte alignment required for Android 11+)
"$BT/zipalign" -f -p 4 "$BUILD/app-unaligned.apk" "$BUILD/app-aligned.apk"

# 7. Sign with release keystore (v1 + v2 + v3 signatures for all Android versions!)
OUT_APK="$ROOT/dist/EngMaster-2027-v1.0.apk"
"$BT/apksigner" sign \
  --ks "$ROOT/engmaster-release.keystore" \
  --ks-key-alias engmaster2027 \
  --ks-pass "pass:${ENGMASTER_KS_PASS}" \
  --key-pass "pass:${ENGMASTER_KS_PASS}" \
  --v1-signing-enabled true \
  --v2-signing-enabled true \
  --v3-signing-enabled true \
  --out "$OUT_APK" \
  "$BUILD/app-aligned.apk"

# 8. Verify APK signature & manifest metadata!
"$BT/apksigner" verify --verbose --print-certs "$OUT_APK"
"$BT/aapt2" dump badging "$OUT_APK" | head -n 12
ls -lh "$OUT_APK"
