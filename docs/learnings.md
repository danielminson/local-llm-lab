# Aprendizados

1. **Experts na RAM é o que faz MoE grande caber em 8 GB.** `--n-cpu-moe 38` no Qwen3.6-35B-A3B. Com 32 o contexto acima de 8k estoura a VRAM para memória compartilhada e prefill/decode colapsam; 34 aguenta até ~40k.
2. **O prompt do Claude Code tem 17-22k tokens.** Use contexto >= 64k.
3. **MTP ajuda onde o modelo é bom nele:** Qwen3.6 ganha bastante; Gemma 4 só +6%.
4. **Não confie em gpt-oss-20b sem supervisão em código multi-arquivo:** passou 19/21 visíveis e disse que estava tudo certo.
5. **Gemma 4 com thinking é lento** (775 s vs 217 s na mesma tarefa, mesma nota).
6. **"35B-A3B" no nome não prevê o tamanho do arquivo.** O Qwen4-35B-A3B tem BF16 de 112,8 GB (~56B de parâmetros). Olhe os arquivos no Hugging Face antes de decidir a quantização. Tamanhos do Q3_K_XL: Qwen3.5 ~15,5 GB, Qwen4 30,9 GB.
7. **Processo em segundo plano no shell morre com o shell.** Downloads longos: use `curl -C -` retomável e rode como tarefa em segundo plano da ferramenta, não com `&`.
8. **Antes de rodar instalador de terceiros, ler o script.** O `install.ps1` do Strata instala só no nível do usuário, confere SHA-256 e assinatura, e mexe só no PATH do usuário.
9. **Um motor novo pode não aceitar a sua quantização.** O Strata só roda os tamanhos da lista dele por família (Qwen4: Compact, Balanced, Ultra e alguns UD-*); o UD-IQ2_XS baixado não é aceito. Rode `strata launch ... --plan` antes de baixar.
10. **Python não está no PATH do Windows.** Use `uv run python`.
11. **Servidor iniciado fora da tarefa em segundo plano da ferramenta morre sozinho.** O `strata launch` subido com `Start-Process` caiu depois de um tempo; rode como tarefa em segundo plano gerenciada (e mantenha o processo vivo).
12. **O taskkit estava só no scratchpad de uma sessão e foi apagado.** Foi reconstruído a partir do log da sessão em `bench/taskkit/` (a referência passa 31/31; o template falha 14 dos 21 visíveis). Todo harness de teste entra no repo no dia em que é criado.
13. **Qwen4 Compact no Strata iguala a nota do Qwen3.6 MTP no taskkit, mas leva 3x mais tempo** (656 s vs 217 s), consistente com prefill 258 vs 700-850 tok/s e decode 16 vs 41-44 tok/s.
