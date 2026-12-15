```python
def merge_intervals(intervals):
    if not intervals:
        return []

    # Ordena os intervalos pelo início
    intervals.sort(key=lambda x: x[0])

    merged = []
    for interval in intervals:
        # Se a lista estiver vazia ou não houver sobreposição, adiciona o intervalo
        if not merged or interval[0] > merged[-1][1]:
            merged.append(interval)
        else:
            # Há sobreposição, mescla atualizando o fim para o maior valor encontrado
            merged[-1][1] = max(merged[-1][1], interval[1])

    return merged

# Testes
assert merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
assert merge_intervals([[1, 4], [2, 3]]) == [[1, 4]]
assert merge_intervals([[1, 2], [3, 4], [5, 6]]) == [[1, 2], [3, 4], [5, 6]]
```
