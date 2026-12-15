#!/bin/bash
# Sobe um llama-server com o modelo, roda os prompts de bench/prompts.txt e
# salva as respostas em bench/results/<label>-<id>.md, imprimindo as velocidades.
# Uso: bench/quality.sh <label> <VAR=1 ou -> <args do llama-server...>
# PROMPTS=<arquivo> troca o conjunto de prompts (padrão: bench/prompts.txt).
# MAX_TOKENS=<n> limite de geração (padrão 1500; modelos que "pensam" podem precisar de mais).
# EXTRA='<json>' campos extras no request, ex.: '{"chat_template_kwargs":{"enable_thinking":false}}'
# Ex.: bench/quality.sh gptoss - -m C:/LLM/models/gpt-oss-20b-MXFP4.gguf
set -u
DIR=$(cd "$(dirname "$0")" && pwd)
LLAMA_DIR=${LLAMA_DIR:-/c/LLM/llama.cpp}
OUT=${OUT:-$DIR/results}
PORT=${PORT:-8090}
label=$1; envs=$2; shift 2; [ "$envs" = "-" ] && envs=""
mkdir -p "$OUT"
env $envs "$LLAMA_DIR/llama-server.exe" --port "$PORT" -ngl 99 --flash-attn on -c 8192 --no-webui "$@" > "$OUT/$label.log" 2>&1 &
pid=$!
until curl -sf "localhost:$PORT/health" >/dev/null; do
  kill -0 $pid 2>/dev/null || { echo "$label: servidor caiu"; tail -3 "$OUT/$label.log"; exit 1; }
  sleep 2
done
while IFS='|' read -r id p; do
  # -a: escapa acentos como \uXXXX (o jq do Windows quebra UTF-8 sem isso)
  # "\n" literal no arquivo de prompts vira quebra de linha de verdade
  nl='\n'; p="${p//"$nl"/$'\n'}"
  body=$(jq -an --arg p "$p" --argjson mt "${MAX_TOKENS:-1500}" --argjson x "${EXTRA:-{\}}" \
    '{messages:[{role:"user",content:$p}],max_tokens:$mt,temperature:0.3} + $x')
  r=$(curl -s "localhost:$PORT/v1/chat/completions" -H 'Content-Type: application/json' -d "$body")
  echo "$r" | jq -r '.choices[0].message.content' > "$OUT/$label-$id.md"
  echo "$r" | jq -r --arg l "$label/$id" '"\($l): prefill \(.timings.prompt_per_second|floor) t/s | gen \(.timings.predicted_n) tok @ \(.timings.predicted_per_second*10|floor/10) t/s"'
done < "${PROMPTS:-$DIR/prompts.txt}"
# no Git Bash, "kill" não encerra o .exe nativo: usar o PID do Windows
taskkill //F //T //PID "$(cat /proc/$pid/winpid)" >/dev/null 2>&1 || kill $pid
wait $pid 2>/dev/null || true
