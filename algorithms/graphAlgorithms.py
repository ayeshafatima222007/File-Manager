# Graph algorithms: BFS, DFS, Kahn's topological sort, and finding loops with BFS.
# V is the number of nodes, E is the number of edges.
# All are iterative: a long chain of files would pass Python's recursion limit.
# uses() and usedBy() copy a list, so each search asks for the list of a node only once.
# None of them changes the graph.

from core.hashMap import HashMap
from core.queue import Queue
from core.stack import Stack


class Reached:
    # One node that BFS found
    def __init__(self, node, steps, cameFrom):
        self.node = node
        self.steps = steps               # 1 means directly connected to the start
        self.cameFrom = cameFrom         # the node before it on the way


def breadthFirst(start, nextOf):
    # BFS: every node that can be reached from start, nearest first.
    # nextOf is graph.uses or graph.usedBy. O(V + E) time, O(V) extra space
    result = []
    seen = HashMap()
    seen.put(start, True)                # so start is never in the result, also in a loop
    queue = Queue()
    queue.enqueue(Reached(start, 0, None))
    while not queue.isEmpty():
        current = queue.dequeue()
        for node in nextOf(current.node):
            if not seen.contains(node):
                # mark it now, not when it leaves the queue, so it can never be in the queue twice
                seen.put(node, True)
                reached = Reached(node, current.steps + 1, current.node)
                result.append(reached)
                queue.enqueue(reached)
    return result


def depthFirst(start, nextOf):
    # DFS: follow the first neighbour to its end, then the second one.
    # Same order as the recursive version. O(V + E) time, O(V + E) extra space
    result = []
    visited = HashMap()
    stack = Stack()
    stack.push(start)
    while not stack.isEmpty():
        node = stack.pop()
        if visited.contains(node):
            continue                     # it was pushed twice and visited on another way
        visited.put(node, True)
        result.append(node)
        neighbours = nextOf(node)
        # push the last neighbour first, so the first one is on top and comes out next
        for i in range(len(neighbours) - 1, -1, -1):
            if not visited.contains(neighbours[i]):
                stack.push(neighbours[i])
    return result


def deleteOrder(graph):
    # Kahn's topological sort: in which order can files be deleted, so that nothing breaks?
    # A node is ready when no remaining node uses it. O(V + E) time, O(V) extra space
    # Returns (order, stuck). stuck has the nodes that never became ready: the nodes in a
    # loop, and also the nodes that a loop uses, directly or indirectly. Those are not in a
    # loop themselves, so stuck alone does not tell which files are in a loop: see findLoops.
    nodes = graph.nodes()
    usersLeft = HashMap()                # node -> how many remaining nodes use it
    ready = Queue()
    for node in nodes:
        count = len(graph.usedBy(node))
        usersLeft.put(node, count)
        if count == 0:
            ready.enqueue(node)

    order = []
    while not ready.isEmpty():
        node = ready.dequeue()
        order.append(node)
        for used in graph.uses(node):    # node is gone, so these have one user less
            count = usersLeft.get(used) - 1
            usersLeft.put(used, count)
            if count == 0:
                ready.enqueue(used)

    stuck = []
    for node in nodes:
        if usersLeft.get(node) > 0:
            stuck.append(node)
    return order, stuck


def findLoops(graph):
    # A list of loops, each a list of nodes. Two loops that share a node are one group.
    # O(V + E) when there is no loop. O(S * (V + E)) in the worst case, S = stuck nodes.
    # O(V) extra space
    order, stuck = deleteOrder(graph)    # every node in a loop is in stuck
    loops = []
    inLoop = HashMap()                   # nodes of the loops found so far
    for f in stuck:
        if inLoop.contains(f):
            continue
        loop = loopOf(graph, f)
        if len(loop) > 0:
            loops.append(loop)
            for node in loop:
                inLoop.put(node, True)
    return loops


def loopOf(graph, f):
    # f and every node in a loop with f, or an empty list. Two BFS runs: O(V + E)
    canReachF = HashMap()
    for reached in breadthFirst(f, graph.usedBy):
        canReachF.put(reached.node, True)
    loop = []
    for reached in breadthFirst(f, graph.uses):
        # f can reach it and it can reach f: there is a way there and a way back
        if canReachF.contains(reached.node):
            loop.append(reached.node)
    if len(loop) == 0:
        return []
    return [f] + loop
