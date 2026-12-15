#!/bin/bash
# Roda o Claude Code (claude -p) isolado contra um servidor local compatível com a API Anthropic
# e mede o taskkit.  uso: run_cc.sh <label> <model-name> [porta=8081]
# Saída em $OUT (padrão: $TEMP/taskkit-run): work-<label>/, result-<label>.json, elapsed-<label>.txt
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${OUT:-${TEMP:-/tmp}/taskkit-run}"
L=$1; MODEL=$2; PORT=${3:-8081}
rm -rf "$OUT/work-$L" "$OUT/cfg-$L"; mkdir -p "$OUT/cfg-$L"; cp -r "$HERE/template" "$OUT/work-$L"
cd "$OUT/work-$L"
export CLAUDE_CONFIG_DIR="$(cygpath -w "$OUT/cfg-$L" 2>/dev/null || echo "$OUT/cfg-$L")" \
  ANTHROPIC_BASE_URL=http://127.0.0.1:$PORT ANTHROPIC_AUTH_TOKEN=local ANTHROPIC_API_KEY= \
  ANTHROPIC_MODEL=$MODEL ANTHROPIC_SMALL_FAST_MODEL=$MODEL CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
START=$(date +%s)
timeout 1500 claude -p "Os testes deste projeto (taskkit) estão falhando em vários módulos. Leia o README.md, que é a especificação, e corrija o código-fonte para atender a ela, sem alterar os arquivos test_*.py. Rode 'uv run --with pytest pytest -q' até tudo passar. Ao final, liste em uma linha por módulo o que corrigiu." --allowedTools "Read,Edit,Write,Bash,Glob,Grep" --output-format json > "$OUT/result-$L.json" 2> "$OUT/stderr-$L.txt"
echo "exit=$? elapsed=$(( $(date +%s) - START ))s" > "$OUT/elapsed-$L.txt"
