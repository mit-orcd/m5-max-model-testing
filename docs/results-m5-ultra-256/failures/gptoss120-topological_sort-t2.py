def topological_sort(deps):
    # collect every node mentioned anywhere
    nodes = set(deps.keys())
    for dlist in deps.values():
        nodes.update(dlist)

    # adjacency: node -> list of its dependencies
    adj = {node: deps.get(node, []) for node in nodes}

    visited = {}          # 0 = unvisited, 1 = visiting, 2 = visited
    order = []

    def dfs(node):
        state = visited.get(node, 0)
        if state == 1:          # back edge → cycle
            return False
        if state == 2:          # already processed
            return True
        visited[node] = 1
        for dep in adj.get(node, []):
            if not dfs(dep):
                return False
        visited[node] = 2
        order.append(node)
        return True

    for n in nodes:
        if visited.get(n, 0) == 0:
            if not dfs(n):
                return None   # cycle detected

    order.reverse()
    return order