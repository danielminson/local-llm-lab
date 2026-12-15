# 07 — Otimização de LLM local: runners, modelos e flags

> [!WARNING]
> **Removido em 12/dez/2026:** o mini PC não serve mais LLM local (decisão registrada no repo privado de infra do mini PC). Este documento fica como histórico.

> Continuação de um doc anterior sobre Ollama (não migrado, obsoleto). Aqui está o porquê de trocar de runner/modelo, o que foi medido e como reproduzir.
> **Status (14/out/2026):** em produção: llama-swap na porta 11434 com gpt-oss-20b (`gpt-oss-20b`, variantes `:low`/`:high` de raciocínio) e Gemma 4 26B (`gemma-4-26b`), ver seção 8. Scripts de benchmark em [`bench/`](../bench/).

---

## 0. Linha de raciocínio (como chegamos às decisões)

Leia esta seção primeiro. As outras trazem os detalhes e os números de cada passo.

1. **A pergunta inicial:** "os modelos e o runner que estavam rodando (Ollama 0.20 + gpt-oss, qwen2.5-coder, llama3.2) são os melhores para esse hardware?"
2. **A restrição física (seção 1):** numa iGPU, a velocidade de geração depende da banda de memória (≈ 50 GB/s), não do poder de cálculo. Daí a hipótese: **modelos MoE** (muitos parâmetros no total, poucos ativos por token) dão a melhor qualidade por t/s. Modelos densos grandes (27B+) ficam abaixo de 3 t/s e foram descartados sem testar.
3. **A pesquisa (seções 2 e 3):** a comunidade (issues e discussões do llama.cpp e do Ollama) mostrava o Ollama atrás do llama.cpp em Vulkan/AMD, e um relato na 780M com o Gemma 26B a 25 t/s. Hipótese: trocar de runner e de modelo daria um salto grande.
4. **Testar o runner isolado (seção 5):** o mesmo arquivo de modelo no Ollama e no llama.cpp. Resultado: **+33 a +48%** no llama.cpp. Atualizar o Ollama para a 0.40 deu só +3%. Hipótese confirmada.
5. **Testar os modelos (seção 5):** o Gemma 26B ficou em 10.7 t/s, longe dos 25 t/s do relato (lá era Linux + RDNA3; aqui é Windows + RDNA2). Sondamos as causas uma a uma: variáveis do Vulkan, CPU contra GPU, divisão de experts, memória dedicada da BIOS. Nenhuma mudou o quadro: é o limite desta combinação de GPU e driver.
6. **Velocidade não é qualidade:** a comparação passou a usar prompts fixos (PT-BR, código, lógica, bugfix, SQL) e a medir o **tempo até a resposta**, porque os modelos que "pensam" gastam centenas de tokens invisíveis.
7. **Conclusão até aqui:**
   - O **gpt-oss-20b no llama.cpp** é o melhor equilíbrio: o mais rápido, acerta tudo e usa menos RAM.
   - O **Gemma 26B** escreve melhor em PT-BR e lê imagens, mas demora ~2 min por resposta com o thinking ligado.
   - O **Qwen3.6-35B-A3B** só cabe em Q3, e nessa quantização não superou o gpt-oss em código.

Princípios que guiaram tudo: **medir antes de decidir**, **comparar uma variável por vez** (mesmo arquivo de modelo, mesmo prompt, mesma seed) e **registrar também o que deu errado**.

---

## 1. A ideia central: na iGPU, quem manda é a banda de memória

Para gerar cada token, o runner lê **todos os pesos ativos** do modelo na memória. A Radeon 680M não tem VRAM própria: usa a LPDDR5-6000 do sistema, com cerca de **50 GB/s** teóricos. A conta aproximada é:

```
t/s máximo ≈ banda de memória / bytes lidos por token
```

| Tipo de modelo | Exemplo | Lido por token (Q4) | Teto teórico |
|---|---|---|---|
| Denso 27B | Qwen3.6 27B | ~17 GB | ~3 t/s ❌ |
| Denso 7B | qwen2.5-coder:7b | ~4.5 GB | ~11 t/s |
| **MoE ~4B ativos** | gemma-4-26B-A4B | ~2.5 GB | **~20 t/s** ✅ |

**Conclusão:** modelos **MoE (Mixture of Experts)** com poucos parâmetros ativos são o ponto ideal dessa máquina. Com eles a qualidade fica na faixa de um modelo de 20–35B e a velocidade, na de um 4B. Modelos densos grandes não compensam.

O segundo limite são os **24 GB de RAM**, divididos entre Windows, a VM (4–8 GB) e o modelo. O Vulkan enxerga um pool de ~19.9 GiB para a GPU.

---

## 2. Runners: por que sair do Ollama 0.20

| Runner | Situação na 680M (Windows) |
|---|---|
| **Ollama 0.20.4** (o que estava instalado) | Embute um llama.cpp de dez/2025, sem duas otimizações de Vulkan para AMD. Num relato com outra iGPU AMD rendeu ~34 t/s contra ~52–56 t/s de um llama.cpp atual ([ollama#15601](https://github.com/ollama/ollama/issues/15601)) |
| **llama.cpp oficial (build Vulkan)** | Sempre atualizado (há builds diárias), controle total das flags e suporte a MTP. É o candidato principal |
| **LM Studio** | Usa o llama.cpp por baixo e tem desempenho próximo; tem interface gráfica, mas é menos automatizável |
| ollama-for-amd / Lemonade (ROCm) | O ROCm no gfx1035 (a 680M) é instável ("kernel image is invalid", [lemonade#92](https://github.com/lemonade-sdk/llamacpp-rocm/issues/92)). Descartado |
| ik_llama.cpp | Só tem CPU e CUDA, sem Vulkan. Descartado |

Referência mais próxima de hardware: a Radeon 780M (12 CUs, DDR5) rodou o **Gemma 4 26B Q4_K_M a ~25 t/s no llama.cpp Vulkan**, contra **~4.5 t/s num Ollama antigo** na mesma máquina ([llama.cpp#24222](https://github.com/ggml-org/llama.cpp/discussions/24222)).

---

## 3. Flags de otimização que valem para a 680M

| Flag | Efeito |
|---|---|
| `-ngl 99` | Coloca todas as camadas na GPU |
| `--flash-attn on` | Na Ryzen 6000 deu ~+15% no prefill ([llama.cpp#10879](https://github.com/ggml-org/llama.cpp/discussions/10879)) |
| `-b 4096 -ub 2048` | Lotes maiores aceleram o processamento do prompt |
| `-md mtp-...gguf --draft-max 1` | **MTP** (multi-token prediction): um modelo de rascunho prevê o próximo token e o principal só confirma. Maior ganho de geração depois da troca de runner |
| `--cache-type-k/v q8_0` | Só se faltar RAM. Economiza memória, mas **não acelera** |
| ~~`--n-cpu-moe`~~ | **Não usar.** Só ajuda quando o modelo não cabe na GPU; na iGPU a memória é a mesma e só piora |

Outros pontos:
- Usar GGUF do Hugging Face (`ggml-org` ou Unsloth). Os blobs do Ollama podem não carregar no llama.cpp oficial.
- As quantizações **Unsloth Dynamic 2.0** (`UD-Q4_K_XL`) têm um pouco mais de qualidade que a Q4_K_M no mesmo tamanho.
- Plano de energia do Windows em "Melhor desempenho". Na 780M, mais potência levou de 22 para ~30 t/s.

---

## 4. Instalação feita

```
C:\LLM\
├── llama.cpp\   # build oficial b11617, win-vulkan-x64
├── models\      # GGUFs baixados do Hugging Face
└── dl\          # instaladores (OllamaSetup.exe etc.)
```

```powershell
# conferir se a GPU é detectada
C:\LLM\llama.cpp\llama-cli.exe --list-devices
# Vulkan0: AMD Radeon(TM) Graphics (20369 MiB, 19351 MiB free)
```

Modelos baixados em `C:\LLM\models`:

| Arquivo | Tamanho | Origem |
|---|---|---|
| `gpt-oss-20b-MXFP4.gguf` | 12.1 GB | [ggml-org/gpt-oss-20b-GGUF](https://huggingface.co/ggml-org/gpt-oss-20b-GGUF) |
| `gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf` | 17.0 GB | [unsloth/gemma-4-26B-A4B-it-GGUF](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF) |
| `gemma-4-26B-A4B-it-UD-IQ4_XS.gguf` | 13.6 GB | mesmo repo; **em uso desde 15/out** (a Q4_K_XL não cabe mais junto com a VM; ver seção 8) |
| `mtp-gemma-4-26B-A4B-it.gguf` | 0.46 GB | mesmo repo (rascunho para MTP, não coube) |
| ~~`Qwen3.6-35B-A3B-UD-Q3_K_S.gguf`~~ | 15.4 GB | removido em 14/out (perdeu nos testes) |

**Como escolher a quantização:** o arquivo precisa caber no "MiB free" do `--list-devices` com ~2 GB de folga para o contexto. Nesta máquina, isso significa até ~17 GB.

---

## 5. Resultados

Prompt fixo em português (explicação de TCP), 256 tokens gerados, seed 1.

### Baseline: Ollama 0.20.4 (Vulkan)

| Modelo | Prefill | Geração |
|---|---|---|
| `gpt-oss:20b` | 71 t/s | **10.1 t/s** |
| `llama3.2:3b` | 192 t/s | **15.7 t/s** |

### llama.cpp b11617 (Vulkan)

`llama-bench -ngl 99 -fa 1 -p 512 -n 128`, usando **o mesmo arquivo** do `llama3.2:3b` do Ollama:

| Modelo | Prefill (pp512) | Geração (tg128) | vs Ollama 0.20 |
|---|---|---|---|
| `llama3.2:3b` Q4_K_M | 344 t/s | **20.9 t/s** | **+33%** na geração |

- Com o Flash Attention ligado a geração quase não mudou (20.4 → 20.9 t/s): num modelo pequeno, o gargalo é a banda.
- 1.87 GiB × 20.9 t/s ≈ **42 GB/s efetivos**, perto do teto da LPDDR5-6000. É o máximo que esta iGPU entrega.
- O blob do `gpt-oss:20b` do Ollama **não carrega** no llama.cpp oficial (`unknown model architecture: 'gptoss'`, formato próprio do Ollama). Para testar, é preciso baixar o GGUF do `ggml-org`.

#### `gemma-4-26B-A4B` UD-Q4_K_XL (15.8 GiB) — abaixo do esperado

| Configuração | Prefill | Geração |
|---|---|---|
| GPU, `-ngl 99 -fa 1` | 135 t/s | 9.7 t/s |
| GPU + `GGML_VK_FORCE_MMVQ=1` | 121 t/s | **10.7 t/s** (melhor) |
| Só CPU (`-dev none`, 8 threads) | 24 t/s | 8.3 t/s |
| GPU + `--n-cpu-moe 10/15/20` | ~120 t/s | ~7 t/s (pior, como previsto) |
| GPU + MTP (`--spec-type draft-mtp`) | — | **falhou**: sem memória Vulkan para o rascunho (+0.45 GB) |

Outras variáveis testadas, sem ganho: `GGML_VK_ALLOW_GRAPHICS_QUEUE`, `DISABLE_HOST_VISIBLE_VIDMEM`, `ENABLE_MEMORY_PRIORITY`. `PREFER_HOST_MEMORY` derrubou o processo.

**Leitura dos números:** o ~25 t/s da 780M foi medido em Linux (driver RADV) com RDNA3. Aqui (RDNA2 + driver AMD do Windows), MoE rende ~22 GB/s efetivos, contra ~42 GB/s num modelo denso pequeno. A GPU quase empata com a CPU na geração. O ganho dela fica no prefill (5×).

#### `gpt-oss-20b` MXFP4 (11.3 GiB, GGUF do `ggml-org`)

| Configuração | Prefill | Geração | vs Ollama 0.20 |
|---|---|---|---|
| GPU, `-ngl 99 -fa 1` | 210 t/s | 14.5 t/s | |
| GPU + `GGML_VK_FORCE_MMVQ=1` | 215 t/s | **14.9 t/s** | **+48%** (era 10.1) |

#### Qualidade: Gemma 26B vs gpt-oss-20b

Velocidade não é qualidade. Os dois rodaram os mesmos 3 prompts de [`bench/prompts.txt`](../bench/prompts.txt), e as respostas completas estão em [`bench/results/2026-10-14-ryzen6800h/`](../bench/results/2026-10-14-ryzen6800h/).

| Prompt | Gemma 4 26B-A4B | gpt-oss-20b |
|---|---|---|
| Explicação em PT-BR (processo vs thread) | ✅ Português impecável, analogia bem amarrada | ✅ Boa, com um erro de concordância ("Se uma cozinha queime") |
| Código (mesclar intervalos + 3 asserts) | ✅ Correto, mas altera a lista de entrada | ✅ Correto; os testes cobrem casos de borda (intervalos encostados, fora de ordem) |
| Lógica (3x + 7y = 50) | ✅ (12,2) e (5,5), explicação direta | ✅ (12,2) e (5,5), dedução formal por módulo |
| **Tokens gerados por resposta** | ~1100 (≈ 900 de "pensamento" oculto) | 300–970 |
| **Tempo até a resposta** | **~115 s** | **22–70 s** |

**Leitura:** em qualidade houve empate nesses 3 testes; o Gemma escreve PT-BR melhor e o gpt-oss é mais rigoroso em código e lógica. Em agregadores públicos o Gemma 4 26B pontua acima (45.6 contra 33.1, [benchlm](https://benchlm.ai/compare/gemma-4-26b-a4b-vs-gpt-oss-20b)). Na prática, nesta máquina, o gpt-oss responde **2 a 5× mais rápido**: gera mais rápido, "pensa" menos e ocupa 4.5 GB a menos de RAM. Três prompts são uma amostra pequena; vale repetir com tarefas reais.

#### `Qwen3.6-35B-A3B` UD-Q3_K_S (14.3 GiB) — candidato a modelo de código

A Q4 tem 21 GB e não cabe, por isso foi usada a Q3. Velocidade: **12.4 t/s** de geração e 151 t/s de prefill (com `FORCE_MMVQ`).

Ganhou 2 prompts extras de código ([`bench/prompts-code.txt`](../bench/prompts-code.txt)): `bugfix` (achar bugs) e `sql` (top cliente por cidade com empates).

| Prompt | gpt-oss-20b | Qwen3.6 sem thinking | Qwen3.6 com thinking |
|---|---|---|---|
| `code` (intervalos) | ✅ | ✅ | ✗ cortado: 1500 tokens só pensando |
| `bugfix` | ✅ Achou o bug principal (ordenação crescente), mas **respondeu em inglês** | ⚠️ Corrigiu no código sem listar o bug da ordenação; respondeu em PT | ✗ cortado |
| `sql` | ✅ `RANK()` correto, ~40 s | ❌ Usou `QUALIFY` (não existe no Postgres) e `ROW_NUMBER` (não trata empate) | ✅ Correto, mas **2377 tokens ≈ 200 s** |

**Leitura:** nesta máquina o Qwen3.6 em Q3 **não superou o gpt-oss em código**. Sem thinking ele erra; com thinking acerta, mas leva ~5× mais tempo. A força dele (SWE-bench, agentes que mexem em vários arquivos) não aparece em prompts isolados, e a quantização Q3 deve custar qualidade.

#### Memória dedicada (BIOS) vs compartilhada

O PC tem **32 GB físicos**, e a BIOS reserva **8 GB** como memória dedicada da iGPU; o Windows vê 24 GB. O Vulkan enxerga ~20 GB (8 dedicados + ~12 compartilhados).

| `llama3.2:3b` | Geração |
|---|---|
| Memória dedicada (padrão) | 21.3 t/s |
| Forçando memória compartilhada (`GGML_VK_PREFER_HOST_MEMORY=1`) | 18.3 t/s (−14%) |

A memória dedicada ajuda pouco, então aumentar a reserva na BIOS não resolve o MoE lento.

### Resumo

| Modelo / runner | Geração | Tempo típico de resposta |
|---|---|---|
| gpt-oss-20b, Ollama 0.20.4 | 10.1 t/s | — |
| gpt-oss-20b, Ollama 0.40.4 (iGPU ligada) | 10.4 t/s | — |
| **gpt-oss-20b, llama.cpp b11617** | **14.9 t/s** | 22–70 s |
| Gemma 4 26B-A4B, llama.cpp b11617 | 10.7 t/s | ~115 s (thinking ligado) |
| Qwen3.6-35B-A3B Q3, llama.cpp b11617 | 12.4 t/s | 25–200 s (sem/com thinking) |
| llama3.2:3b, llama.cpp b11617 | 20.9 t/s | — |

O **Ollama 0.40.4** quase não mudou nada (gpt-oss 10.1 → 10.4 t/s; llama3.2 15.7 → 17.1 t/s). Pegadinhas da versão nova:
- Ela **descarta iGPUs por padrão** e roda só na CPU (`vram=0GB`) até receber `OLLAMA_IGPU_ENABLE=1`, já adicionado ao `ollama-serve.ps1`. `OLLAMA_VULKAN` agora vem ligado por padrão.
- O instalador cria `Startup\Ollama.lnk` (app da bandeja), que sobe um servidor **sem** as variáveis (127.0.0.1, sem iGPU) e disputa a porta 11434 com a tarefa `OllamaServe`.
- O log avisa "AMD driver is too old" (driver 32.0.21045.5002).

---

## 6. Como repetir em outro PC

Pré-requisitos: Git Bash, `jq` e `curl`, e o llama.cpp extraído em `C:\LLM\llama.cpp` (ou defina `LLAMA_DIR`).

1. Baixar a build do llama.cpp para a GPU da máquina (`win-vulkan-x64` para AMD/Intel) em [releases](https://github.com/ggml-org/llama.cpp/releases).
2. Conferir se a GPU aparece:
   ```bash
   /c/LLM/llama.cpp/llama-cli.exe --list-devices
   ```
3. Baixar os GGUFs do Hugging Face (não usar os blobs do Ollama):
   ```bash
   curl -L -C - -o /c/LLM/models/gpt-oss-20b-MXFP4.gguf https://huggingface.co/ggml-org/gpt-oss-20b-GGUF/resolve/main/gpt-oss-20b-MXFP4.gguf
   ```
4. Medir a velocidade bruta, com e sem cada variável do Vulkan:
   ```bash
   bench/speed.sh C:/LLM/models/gpt-oss-20b-MXFP4.gguf GGML_VK_FORCE_MMVQ GGML_VK_ALLOW_GRAPHICS_QUEUE
   ```
5. Medir a qualidade e o tempo de resposta com os prompts fixos (gerais e de código):
   ```bash
   OUT=bench/results/$(date +%F)-<pc> bench/quality.sh gptoss GGML_VK_FORCE_MMVQ=1 -m C:/LLM/models/gpt-oss-20b-MXFP4.gguf
   OUT=bench/results/$(date +%F)-<pc> PROMPTS=bench/prompts-code.txt bench/quality.sh gptoss GGML_VK_FORCE_MMVQ=1 -m C:/LLM/models/gpt-oss-20b-MXFP4.gguf
   ```
   - Modelo que "pensa" e devolve resposta vazia: aumente `MAX_TOKENS=6000`.
   - Para testar sem o thinking: `EXTRA='{"chat_template_kwargs":{"enable_thinking":false}}'`.
6. Comparar os `.md` gerados, olhando acerto, idioma e tempo, e anotar os números aqui.

Ordem recomendada num PC novo:
1. Rodar `speed.sh` num modelo pequeno (ex.: llama3.2 3B). Calcule `tamanho × t/s` para ter a banda efetiva da máquina; isso diz o teto de qualquer modelo.
2. Com essa banda, estimar o t/s de cada candidato (`banda / GB ativos por token`) e descartar o que ficar abaixo de ~8 t/s.
3. Rodar `speed.sh` e `quality.sh` só nos que sobraram.

Armadilhas encontradas:
- O `jq` do Windows corrompe acentos ao montar JSON. O script usa `jq -a`, que escapa tudo como `\uXXXX`.
- O Git Bash converte `\\n` dentro de argumentos para executáveis nativos. Por isso a quebra de linha dos prompts é feita no bash, não no jq.
- Se o modelo não cabe na memória Vulkan, o `llama-server` pode ficar ~20 min tentando antes de falhar. Confira o tamanho do modelo contra o "MiB free" do `--list-devices`.
- No Git Bash, `kill` não encerra o `llama-server.exe` e sobram processos ocupando memória. O script usa `taskkill //T` no PID do Windows; confira com `tasklist | grep llama-server`.
- Não edite o `quality.sh` enquanto ele roda: o bash lê o script aos poucos e quebra no meio.

---

## 7. Terceiro modelo: o que faria sentido

Pelo raciocínio da seção 1, **nenhum modelo de chat cabe aqui e é melhor que o gpt-oss**:
- Densos pequenos (Qwen3.5 9B, Gemma 4 E4B, ~5–6 GB) teriam ~7–9 t/s: mais lentos que o gpt-oss MoE e mais fracos.
- MoE maiores (Qwen3.6 35B) só cabem em Q3 e perderam no teste.

Um terceiro só compensa com **outra função**, e precisa ser pequeno o bastante para ficar carregado **junto** com o principal:

| Função | Candidato | Tamanho | Para quê |
|---|---|---|---|
| **Embeddings** | Qwen3-Embedding-0.6B | ~0.6 GB | Busca semântica e RAG (ex.: Postgres + pgvector na VM) |
| Autocomplete no editor (FIM) | um coder de 1.5–3B com suporte a FIM | 1–2 GB | Completar código em tempo real no VS Code (Continue) |

Pesquisa completa de embeddings, voz e modelos exóticos (Bonsai, Edge0): [08 — Voz e embeddings](voz-e-embeddings.md).

## 8. Servidor permanente: llama-swap na porta 11434

Desde 14/out/2026 o Ollama está **desativado** e no lugar dele roda o [llama-swap](https://github.com/mostlygeek/llama-swap) v265. O llama-swap fica na frente do `llama-server` e carrega o modelo pedido em cada requisição.

| `model` | Aliases | Arquivo | Contexto |
|---|---|---|---|
| `gpt-oss-20b` (+ `gpt-oss-20b:low`, `gpt-oss-20b:high`) | — | gpt-oss-20b MXFP4 | 32k |
| `gemma-4-26b` | — | Gemma 4 26B-A4B **UD-IQ4_XS** (13.6 GB) | 16k |
| `tts-rapido` | `supertonic` | Supertonic 3, voz M1 (`POST /v1/audio/speech`) | — |
| `tts-grave` | `omnivoice` | OmniVoice, voz grave por descrição (`POST /v1/audio/speech`) | — |
| `embed` | `qwen3-embedding`, `text-embedding-3-small` | Qwen3-Embedding-0.6B Q8_0 (`POST /v1/embeddings`, 1024 dimensões) | 8k |

Grupos (`routing` no config):
- **`chat`** (`gpt-oss-20b`, `gemma-4-26b`): um modelo por vez.

**Orçamento de RAM (15/out/2026).** A iGPU usa a RAM do Windows (23.8 GB visíveis), dividida entre Windows, VM, modelo de chat, `embed` e vozes. Com a VM crescendo até 4.4 GB (Open WebUI) e o `embed` carregado, sobravam 9.8 GB e o **Gemma Q4_K_XL (17 GB) não carregava**: o `llama-server` morria com `ErrorOutOfDeviceMemory` no KV cache, e o llama-swap só mostrava `upstream command exited prematurely`. Correções:
1. Gemma trocado pela **UD-IQ4_XS (13.6 GB)**: 9.8 t/s, praticamente igual aos 10.7 da Q4_K_XL.
2. **Teto de 4 GB na memória da VM** (doc 02).

Resultado: Gemma + `embed` + VM rodando juntos, com 2.5 GB livres no host. O `gpt-oss-20b` (12 GB) tem mais folga. Evite deixar o `tts-grave` (~3 GB na CPU) carregado junto com o Gemma.

**Níveis de raciocínio do gpt-oss (15/out/2026).** O filtro `setParamsByID` do llama-swap cria `gpt-oss-20b:low` e `gpt-oss-20b:high` como **variantes do mesmo processo**: só injeta `chat_template_kwargs.reasoning_effort` no request, sem recarregar o modelo. `includeAliasesInList: true` faz as variantes aparecerem no `/v1/models` (e no Open WebUI). Os IDs antigos `geral`/`pt` e os apelidos no estilo Ollama (`gpt-oss:20b`, `gemma4:26b`) foram removidos para a lista ficar limpa.

| Variante | Raciocínio na pergunta "quantos primos entre 1 e 60?" | Tempo |
|---|---|---|
| `gpt-oss-20b:low` | 77 caracteres | 3 s |
| `gpt-oss-20b` (medium, padrão do modelo) | 258 caracteres | 7 s |
| `gpt-oss-20b:high` | 658 caracteres | 17 s |

As três responderam certo (17). Use `:low` para conversa rápida e `:high` para lógica e código difíceis. O Gemma não tem esse controle: só "pensar ligado/desligado".
- **`voz`** (`tts-*`): as vozes podem ficar carregadas juntas e ao lado do modelo de chat.
- **`embed`**: o modelo de embeddings (~0.7 GB) fica carregado ao lado de chat e voz.

Nenhum grupo derruba o outro. Detalhes das vozes no [doc 08](voz-e-embeddings.md#voz-em-produção).

- **Config:** `C:\LLM\llama-swap\config.yaml`, com cópia versionada em [`configs/llama-swap.yaml`](../configs/llama-swap.yaml).
- **Só um modelo por vez.** Pedir o outro descarrega o atual, e a troca leva ~10–20 s. Depois de 15 min sem uso (`ttl: 900`) o modelo sai da memória e libera ~12–16 GB para a VM e o Windows.
- **Tarefa agendada:** `LlamaSwap` (no logon, usuário comum). A `OllamaServe` foi **removida** em 15/out/2026 (antes só desativada), e o atalho `Ollama.lnk` foi movido para `C:\LLM\dl\Ollama.lnk.disabled`. O Ollama continua instalado, com os modelos em `~\.ollama`.
- **Firewall:** porta 11434 liberada **só para 100.64.0.0/10** (a faixa da tailnet). O Ollama aceitava conexões de qualquer origem.
- **Script para recriar:** [`configs/register-llama-swap.ps1`](../configs/register-llama-swap.ps1).

Uso (de qualquer máquina da tailnet):
```bash
curl http://<tailnet-ip>:11434/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"gpt-oss-20b","messages":[{"role":"user","content":"Olá!"}]}'
```
Clientes que falavam com a API própria do Ollama (`/api/generate`, `/api/chat`) precisam mudar para `/v1/chat/completions`. Interface web e logs: `http://<tailnet-ip>:11434/` e `/logs`.


## 9. Pendências
- ~~Servir o Qwen3-Embedding no llama-swap junto com o modelo de chat~~ feito em 15/out/2026 (`model: "embed"`, seção 8).
- Testar o Gemma com o thinking desligado (`--reasoning off`) para ver o tempo de resposta.
- MTP no Gemma só cabe com uma quantização menor (ex.: `UD-IQ4_XS`, 13.6 GB).
- Ideia para depois: LiteLLM como gateway no `vps-infra`, com chaves por pessoa e fallback para APIs de nuvem. Sem necessidade agora.

## 10. Fontes

- [llama.cpp#24222](https://github.com/ggml-org/llama.cpp/discussions/24222): Gemma 4 26B na 780M, flags e MTP
- [llama.cpp#10879](https://github.com/ggml-org/llama.cpp/discussions/10879): placar do Vulkan
- [ollama#15601](https://github.com/ollama/ollama/issues/15601): diferença de desempenho do Ollama no Vulkan/AMD
- [mostlygeek/llama-swap](https://github.com/mostlygeek/llama-swap): troca de modelos com API compatível com OpenAI
- [Unsloth Dynamic 2.0](https://unsloth.ai/docs/basics/unsloth-dynamic-2.0-ggufs)
- [Guia de offload MoE](https://huggingface.co/blog/Doctor-Shotgun/llamacpp-moe-offload-guide)
