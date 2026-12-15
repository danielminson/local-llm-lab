# Benchmarks

Hardware: RTX 4060 8 GB, 32 GB RAM, E: SSD. Execuções únicas por modelo: a variância não foi medida.

## 2026-11-01 — llama.cpp b12032 (CUDA 12.4)

Técnica: MoE com experts na RAM (`-ngl 99 --n-cpu-moe N`), `-ub 2048`, `-fa on`, `--jinja`.

**Vencedor para código multi-arquivo: Qwen3.6-35B-A3B MTP** (`unsloth/Qwen3.6-35B-A3B-MTP-GGUF`, UD-Q4_K_M):

```
--n-cpu-moe 38 -ub 2048 -c 131072 -ctk q8_0 -ctv q8_0 --parallel 1
--spec-type draft-mtp --spec-draft-n-max 3 --spec-draft-p-min 0.8
```

Resultado: ~41-44 tok/s de decodificação, ~700-850 tok/s de prefill, 128k de contexto cabe.

Tarefa difícil (taskkit de 4 módulos, reconstruído em `bench/taskkit/`, 21 testes visíveis + 10 ocultos, via `claude -p` isolado com `ANTHROPIC_BASE_URL=http://127.0.0.1:8081`):

| Modelo | Visíveis | Ocultos | Tempo |
|---|---|---|---|
| Qwen3.6-35B-A3B MTP | 21/21 | 10/10 | 217 s |
| Gemma 4 26B-A4B | 21/21 | 10/10 | 775 s (decode ~27 tok/s com `--n-cpu-moe 26`; MTP só +6%) |
| gpt-oss-20b | 19/21 | 6/10 | falsamente declarou sucesso |
| Qwen4-35B-A3B Compact (Strata, 2026-12-15) | 21/21 | 10/10 | 656 s |

Mini PC (Ryzen 6800H, iGPU, Vulkan; detalhes em `danielminson/minipc-infra` docs/07): gpt-oss-20b 14,9 tok/s, Gemma 26B 10,7, Qwen3.6 Q3 12,4. Esta máquina é 3-6x mais rápida.

## 2026-12-14 — Qwen4-35B-A3B Compact no Strata

Strata 0.2.31 (motor Qwen4 0.1.79, cuda13), pack **Compact** (27,2 GB), contexto 64k, visão off, MTP sidecar ligado, `--tune skip`. Duas requisições curtas (prompt ~43 tokens), uma execução cada:

| Requisição | Prefill | Decode | Observação |
|---|---|---|---|
| 1 (cache frio) | 3,2 tok/s | 6,3 tok/s | 400 tokens, drafts aceitos 14/23 |
| 2 (cache quente) | 14,0 tok/s | **15,1 tok/s** | 600 tokens, drafts aceitos 0/11 |

- Taxa de acerto do cache de experts: ~71-73%.
- Comparação: o Qwen3.6-35B-A3B MTP no llama.cpp faz ~41-44 tok/s de decode nesta máquina, ou seja, o Qwen4 Compact no Strata ficou ~3x mais lento.
- **Prompt longo (29.132 tokens, uma execução, cache vazio):** prefill **258 tok/s** (112,9 s para ler o prompt), decode 16,7 tok/s, drafts aceitos 6/15. O Qwen3.6 MTP no llama.cpp faz ~700-850 tok/s de prefill, ou seja, ~3x mais rápido. Um prompt do Claude Code (17-22k tokens) leva ~70-85 s só para a primeira leitura com o Compact.
- **Tarefa taskkit (via `claude -p`, `bench/taskkit/run_cc.sh`):** **21/21 visíveis e 10/10 ocultos**, testes não alterados, 16 turnos, **656 s** (Qwen3.6 MTP: 217 s; Gemma 4: 775 s). Mesma nota que o Qwen3.6, em 3x mais tempo. Uma execução.
- **Não medido:** Strata com `--tune thorough`, reaproveitamento de prefixo entre requisições. Os dois primeiros prompts tinham ~43 tokens, então o prefill da tabela acima não é representativo; vale o do prompt longo.
- O llama.cpp b12032 não carrega o Qwen4 (`unknown pre-tokenizer type: 'qwen4'`).
