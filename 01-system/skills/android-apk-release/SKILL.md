---
name: android-apk-release
description: Build, sign and ship the OPcoder APK on GitHub Actions when no local Android SDK, JDK or Gradle is available. Covers the workflow file, keystore secrets, versioning, and the recurring Gradle/Android failure modes (R8, WebView JS bridge, cleartext, native libs, 16 KB pages).
---

# Android APK release via GitHub Actions

The build environment has **no working JDK, Gradle or Android SDK** (`java` hangs; only `aapt2`
exists). Never promise a local `./gradlew assembleRelease`. The APK is built on GitHub Actions
and downloaded by the user.

## Prerequisites that must exist in the repo

```
settings.gradle.kts
build.gradle.kts
gradle.properties
gradle/wrapper/gradle-wrapper.properties   (no jar needed: use gradle/actions/setup-gradle)
app/build.gradle.kts
app/src/main/AndroidManifest.xml
app/src/main/java/app/opcoder/...
app/src/main/res/...
.github/workflows/build.yml
```

Use the Gradle **wrapper only through `gradle/actions/setup-gradle@v4`** with an explicit
`gradle-version`, so no binary wrapper jar has to be committed.

## Workflow shape

```yaml
name: build-apk
on:
  push: { branches: [main] }
  workflow_dispatch:
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: "17" }
      - uses: android-actions/setup-android@v3
      - uses: gradle/actions/setup-gradle@v4
        with: { gradle-version: "8.11.1" }
      - name: Decode keystore
        if: ${{ secrets.KEYSTORE_BASE64 != '' }}
        run: echo "${{ secrets.KEYSTORE_BASE64 }}" | base64 -d > app/opcoder.jks
      - name: Build
        run: gradle :app:assembleRelease --no-daemon --stacktrace
      - uses: actions/upload-artifact@v4
        with:
          name: opcoder-apk
          path: app/build/outputs/apk/release/*.apk
```

Signing config reads env vars and falls back to **debug signing** when secrets are absent, so the
first build still produces an installable APK:

```kotlin
signingConfigs {
    create("release") {
        val ks = System.getenv("KEYSTORE_PATH") ?: "opcoder.jks"
        if (file(ks).exists()) {
            storeFile = file(ks)
            storePassword = System.getenv("KEYSTORE_PASSWORD")
            keyAlias = System.getenv("KEY_ALIAS")
            keyPassword = System.getenv("KEY_PASSWORD")
        }
    }
}
buildTypes {
    release {
        isMinifyEnabled = true
        signingConfig = if (file(System.getenv("KEYSTORE_PATH") ?: "opcoder.jks").exists())
            signingConfigs.getByName("release") else signingConfigs.getByName("debug")
    }
}
```

Secrets to set once: `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS`, `KEY_PASSWORD`.
Generate the keystore **once** and keep it outside the repo; losing it means the user must
uninstall before installing a later build (different signature).

## Failure modes seen in practice

| Symptom | Cause | Fix |
|---|---|---|
| `Unsupported class file major version` | JDK 21 with old AGP | pin JDK 17 |
| `compileSdk 36 not found` | old SDK in runner | `android-actions/setup-android@v3` + `sdkmanager "platforms;android-36"` |
| `R8: Missing class org.bouncycastle...` | aggressive stripping | `-dontwarn`/`-keep` for the exact package |
| WebView `Android` bridge undefined | R8 renamed the `@JavascriptInterface` methods | `-keepclassmembers class app.opcoder.bridge.** { @android.webkit.JavascriptInterface <methods>; }` |
| `net::ERR_CLEARTEXT_NOT_PERMITTED` | localhost HTTP blocked | `android:usesCleartextTraffic="true"` + network security config |
| `UnsatisfiedLinkError` for a `.so` | ABI split / wrong filter | `abiFilters += "arm64-v8a"`, keep `extractNativeLibs` as needed |
| Install fails on Android 15+ | 16 KB page size requirement | build native libs with 16 KB alignment; flag early |
| APK 200 MB+ | vendored web dist duplicated | compress assets, use `aaptOptions { noCompress }` only for `.7z` |
| `lint` fails the build | default `lintVital` in release | `lint { abortOnError = false }` for CI, fix warnings later |

## Versioning

- `versionCode` must strictly increase for an update install.
- Keep `versionName` human-readable (`0.1.0`, `0.2.0`).
- Tag releases: `git tag v0.1.0 && git push --tags`.

## Verify an APK without installing

```bash
aapt2 dump badging app-release.apk | head -20        # package, versionCode, sdk levels
unzip -l app-release.apk | grep -E 'lib/|assets/' | head
apksigner verify --print-certs app-release.apk       # if apksigner is present
```

`aapt2` is the only one guaranteed here; use `unzip -l` and the workflow log for the rest.

## Handoff to the user

Always tell them plainly:

1. open the Actions run → download the `opcoder-apk` artifact → it is a `.zip`
2. unzip on the phone → tap the `.apk`
3. Android will warn about unknown sources — that is expected for a sideloaded build
4. first launch downloads the ~1 GB layer stack, so use Wi-Fi and keep the app foregrounded

Never say "it is installed" or "it works" until the user confirms the app opened on their phone.
