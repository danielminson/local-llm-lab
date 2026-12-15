# local-llm-lab

Experimentos com LLMs locais nesta máquina (RTX 4060 8 GB, 32 GB RAM, Windows) e o que aprendemos com eles.

Objetivo final: achar o melhor modelo + motor para rodar como executor local do [omnimind](../enchanted/omnimind).

## Índice

- [docs/benchmarks.md](docs/benchmarks.md) — resultados medidos, um bloco por data
- [docs/learnings.md](docs/learnings.md) — aprendizados e armadilhas
- [docs/strata.md](docs/strata.md) — o motor Strata: instalação, flags, quirks
- [docs/minipc-ryzen6800h-vulkan.md](docs/minipc-ryzen6800h-vulkan.md) — mini PC (Ryzen 6800H, iGPU Vulkan): benchmarks e otimização, histórico
- [docs/voz-e-embeddings.md](docs/voz-e-embeddings.md) — TTS e embeddings testados no mini PC
- [docs/qwen36-qualidade-em-codigo-real.md](docs/qwen36-qualidade-em-codigo-real.md) — Qwen3.6 em 14 entregas de código reais
- [bench/taskkit/](bench/taskkit/) — tarefa de código multi-módulo (template, testes ocultos, referência, `run_cc.sh`)
- [bench/](bench/) — scripts e resultados (`speed.sh`, `quality.sh`, `embed_test.py`); [configs/](configs/) — llama-swap e TTS
- [docs/experiments.md](docs/experiments.md) — log de experimentos (o que foi tentado, resultado, próximo passo)

## Onde ficam os arquivos grandes (fora do repo)

| O quê | Caminho |
|---|---|
| llama.cpp CUDA (b12032) | `E:\llm\bin\llama-cuda\` |
| Modelos GGUF | `E:\llm\models\` |
| Strata (terminal) | `E:\llm\strata\terminal\current\bin\strata.cmd` |
| Dados do Strata (packs) | `E:\llm\strata\data\` |

## Regra do repo

Todo número tem data, modelo, quantização, flags e motor. Sem isso, não entra em `benchmarks.md`.
