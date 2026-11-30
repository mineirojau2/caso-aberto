# Caso Aberto / Imaginarium monorepo. Run `make help` for the list of targets.
#
# Android (engine, sample) and Flutter (game) targets need the toolchain on the
# developer machine: Android SDK + NDK, JDK 17 and Flutter stable. They fail
# with a clear message if the tool is missing; nothing is installed silently.

PYTHON ?= python3
UV ?= uv
TRAINING := training

.PHONY: help setup lint test build-android bench training-setup game-setup game-lint game-test engine-lint engine-test

help:
	@echo "Targets:"
	@echo "  setup           install Python dependencies (training/)"
	@echo "  lint            lint Python (ruff, mypy) and check Kotlin/C++/Flutter when their tools exist"
	@echo "  test            run all tests that the local machine can run"
	@echo "  build-android   assemble the engine .aar and the sample app (needs Android SDK + NDK)"
	@echo "  bench           run the device bench (needs a physical Android device over adb)"

setup: training-setup

training-setup:
	cd $(TRAINING) && $(UV) sync --group dev

lint: training-lint
	@$(MAKE) --no-print-directory engine-lint
	@$(MAKE) --no-print-directory game-lint

training-lint:
	cd $(TRAINING) && $(UV) run ruff check . && $(UV) run ruff format --check . && $(UV) run mypy

test: training-test
	@$(MAKE) --no-print-directory engine-test
	@$(MAKE) --no-print-directory game-test

training-test:
	cd $(TRAINING) && $(UV) run pytest

engine-lint:
	@if [ -x engine/gradlew ]; then cd engine && ./gradlew ktlintCheck detekt; \
	else echo "engine-lint: skipped (engine/gradlew not present yet, see docs/STATUS.md)"; fi

engine-test:
	@if [ -x engine/gradlew ]; then cd engine && ./gradlew test; \
	else echo "engine-test: skipped (engine/gradlew not present yet, see docs/STATUS.md)"; fi

game-lint:
	@if [ -f game/pubspec.yaml ]; then cd game && flutter analyze; \
	else echo "game-lint: skipped (game/pubspec.yaml not present yet, see docs/STATUS.md)"; fi

game-test:
	@if [ -f game/pubspec.yaml ]; then cd game && flutter test; \
	else echo "game-test: skipped (game/pubspec.yaml not present yet, see docs/STATUS.md)"; fi

build-android:
	@if [ -x engine/gradlew ]; then cd engine && ./gradlew assembleRelease; \
	else echo "build-android: needs engine/gradlew (Android SDK and NDK on this machine)"; exit 1; fi

bench:
	@echo "bench: not implemented until Phase 1 (needs a physical device, see docs/device_lab.md)"; exit 1
