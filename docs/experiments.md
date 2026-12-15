# Log de experimentos

| Data | Experimento | Resultado | Próximo passo |
|---|---|---|---|
| 2026-11-01 | Qwen3.6 MTP vs Gemma 4 vs gpt-oss no llama.cpp | Qwen3.6 MTP vence; ver benchmarks.md | plugar no omnimind como executor local |
| 2026-12-14 | Qwen4-35B-A3B UD-IQ2_XS (24,5 GB) no llama.cpp b12032 | falha: pre-tokenizer `qwen4` desconhecido | baixar llama.cpp mais novo e retestar |
| 2026-12-14 | Qwen4-35B-A3B Compact no Strata | decode 15-17 tok/s, prefill 258 tok/s em 29k tokens (Qwen3.6 MTP: 41-44 e 700-850) | rodar `--tune thorough`, testar qualidade em código |
| 2026-12-15 | taskkit (4 módulos) com Qwen4 Compact no Strata | 21/21 + 10/10 em 656 s (Qwen3.6 MTP: 217 s) | decidir: Qwen4 é só mais lento sem ganho de nota; testar `--tune thorough` ou llama.cpp novo |
