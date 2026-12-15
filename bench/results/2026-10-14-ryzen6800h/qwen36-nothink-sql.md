```sql
SELECT c.cidade, c.nome, SUM(p.valor) AS total_gasto
FROM clientes c
JOIN pedidos p ON c.id = p.cliente_id
WHERE EXTRACT(YEAR FROM p.data) = 2026
GROUP BY c.cidade, c.nome
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.cidade ORDER BY SUM(p.valor) DESC) = 1;
```

PostgreSQL não suporta `QUALIFY` nativamente; a solução correta usa CTE com `RANK()` ou `ROW_NUMBER()` para lidar com empates.
