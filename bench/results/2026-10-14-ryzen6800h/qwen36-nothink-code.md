```python
def merge_intervals(intervals):
    if not intervals:
        return []
    
    # Sort intervals by start time
    sorted_intervals = sorted(intervals, key=lambda x: x[0])
    
    merged = [sorted_intervals[0]]
    
    for current in sorted_intervals[1:]:
        last = merged[-1]
        if current[0] <= last[1]:
            # Overlapping intervals, merge them
            last[1] = max(last[1], current[1])
        else:
            # Non-overlapping, add to result
            merged.append(current)
    
    return merged


# Test 1: Basic overlapping intervals
assert merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]

# Test 2: No overlapping intervals
assert merge_intervals([[1, 2], [4, 6], [8, 10]]) == [[1, 2], [4, 6], [8, 10]]

# Test 3: All intervals overlapping
assert merge_intervals([[1, 4], [2, 5], [3, 6]]) == [[1, 6]]
```
