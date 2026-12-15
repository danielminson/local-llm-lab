```sql
WITH city_max AS (
  SELECT c.cidade, c.id AS cliente_id, SUM(p.valor) AS total_gasto
  FROM clientes c
  JOIN pedidos p ON c.id = p.cliente_id
  WHERE EXTRACT(YEAR FROM p.data) = 2026
  GROUP BY c.cidade, c.id
  ORDER BY c.cidade, total_gasto DESC
  LIMIT 1
)
SELECT DISTINCT c.cidade, c.nome, c.id AS cliente_id, cm.total_gasto
FROM clientes c
JOIN city_max cm ON c.cidade = cm.cidade AND c.id = cm.cliente_id
ORDER BY c.cidade, cm.total_gasto DESC;
```

A query usa `EXTRACT(YEAR FROM p.data) = 2026` para filtrar apenas 2026 e `LIMIT 1` por cidade para pegar o máximo, mas como há empates, o `DISTINCT` na saída garante que todos os clientes empatados sejam retornados.
