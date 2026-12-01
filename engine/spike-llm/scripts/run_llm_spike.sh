#!/usr/bin/env bash
# Functional test for the llama.cpp spike on the host.
# Needs a GGUF model: set LLM_MODEL_PATH. Without it the test is skipped (exit 77).
# This checks that the runtime loads a model and answers in Portuguese.
# It is NOT a device measurement: timings from here are marked HOST in the report.
set -euo pipefail

here="$(cd "$(dirname "$0")/.." && pwd)"
build_dir="${BUILD_DIR:-$here/build}"

if [[ -z "${LLM_MODEL_PATH:-}" || ! -f "$LLM_MODEL_PATH" ]]; then
  echo "SKIP: set LLM_MODEL_PATH to a GGUF file (e.g. qwen2.5-0.5b-instruct-q4_k_m.gguf)"
  exit 77
fi

cmake -S "$here" -B "$build_dir" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$build_dir" --target llm_spike -j "$(nproc 2>/dev/null || echo 2)" >/dev/null

out="$("$build_dir/llm_spike" "$LLM_MODEL_PATH" "Responda em português: qual é a capital do Brasil?" 40)"
echo "$out"

result_line="$(grep '^SPIKE_RESULT' <<<"$out" || true)"
if [[ -z "$result_line" ]]; then
  echo "FAIL: no SPIKE_RESULT line" >&2
  exit 1
fi
# Byte-based pattern: works in any locale (the accent is multibyte in UTF-8).
if ! grep -qiE "bras[^ ]*lia" <<<"$out"; then
  echo "FAIL: the reply does not mention Brasília" >&2
  exit 1
fi
echo "PASS: model loaded and answered in Portuguese (HOST run, not a device measurement)"
