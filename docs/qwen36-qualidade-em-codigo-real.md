# Qualidade do Qwen3.6-35B-A3B num app iOS pessoal (v2.0) (achados da revisão de diff)

Contexto: 14 entregas de código em ~3 h 20 min de Qwen. Sem Xcode neste PC, então tudo abaixo foi achado lendo o diff.

## Resultado
- Nenhuma entrega saiu limpa de primeira. Todas precisaram de pelo menos uma rodada de correção minha.
- Cada rodada de correção foi feita pelo próprio Qwen quando a lista era curta (3 a 10 itens, 3 a 9 min). Uma lista de 11 itens estourou 40 min e só aplicou 2.
- 3 retoques de 1 a 5 linhas fui eu que fiz, para não gastar 8 min de rodada.

## Defeitos por categoria
Não compilam (erro certo no Xcode):
- método inexistente: `Planner.intervalTimes` (pertencia a outro tipo), `Calendar.isDate(_, greaterThanOrEqualTo:...)`, `Date.weekday`, helper `timeText(hour:minute:)`
- interpolação `\(date, formatter:)` (não é Swift)
- `guard` sem saída do escopo; `guard` dentro de `@ViewBuilder`
- `if skippedDose {` com `Date?`; mutação de `let`; chamada a membro `private` de outro tipo
- tipo errado em `contains` (UUID contra um tipo de configurações)

Falha em execução:
- mesmo ID de alarme para todos os horários (um sobrescreve o outro)
- gravar `[String: [Int: UUID]]` no UserDefaults (não é property list: derruba o app)
- `all[..<limit]` com menos elementos que `limit`; `nameContains!` com filtro nil

Lógica invertida ou errada:
- `hasResolvedDose` devolvia o contrário (silenciaria a segunda dose do dia)
- registro antigo sem horário valendo para qualquer horário
- botão de lixeira que remove e readiciona; `+3600` minutos no lugar de `+60`
- `!= nil` em array não opcional (liga a UI nova para todo remédio, quebrando a regra de ouro)

Segurança (a que mais importa neste app):
- nomes de dias da semana errados: quinta e sábado apareciam como "Sex" (tela de confirmação mostraria dias trocados)
- campo declarado "ilegível" mantinha o valor no rascunho (violava "nunca palpitar")
- linhas "antes/depois" mostrando "X → vazio" em campos que o modelo nem citou

Itens pedidos e esquecidos ou descartados:
- tratamento do reforço (`armBackup`) ignorado até eu cobrar
- gravação da anotação de pulo e da impressão digital removidas sem querer
- estado "parcial" do calendário descartado na correção seguinte

## Comportamento do agente
- Em prompt grande entrou em modo de plano, chamou subagente e tentou editar com `perl`. Prompt com "use Edit, não use modo de plano, não use perl" resolveu.
- Seguiu bem: estilo do código (comentários em português), compatibilidade com dados antigos quando eu dava a "regra de ouro", testes próprios com boa cobertura.
- Costuma "declarar corrigido" sem reler: quase todo defeito sobreviveu à autoconferência pedida no prompt.

## Hardware (observação, não medição)
- Geração ~38 a 43 tok/s no log do servidor. RAM em 95% durante as rodadas.

## Conclusão
Bom como rascunhador com revisão humana linha a linha e prompts curtos e exatos. Não é seguro aceitar o diff sem compilar: o Xcode vai achar pelo menos os erros de compilação que sobraram.
