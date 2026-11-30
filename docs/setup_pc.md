# Setup on the development PC (Windows, PowerShell)

Run these once, in the folder `C:\Users\ps3le\.gemini\antigravity\scratch\caso-aberto`, after the branch `phase-0-foundation` is cloned or copied there.

## 1. Tools

- JDK 17 (Temurin) and Android Studio, which installs the Android SDK.
- In Android Studio: SDK Manager, then install **Android SDK Platform 35**, **Build-Tools** and **NDK (Side by side) 27.0.12077973**, plus **CMake 3.22.1**.
- Flutter stable, with `flutter config --enable-android`.
- Python 3.11 and `uv`.

## 2. Engine (Android library and sample app)

```powershell
cd engine
# Tell Gradle where the SDK is (Android Studio writes this file on its own)
echo "sdk.dir=C:\\Users\\ps3le\\AppData\\Local\\Android\\Sdk" > local.properties
.\gradlew.bat assembleDebug
.\gradlew.bat test
.\gradlew.bat ktlintCheck detekt
```

The sample app is `engine/sample`. Install it on a physical device with `adb install`, or press Run in Android Studio.

## 3. Flutter game (generates the Android folders and the bridge)

```powershell
cd game
flutter create . --project-name caso_aberto --platforms=android
flutter pub get
flutter analyze
flutter test
```

Then:

1. Copy `game/android-bridge/ImaginariumBridge.kt` into `game/android/app/src/main/kotlin/dev/imaginarium/game/`.
2. In `game/android/app/build.gradle.kts`, add `implementation(project(":imaginarium"))` and set the engine path in `game/android/settings.gradle.kts`: `include(":imaginarium"); project(":imaginarium").projectDir = file("../../engine/imaginarium")`.
3. In `MainActivity.kt`, override `configureFlutterEngine(flutterEngine)` and call `ImaginariumBridge.register(flutterEngine)`.
4. `flutter run -d <device>` shows "Imaginarium native OK" on the first screen.

## 4. Python training

```powershell
cd training
uv sync --group dev
uv run pytest
uv run ruff check .
uv run mypy
```

## 5. Make (optional)

With Git Bash or WSL: `make setup`, `make lint`, `make test`, `make build-android`.

## What this does not prove

Phase 0 is done only when the app runs on a physical device and shows the message from C++ (CLAUDE.md, section 8). Until then, the Gradle and Flutter parts are unverified.
