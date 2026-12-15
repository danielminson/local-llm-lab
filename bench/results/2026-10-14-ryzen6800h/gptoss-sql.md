**Query**

```sql
WITH totals AS (
    SELECT
        c.cidade,
        c.nome,
        SUM(p.valor) AS total,
        RANK() OVER (PARTITION BY c.cidade ORDER BY SUM(p.valor) DESC) AS rnk
    FROM pedidos p
    JOIN clientes c ON p.cliente_id = c.id
    WHERE EXTRACT(YEAR FROM p.data) = 2026
    GROUP BY c.cidade, c.nome
)
SELECT cidade, nome, total
FROM totals
WHERE rnk = 1
ORDER BY cidade, total DESC;
```

**Explicação (2 linhas)**  
A consulta soma os valores de pedidos de 2026 por cliente e cidade, atribui um ranking dentro de cada cidade (maior gasto recebe 1) e filtra apenas os clientes com rank 1, garantindo que todos os empatados sejam retornados. O resultado mostra a cidade, o nome do cliente e o total gasto.
