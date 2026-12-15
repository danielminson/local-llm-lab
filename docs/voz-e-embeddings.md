# 08 — Embeddings, voz e modelos "exóticos": pesquisa de candidatos

> [!WARNING]
> **Removido em 12/dez/2026:** o mini PC não serve mais LLM local (decisão registrada no repo privado de infra do mini PC). Este documento fica como histórico.

> Continuação do [Otimização de LLM no mini PC](minipc-ryzen6800h-vulkan.md).
> **Status (14/out/2026):** pesquisa feita e **5 candidatos testados** (resultados logo abaixo). As seções 1 a 4 mantêm a pesquisa original, com números de terceiros.

---

## Resultados medidos nesta máquina (14/out/2026)

| Candidato | Arquivo | Resultado | Veredito |
|---|---|---|---|
| **Qwen3-Embedding-0.6B** | `Qwen3-Embedding-0.6B-Q8_0.gguf` (0.64 GB) | **6/6** perguntas em PT acharam o trecho certo, com folga (0.58–0.82 contra 0.17–0.44 do 2º lugar). 12 textos em **0.5 s** na GPU | ✅ **Aprovado** |
| **Supertonic 3** (TTS) | ~400 MB, baixado pelo pacote `supertonic` 1.3.1 | **RTF 0.24** na CPU (11 s de áudio em 2.7 s). Voz M1 transcrita pelo whisper sem erro; na F1, "AMD" virou "IND" | ✅ **Escolhido. Voz padrão: M1** (aprovada de ouvido pelo Daniel) |
| **Qwen3-TTS 1.7B Base** | GGUF oficial `ggml-org` (Q8_0 + mmproj, 2.3 GB) | **RTF 1.78** na GPU e 2.17 na CPU, ou seja, mais lento que o tempo real. Pronúncia perfeita no whisper | ⚠️ Lento e, **de ouvido, soa como português de Portugal** (o `--tts-lang pt` não distingue pt-BR). Para sotaque brasileiro, seria preciso clonar uma voz de referência brasileira (`--tts-speaker-file`) |
| **whisper.cpp** (STT) | `ggml-small-q5_1.bin` (190 MB) / `large-v3-turbo-q5_0` (574 MB) | small: **2.7 s** para 11 s de áudio, transcrição correta. large-v3-turbo: 9 s (CPU; não há build Vulkan oficial para Windows) | ✅ **small** para conversa; turbo quando a precisão importar mais que a latência |
| **Bonsai 27B** (1 bit) | `Bonsai-27B-Q1_0.gguf` (3.8 GB) | Carrega no llama.cpp oficial (b11617), mas faz só **4.7 t/s** (GPU ou CPU). No prompt `sql` sem thinking errou (`LIMIT 1` não trata empates) | ❌ Descartado: lento e errou. Com thinking, cada resposta levaria ~8 min |

Como os testes foram feitos:
- **Embeddings:** [`bench/embed_test.py`](../bench/embed_test.py), com 6 documentos e 6 perguntas em PT, medindo se a busca acerta o documento. Servidor: `llama-server --embedding --pooling last -ngl 99 -ub 8192`. Use `127.0.0.1`, não `localhost`: no Windows o `localhost` tenta IPv6 primeiro e custou 4 s a mais por chamada.
- **TTS:**
  - Frase de teste: *"Olá! Este é um teste de síntese de voz em português do Brasil, rodando localmente no mini PC com a placa de vídeo integrada da AMD."*
  - **RTF** = tempo de geração ÷ duração do áudio; abaixo de 1 é mais rápido que o tempo real.
  - Para checar a pronúncia sem ouvir, o áudio volta pelo whisper e o texto é comparado ao original.
  - Qwen3-TTS: `llama-tts -m <gguf> -mm <mmproj> -ngl 99 --tts-lang pt -p "<texto>" -o out.wav`.
  - Supertonic: `TTS().synthesize(texto, voice_style=tts.get_voice_style("M1"), lang="pt")`.
  - Os áudios ficaram em `C:\LLM\tts-out\`, para ouvir e julgar a naturalidade.
- **Bonsai:** `bench/speed.sh` e `bench/quality.sh` com o prompt `sql` ([resposta](../bench/results/2026-10-14-ryzen6800h/bonsai-nothink-sql.md)).

### Embeddings em produção

Servido pelo llama-swap desde 15/out/2026 como `model: "embed"` (aliases `qwen3-embedding`, `text-embedding-3-small`):

```bash
curl http://<tailnet-ip>:11434/v1/embeddings -H 'Content-Type: application/json' \
  -d '{"model":"embed","input":["texto 1","texto 2"]}'
```

- Fica num grupo próprio no llama-swap e convive com o chat e a voz. Testado com o `gpt-oss-20b` (então chamado `geral`) carregado ao mesmo tempo: **6/6** no [`bench/embed_test.py`](../bench/embed_test.py) e 12 textos em **0.46 s** (4.96 s na 1ª chamada, que inclui carregar o modelo).
- **No cliente:** prefixar as **perguntas** com `Instruct: <tarefa>\nQuery: ` (os documentos vão sem prefixo) e normalizar os vetores antes do cosseno. O servidor não normaliza.
- Teste: `uv run bench/embed_test.py http://127.0.0.1:11434 embed`.

### Voz em produção

As duas vozes aprovadas pelo dono do projeto são servidas pelo llama-swap na porta 11434, com a API de TTS da OpenAI:

```bash
curl http://<tailnet-ip>:11434/v1/audio/speech -H 'Content-Type: application/json' \
  -d '{"model":"tts-rapido","input":"Olá!"}' -o fala.wav
```

| `model` | Motor | Voz | Tempo (frase de ~4 s, já carregado) | Quando usar |
|---|---|---|---|---|
| `tts-rapido` | Supertonic 3 (ONNX, CPU) | M1 | **~1 s** | Padrão: respostas faladas, conversa |
| `tts-grave` | OmniVoice (PyTorch, CPU) | "grave" = `male, middle-aged, low pitch`, semente 1234 | **~38 s** (+~17 s na 1ª chamada, para carregar) | Quando a naturalidade importa e dá para esperar |

- **Servidor:** [`configs/tts_server.py`](../configs/tts_server.py), copiado para `C:\LLM\tts\`. É um processo por motor, que o llama-swap sobe sob demanda e derruba após 15 min sem uso. Ambiente Python: `C:\LLM\tts\.venv` (Python 3.12, `uv pip install supertonic omnivoice soundfile`).
- **A voz grave usa o modo por descrição, não clonagem.** Clonar o áudio aprovado (8 s de referência) levava ~90 s por frase; com referência de 3.8 s, ~54 s. A descrição com **semente fixa** gera sempre a mesma voz em ~38 s. O servidor ainda aceita voz clonada (`"voice": "<nome>"` carrega `C:\LLM\tts\voices\<nome>.pt`), mas é ~3× mais lenta.
- **Pegadinha:** no Git Bash, `curl -d` com acento manda bytes em cp1252 e o servidor recusa (`UnicodeDecodeError`). Monte o JSON com `jq -a`, ou chame de Linux/Python.

**Cascata de voz que fica viável:** whisper small (~2.7 s) → gpt-oss (~15 t/s) → Supertonic (RTF 0.24). Somando, a latência é de ~5–10 s por turno, dominada pelo tamanho da resposta do LLM.

---

## 0. Linha de raciocínio

1. O chat já está bem atendido pelo **gpt-oss-20b**, e o Gemma 26B fica como opção para PT-BR e imagens (ver [minipc-ryzen6800h-vulkan.md](minipc-ryzen6800h-vulkan.md)). Nenhum outro modelo de chat que caiba aqui ganha deles (seção 7 do [minipc-ryzen6800h-vulkan.md](minipc-ryzen6800h-vulkan.md)).
2. Então um 3º, 4º ou 5º modelo só faz sentido com **outra função**: embeddings (busca semântica e RAG), **voz** (TTS e, um dia, conversa por voz) ou um modelo de código "comprimido".
3. Para cada função, os critérios são:
   - **português**;
   - roda no Windows com a **Radeon 680M (Vulkan/DirectML)** ou na CPU com velocidade aceitável;
   - **pequeno o bastante** para ficar carregado junto com o gpt-oss (~12 GB). O pool Vulkan é de ~20 GB;
   - licença aberta.
4. A mesma regra do [minipc-ryzen6800h-vulkan.md](minipc-ryzen6800h-vulkan.md) vale aqui: **números de fabricante não valem como resultado**. Cada candidato aprovado aqui ainda precisa ser medido com o `bench/`.

---

## 1. Embeddings

| Modelo | Tamanho | PT-BR | Roda como | Veredito |
|---|---|---|---|---|
| **Qwen3-Embedding-0.6B** | ~0.6 GB (Q8_0) | No MTEB-PT ficou acima do multilingual-e5-small; dimensão 1024, contexto de 32k | GGUF oficial no **llama.cpp**: `llama-server --embedding --pooling last` | **⭐ Escolhido** |
| EmbeddingGemma-300M | ~0.3 GB | Bem colocado no MTEB-BR (benchmark de pt-BR) | GGUF/ONNX; houve relato de llama.cpp lento | Alternativa leve |
| multilingual-e5-small | ~0.1 GB | Base sólida e barata | ONNX/sentence-transformers | Só como baseline |
| bge-m3 | ~1.2 GB | Bom; tem vários modos de busca | GGUF | Mais pesado sem ganho claro |

Pegadinhas do Qwen3-Embedding no llama.cpp:
- O modelo espera o token `<|endoftext|>` no fim do texto. Confira se o servidor adiciona ou se é preciso concatenar.
- O `llama-server` não normaliza os vetores. Normalize no cliente antes de calcular o cosseno.
- **Não** ligue `--reranking` e `--embedding` juntos: os vetores saem zerados ([llama.cpp#20085](https://github.com/ggml-org/llama.cpp/issues/20085)).

Uso previsto: RAG com Postgres + pgvector na VM (backlog do doc 05). Como é minúsculo, pode ficar carregado o tempo todo ao lado do gpt-oss.

---

## 2. TTS (texto → fala)

| Modelo | Tamanho | PT-BR | Roda como | Veredito |
|---|---|---|---|---|
| **Qwen3-TTS** (0.6B / 1.7B) | 1–2 GB (GGUF Q4/Q5) | ✅ Está entre os 10 idiomas; clona voz; streaming de ~97 ms | O projeto [Qwen3-TTS-GGUF](https://github.com/HaujetZhao/Qwen3-TTS-GGUF) roda a parte principal no **llama.cpp (Vulkan)** e o resto em **ONNX (DirectML no Windows)**; há também o [qwen3-tts.cpp](https://github.com/predict-woo/qwen3-tts.cpp) | **⭐ Principal candidato:** qualidade alta e caminho real para usar a GPU AMD |
| **Supertonic 3** (Supertone) | ~99M parâmetros | ✅ 31 idiomas, incluindo `pt` | **ONNX Runtime** puro, roda em CPU e até no navegador; `pip install supertonic` | **⭐ Candidato rápido:** o fabricante fala em até 167× o tempo real. Bom para respostas curtas e baixa latência. ⚠️ O repo do GitHub foi **arquivado em 09/set/2026**; ver onde ficaram os pesos (Hugging Face) |
| **OmniVoice** (k2-fsa) | baseado no Qwen3-0.6B | ✅ **600+ idiomas**; português com ~16.8 mil horas de treino. Clona voz com **3–10 s** de referência, e o **sotaque segue o áudio de referência** (clonando uma voz brasileira, sai pt-BR) | PyTorch (`pip install omnivoice`); aqui rodaria na CPU. Apache-2.0 | **Testado (14/out):** na CPU, **RTF ~7** (8 s de áudio em 55 s) e 3.1 GB de cache. Pronúncia correta no whisper. O modo "voice design" só aceita gênero, idade, tom, sussurro, sotaques do inglês e dialetos chineses: `carioca accent` dá erro (`unsupported`). Sotaque regional brasileiro só clonando uma voz de referência com esse sotaque. ❌ Lento demais aqui sem GPU NVIDIA |
| Chatterbox Multilingual | ~0.5B | ✅ Modelo dedicado a pt-BR/pt-PT; clona voz; MIT | PyTorch; espera CUDA (8–16 GB de VRAM) | ❌ Aqui cairia na CPU (sem CUDA/ROCm no Windows): lento |
| Kokoro 82M | 82M | ⚠️ As fontes divergem sobre vozes em pt-BR; não clona | ONNX/CPU, levíssimo | Plano C |
| VibeVoice | 1.5–7B | ❌ Só inglês e chinês; licença de pesquisa | PyTorch | Descartado |

Números de terceiros para o Qwen3-TTS 1.7B em GGUF:
- **CPU i7-12700H:** RTF ≈ 0.62, ou seja, gera 1 s de áudio em 0.62 s.
- **CPU/iGPU (autor do Qwen3-TTS-GGUF):** RTF ≈ 1.3.
- RTF abaixo de 1 é mais rápido que o tempo real, o mínimo para conversa.

**Teste planejado:** a mesma frase em PT-BR no Qwen3-TTS e no Supertonic 3, medindo o RTF e ouvindo a naturalidade (sotaque e entonação).

---

## 3. Speech-to-speech (conversa por voz direto, áudio → áudio)

| Modelo | Tamanho | PT-BR | Situação |
|---|---|---|---|
| LFM2.5-Audio (Liquid AI) | 1.5B (~1.1 GB Q4) | ❌ **Só inglês** (multilíngue prometido) | Roda no `llama-liquid-audio-server` (fork/PR do llama.cpp ainda não integrado) |
| Qwen3-Omni-30B-A3B | ~30B MoE | ✅ Entende e fala PT | Pesado (como o Qwen3.6 35B, só caberia em Q3); suporte a **áudio de saída** no llama.cpp é incerto |
| NemotronLabs VoiceChat | ? | Não documentado | Paper de set/2026, full-duplex com tool calling; muito novo |
| Moshi (Kyutai) | 7B | ❌ Sem PT | Bem abaixo dos mais novos no VoiceBench |

**Conclusão:** hoje nenhum speech-to-speech atende PT-BR nesta máquina. O caminho realista é a **cascata**:

```
microfone → whisper.cpp (Vulkan) → texto → gpt-oss-20b → texto → Qwen3-TTS / Supertonic → alto-falante
              STT ~1.5 GB                    ~12 GB                   TTS ~0.1–2 GB
```

Tudo junto dá ~14–16 GB e cabe no pool de ~20 GB. A latência fica na ordem de alguns segundos por turno, dominada pelo gpt-oss (~15 t/s).


---

## 4. Modelos "exóticos"

### Bonsai 27B (PrismML): 1 bit

- **O que é:** o **Qwen3.6-27B** (denso) quantizado em **1 bit** (pesos {−1, +1}, 1.125 bits por peso), com **3.9 GB**. Apache 2.0.
- **Qualidade, segundo o fabricante:** 76.1 de média em 15 benchmarks, contra 85.1 do FP16 (89.5%). Para comparar, o mesmo modelo em IQ2_XXS fica em 72.7. Em código: 81.9 contra 88.7.
- **Velocidade aqui (estimativa):** como é denso, lê os 3.9 GB inteiros a cada token. Com os ~42 GB/s efetivos medidos no [minipc-ryzen6800h-vulkan.md](minipc-ryzen6800h-vulkan.md), o teto é ~10 t/s; na prática, uns **6–9 t/s**.
- **Pegadinha:** o suporte oficial é **CUDA, Metal e CPU, sem Vulkan**, e pede o **fork do llama.cpp da PrismML** (kernels `Q1_0_g128`). Na 680M deve rodar só na CPU.
- **Veredito: vale um teste.** Pode ser o modelo de código mais forte que cabe aqui, já que o Qwen3.6-27B tem SWE-bench de 77%. O preço é ser lento e "pensar" muito. Primeiro, testar se o llama.cpp oficial (b11617) carrega o arquivo; se não carregar, decidir se vale compilar o fork.

### Edge0

- **O que é:** um runtime que roda o **Qwen3.6-35B-A3B** (o mesmo MoE do [minipc-ryzen6800h-vulkan.md](minipc-ryzen6800h-vulkan.md)) em **~3 GB de RAM**, lendo os pesos do **SSD** durante a geração, com um roteador treinado que prevê quais experts carregar. Apache 2.0, código aberto desde set/2026.
- **Veredito: não faz sentido aqui.** Foi feito para aparelhos com pouca RAM (celular, notebook de 8 GB). Esta máquina tem ~20 GB para a GPU: carregar tudo na memória é sempre mais rápido que buscar no SSD. Além disso, o suporte a Windows e GPU é recente e só tem números de Mac.
- Pode fazer sentido para o **PC do irmão**, se ele tiver pouca RAM.

---

## 5. Plano de testes (executado em 14/out/2026; resultados no topo)

| # | Teste | Download | Verificação |
|---|---|---|---|
| 1 | Qwen3-Embedding-0.6B | 0.64 GB | Frases parecidas em PT ficam mais próximas que frases diferentes |
| 2 | Qwen3-TTS 1.7B (GGUF) | ~2 GB + projeto da comunidade (ler o código antes de rodar) | RTF < 1 e áudio natural em PT-BR |
| 3 | Supertonic 3 | ~0.4 GB | RTF e naturalidade, comparados ao Qwen3-TTS |
| 4 | Bonsai 27B | 3.9 GB | Carrega no llama.cpp oficial? t/s e respostas nos `bench/prompts*.txt` |
| 5 | whisper.cpp (Vulkan) | ~1.5 GB | Transcrição de áudio em PT, para fechar a cascata de voz |

---

## 6. Fontes

**Embeddings:** [Qwen3-Embedding-0.6B-GGUF](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF) · [MTEB-PT](https://arxiv.org/html/2607.04071) · [MTEB-BR](https://arxiv.org/html/2607.04581v2) · [llama.cpp#20085](https://github.com/ggml-org/llama.cpp/issues/20085) · [guia BentoML](https://www.bentoml.com/blog/a-guide-to-open-source-embedding-models) · [embeddings no Ollama (MTEB)](https://www.morphllm.com/ollama-embedding-models)

**TTS:** [OmniVoice](https://github.com/k2-fsa/OmniVoice) · [OmniVoice (DEV)](https://dev.to/_46ea277e677b888e0cd13/omnivoice-open-source-tts-with-600-languages-and-zero-shot-voice-cloning-1mpn) · [Qwen3-TTS-GGUF](https://github.com/HaujetZhao/Qwen3-TTS-GGUF) · [qwen3-tts.cpp](https://github.com/predict-woo/qwen3-tts.cpp) · [Qwen3-TTS em Rust](https://github.com/QwenLM/Qwen3-TTS/discussions/187) · [Qwen3-TTS em 3 máquinas](https://tinycomputers.io/posts/the-real-cost-of-running-qwen-tts-locally-three-machines-compared.html) · [Supertonic 2 (HF)](https://huggingface.co/Supertone/supertonic-2) · [Supertonic (GitHub, arquivado)](https://github.com/supertone-inc/supertonic) · [Supertonic v3 (MarkTechPost)](https://www.marktechpost.com/2026/05/15/supertone-releases-supertonic-v3-on-device-text-to-speech-model-with-31-language-support-fewer-reading-failures-and-expression-tags/) · [supertonic-py](https://supertone-inc.github.io/supertonic-py/) · [comparativo Kokoro/Chatterbox/VibeVoice/Qwen3-TTS](https://www.tryspeakeasy.io/blog/open-source-text-to-speech-2026) · [pinggy TTS](https://pinggy.io/blog/best_open_source_self_hosted_text_to_speech_models/)

**Speech-to-speech:** [LFM2.5-Audio](https://huggingface.co/LiquidAI/LFM2.5-Audio-1.5B) · [Liquid docs (llama.cpp)](https://docs.liquid.ai/deployment/on-device/llama-cpp/multimodal) · [LFM2-Audio](https://www.liquid.ai/blog/lfm2-audio-an-end-to-end-audio-foundation-model) · [Qwen3-Omni-30B-A3B](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct) · [NemotronLabs VoiceChat](https://arxiv.org/html/2609.21967v1)

**Exóticos:** [Bonsai-27B-gguf](https://huggingface.co/prism-ml/Bonsai-27B-gguf) · [Bonsai 27B (MarkTechPost)](https://www.marktechpost.com/2026/07/14/prismml-releases-bonsai-27b-1-bit-and-ternary-builds-of-qwen3-6-27b-that-run-on-laptops-and-phones/) · [Bonsai-demo](https://github.com/PrismML-Eng/Bonsai-demo) · [Edge0 (GitHub)](https://github.com/Edge0-AI/edge0) · [edge0.ai](https://edge0.ai/) · [Edge0 (explainx)](https://explainx.ai/blog/edge0-35b-on-device-model-apple-silicon-2026)
