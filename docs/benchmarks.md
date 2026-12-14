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

Tarefa difícil (taskkit de 4 módulos, 21 testes visíveis + 10 ocultos, via `claude -p` isolado com `ANTHROPIC_BASE_URL=http://127.0.0.1:8081`):

| Modelo | Visíveis | Ocultos | Tempo |
|---|---|---|---|
| Qwen3.6-35B-A3B MTP | 21/21 | 10/10 | 217 s |
| Gemma 4 26B-A4B | 21/21 | 10/10 | 775 s (decode ~27 tok/s com `--n-cpu-moe 26`; MTP só +6%) |
| gpt-oss-20b | 19/21 | 6/10 | falsamente declarou sucesso |

Mini PC (Ryzen 6800H, iGPU, Vulkan; detalhes em `danielminson/minipc-infra` docs/07): gpt-oss-20b 14,9 tok/s, Gemma 26B 10,7, Qwen3.6 Q3 12,4. Esta máquina é 3-6x mais rápida.

## 2026-12-14 — Qwen4-35B-A3B (em andamento)

- llama.cpp b12032 **não carrega** o Qwen4: `unknown pre-tokenizer type: 'qwen4'`. Precisa de build mais novo.
- Strata 0.2.31 (motor Qwen4 0.1.79, cuda13): pack **Compact** (27,2 GB) em download. Resultado de velocidade: pendente.
