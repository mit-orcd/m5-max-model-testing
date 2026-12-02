```python
def topological_sort(deps):
    from collections import deque

    nodes = set(deps)
    for dep_list in deps.values():
        nodes.update(dep_list)

    remaining = {}
    dependents = {n: [] for n in nodes}

    for node, dep_list in deps.items():
        unique_deps = set(dep_list)
        remaining[node] = len(unique_deps)
        for d in unique_deps:
            dependents[d].append(node)

    for n in nodes