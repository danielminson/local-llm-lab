```sql
WITH gastos AS (
  SELECT c.cidade, c.nome, SUM(p.valor) AS total_gasto
  FROM clientes c
  JOIN pedidos p ON c.id = p.cliente_id
  WHERE EXTRACT(YEAR FROM p.data) = 2026
  GROUP BY c.cidade, c.nome
),
ranked AS (
  SELECT cidade, nome, total_gasto,
         RANK() OVER (PARTITION BY cidade ORDER BY total_gasto DESC) as rnk
  FROM gastos
)
SELECT cidade, nome, total_gasto
FROM ranked
WHERE rnk = 1;
```

A primeira CTE agrega o total gasto por cliente em 2026, enquanto a segunda aplica `RANK()` para classificar os maiores valores por cidade. O filtro `WHERE rnk = 1` mantém apenas o topo da classificação, retornando automaticamente todos os clientes empatados.
