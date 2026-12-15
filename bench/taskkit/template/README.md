# taskkit

Pequena biblioteca de agendamento. Especificação (os testes seguem isto):

## durations.parse_duration(text) -> int (segundos)
- Aceita partes `<n><unidade>` com unidades `s`, `m`, `h`, `d`, em qualquer ordem, opcionalmente separadas por espaços: `"1h30m"`, `"1h 30m"`, `"2d"`, `"45s"`.
- Um número puro (`"90"`) são segundos.
- Texto vazio, desconhecido ou com sobras (`""`, `"abc"`, `"1x"`, `"5m foo"`) levanta `ValueError`.

## retry.backoff_delays(base, factor, max_delay, attempts) -> list[float]
- Atraso antes da tentativa i (i = 0..attempts-1): `base * factor**i`, limitado a `max_delay`.
- `attempts == 0` devolve `[]`.
- `base <= 0`, `factor < 1`, `max_delay < base` ou `attempts < 0` levantam `ValueError`.

## scheduler.Scheduler
- `add(task)`: nome duplicado levanta `ValueError`.
- `order()` devolve os nomes em ordem topológica (dependências antes de quem depende). Entre tarefas prontas ao mesmo tempo, vai primeiro a de maior `priority`; empate -> ordem alfabética do nome.
- Dependência inexistente levanta `UnknownDependencyError(task, dep)`.
- Ciclo levanta `CycleError`; o atributo `.cycle` é a lista de nomes ao longo do ciclo, começando pelo menor nome (ordem alfabética) do ciclo e repetindo-o no fim, ex.: `["a", "b", "c", "a"]`. Uma tarefa que depende de si mesma dá `["a", "a"]`.

## timeline.critical_path(scheduler) -> (total, path)
- `total` é a maior soma de `duration` ao longo de uma cadeia de dependências; `path` é essa cadeia (nomes, dependência primeiro).
- Empate entre cadeias de mesma duração: a cadeia lexicograficamente menor.
- Scheduler vazio -> `(0, [])`. Ciclos e dependências inexistentes levantam os mesmos erros de `order()`.
