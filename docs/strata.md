# Strata

Motor de inferência local em C++/Python, MIT, repo `Niko1221/Strata` (63k estrelas em 2026-12-14). Roda MoEs grandes em hardware de consumo mantendo parte do modelo na RAM/disco. Fontes sobre velocidade são blogs e notas de versão do próprio projeto; nada verificado de forma independente por nós ainda.

## Instalação (feita em 2026-12-14)

```powershell
gh release download --repo Niko1221/Strata -p install.ps1 -p install-manifest.txt   # ler antes de rodar
$env:STRATA_DATA_DIR='E:\llm\strata'
.\install.ps1
```

Resultado: Strata 0.2.31 (build 0.1.80) em `E:\llm\strata\terminal\current\bin\strata.cmd`, RTX 4060 reconhecida.

## Comandos úteis

- `strata launch --family qwen4-35b-a3b --model compact --data-dir E:\llm\strata\data --context 65536 --vision off --plan --yes --no-tui` — `--plan` só mostra o que faria.
- `strata scan <pasta>` — diz o que são os arquivos de modelo (não altera nada).
- `strata models explain <tamanho> --family <família>`.
- `strata launch --stop` — para o servidor.

## Quirks

- Famílias: `qwen, swift, coder, unsloth, gyro, nvfp4, qwen36, ornith, hy4-flash, inkling-2-mini, ling-3.2-air, qwen4-35b-a3b`. Sem `--family qwen4-35b-a3b`, um GGUF do Qwen4 é tratado como Qwen3.8.
- Qwen4 tem tamanhos próprios: Compact (27,2 GB), Balanced (36,8 GB), Ultra, UD-IQ3_XXS (32,4 GB com MTP), UD-IQ4_XS, UD-Q4_K_M/XL e outros.
- O motor do Qwen4 baixa à parte (0.1.79, 756 MB), em pasta de dados padrão, não em `--data-dir`.
- Porta padrão 8080; `strata connect` mostra como ligar Claude Code, Codex CLI, OpenCode.
- Anthropic API em `http://127.0.0.1:8080` (sem `/v1`), OpenAI API em `http://127.0.0.1:8080/v1`. Id do modelo: `qwen4-35b-a3b-compact`.
- Log do motor: `C:\Users\danie\AppData\Local\Strata\launch\compact-64k.engine.log`.
- O servidor caiu sozinho duas vezes quando iniciado fora de tarefa gerenciada (learning 11). Para encerrar de forma limpa: `strata launch --stop` ("Stopped compact-64k"); depois disso a porta 8080 fecha e a VRAM volta a ~0,5 GB.

## Como retomar

```powershell
E:\llm\strata\terminal\current\bin\strata.cmd launch --family qwen4-35b-a3b --model compact --data-dir E:\llm\strata\data --context 65536 --vision off --yes --no-tui
bash bench/taskkit/run_cc.sh qwen4 qwen4-35b-a3b-compact 8080
```

Modelo (27,2 GB) e motor já estão em disco; não precisa baixar de novo.
