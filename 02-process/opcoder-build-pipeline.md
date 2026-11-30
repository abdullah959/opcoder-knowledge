# From commit to installed APK

There is no local Android SDK. Every build is GitHub Actions; the pipeline is the only path to a
binary.

## 1. Source

- Repo: `abdullah959/opcoder`, branch `main`, package `app.opcoder`.
- Version lives in `app/build.gradle.kts`: `versionCode` and `versionName` must be bumped together.
- Keystore: a PKCS#12 committed to the repo; `KEYSTORE_BASE64` overrides it when the secret is set.

## 2. Workflow

`.github/workflows/build.yml`, job `build`, triggered on any push to `main`:

1. JDK 17, Android SDK platform 36 + build-tools 35.0.0
2. `gradle :app:assembleRelease --no-daemon`
3. print sha256 and size into the step summary
4. `apksigner verify --print-certs` — must print signer `CN=OPcoder`
5. upload artifact `opcoder-apk` (30 day retention)

## 3. Publish

1. Wait for the run: `GET /repos/abdullah959/opcoder/actions/runs/<id>` until `completed success`.
2. `GET .../runs/<id>/artifacts` → download the zip → extract `app-release.apk`.
3. Create the release in `abdullah959/opcoder-releases` (tag `vX.Y.Z`) with release notes and
   attach `OPcoder-X.Y.Z.apk` (name starts with `OPcoder-`, otherwise Android's installer shows a
   truncated label).
4. Verify: downloaded sha256 equals the one the workflow printed; certificate digest equals the
   previous release's certificate digest.

## 4. Verification that actually means something

| Claim | Proof |
| --- | --- |
| "the build passed" | run `conclusion == success` |
| "the APK is that build" | sha256 of the downloaded file == CI's sha256 |
| "it installs over the old one" | same certificate SHA-256 digest as the previous release |
| "the feature is in it" | string/symbol found inside the APK (dex, resources, assets) |
| "the UI looks right" | screenshot from a device or browser |

## 5. Failure modes seen so far

- R8/compile errors only appear in CI — Kotlin code must be written defensively.
- Kotlin local declarations must precede their use; `orEmpty()` on an `IntArray?` does not exist.
- `GradientDrawable.setColor` takes an `Int` or `ColorStateList`, not a hex string.
- Asset JS is checked in; a syntax error there fails nothing in CI, so run `node --check`.
- The Android SDK job (`android-actions/setup-android@v3`) is broken on the runner; the workflow
  installs packages with `sdkmanager` directly.
