#!/bin/bash
# Mede velocidade bruta (llama-bench) de um GGUF com e sem cada variável do backend Vulkan.
# Uso: bench/speed.sh <modelo.gguf> [VAR1 VAR2 ...]
# Ex.: bench/speed.sh C:/LLM/models/gpt-oss-20b-MXFP4.gguf GGML_VK_FORCE_MMVQ
set -u
LLAMA_DIR=${LLAMA_DIR:-/c/LLM/llama.cpp}
model=$1; shift
"$LLAMA_DIR/llama-cli.exe" --list-devices 2>&1 | grep -E "^\s+\w+[0-9]:"
for e in NONE "$@"; do
  r=$(env "$e=1" "$LLAMA_DIR/llama-bench.exe" -m "$model" -ngl 99 -fa 1 -p 512 -n 128 -r 2 2>&1 \
      | grep -E "\| +(pp|tg)" | awk -F'|' '{printf "%s=%s ", $(NF-2), $(NF-1)}')
  echo "$e: ${r:-falhou}"
done
