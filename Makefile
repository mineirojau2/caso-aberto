# Caso Aberto / Imaginarium monorepo. Run `make help` for the list of targets.
#
# Android (engine, sample) and Flutter (game) targets need the toolchain on the
# developer machine: Android SDK + NDK, JDK 17 and Flutter stable. A missing
# tool makes the target fail; nothing is installed silently.

PYTHON ?= python3
UV ?= uv
TRAINING := training

# Windows runs make through cmd.exe, which cannot run ./gradlew or shell tests like [ -x ... ].
ifeq ($(OS),Windows_NT)
GRADLEW := gradlew.bat
else
GRADLEW := ./gradlew
endif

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
	cd engine && $(GRADLEW) ktlintCheck detekt

engine-test:
	cd engine && $(GRADLEW) test

game-lint:
	cd game && flutter analyze

game-test:
	cd game && flutter test

build-android:
	cd engine && $(GRADLEW) assembleDebug

bench:
	@echo "bench: not implemented until Phase 1 (needs a physical device, see docs/device_lab.md)"; exit 1
