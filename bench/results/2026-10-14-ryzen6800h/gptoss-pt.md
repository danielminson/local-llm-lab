No Linux, **processos** são como cozinhas independentes: cada uma tem seu próprio fogão, utensílios e ingredientes. Quando você abre um programa, o sistema cria uma nova cozinha, aloca espaço para suas receitas (memória), e a executa de forma isolada. Se uma cozinha queime, as outras não são afetadas.

**Threads** são os cozinheiros que trabalham dentro da mesma cozinha. Eles compartilham o fogão, os utensílios e os ingredientes, mas cada um segue uma tarefa específica (por exemplo, cortar, mexer, servir). Como estão na mesma cozinha, eles podem trocar informações rapidamente (acessando a mesma memória) e não precisam de tanto espaço ou de um novo fogão. Se um cozinheiro parar, os outros continuam, mas se o fogão falhar, todos sofrem.

Em resumo:
- Processo = cozinha independente, isolamento completo, maior custo de criação.
- Thread = cozinheiro dentro de uma cozinha, compartilha recursos, menor custo, mas mais dependência do “fogão” comum.
