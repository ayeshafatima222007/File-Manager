import random

import pytest
from core.graph import Graph
from algorithms.graphAlgorithms import breadthFirst, deleteOrder, depthFirst, dijkstra, findLoops


def makeGraph(edges, nodes=()):
    g = Graph()
    for node in nodes:
        g.addNode(node)
    for a, b in edges:
        g.addEdge(a, b)
    return g


def snapshot(graph):
    # everything the graph holds, to see that an algorithm changed nothing
    lists = [(node, graph.uses(node), graph.usedBy(node)) for node in graph.nodes()]
    return lists, graph.nodeCount, graph.edgeCount


def names(reachedList):
    return [reached.node for reached in reachedList]


def loopSets(loops):
    # loops in a form that does not depend on the order
    return sorted(sorted(loop) for loop in loops)


# ---------------- the checks that every graph must pass ----------------
def distances(graph, nextOf):
    # The slow way: for every pair (a, b), the shortest number of steps from a to b.
    # A pair that is missing means "cannot be reached". (a, a) is there only in a loop
    nodes = graph.nodes()
    dist = {}
    for a in nodes:
        for b in nextOf(a):
            dist[(a, b)] = 1
    for middle in nodes:
        for a in nodes:
            for b in nodes:
                if (a, middle) in dist and (middle, b) in dist:
                    way = dist[(a, middle)] + dist[(middle, b)]
                    if way < dist.get((a, b), way + 1):
                        dist[(a, b)] = way
    return dist


def recursiveOrder(node, nextOf, visited):
    visited.append(node)
    for other in nextOf(node):
        if other not in visited:
            recursiveOrder(other, nextOf, visited)
    return visited


def checkBfs(start, nextOf, dist, nodes):
    result = breadthFirst(start, nextOf)
    expected = {b: dist[(start, b)] for b in nodes if b != start and (start, b) in dist}
    assert len(result) == len(expected)
    assert {r.node: r.steps for r in result} == expected
    steps = [r.steps for r in result]
    assert steps == sorted(steps)
    # cameFrom leads back to the start in exactly that number of steps
    cameFrom = {r.node: r.cameFrom for r in result}
    for r in result:
        node = r.node
        for _ in range(r.steps):
            assert node != start
            assert node in nextOf(cameFrom[node])
            node = cameFrom[node]
        assert node == start


def checkDeleteOrder(graph, order, stuck):
    assert sorted(order + stuck) == sorted(graph.nodes())
    place = {node: i for i, node in enumerate(order)}
    for node in order:
        for user in graph.usedBy(node):
            assert user in place and place[user] < place[node]
    for node in stuck:
        assert any(user not in place for user in graph.usedBy(node))


def checkEverything(graph):
    before = snapshot(graph)
    nodes = graph.nodes()
    dist = distances(graph, graph.uses)
    for nextOf in [graph.uses, graph.usedBy]:
        if nextOf == graph.uses:
            way = dist
        else:
            way = {(b, a): steps for (a, b), steps in dist.items()}
        for start in nodes:
            checkBfs(start, nextOf, way, nodes)
            assert depthFirst(start, nextOf) == recursiveOrder(start, nextOf, [])

    order, stuck = deleteOrder(graph)
    checkDeleteOrder(graph, order, stuck)
    # stuck: the nodes in a loop, and everything that a loop can reach
    inLoop = {a for a in nodes if (a, a) in dist}
    assert set(stuck) == {b for b in nodes if any((a, b) in dist for a in inLoop)}

    # same loop exactly when each can reach the other
    expected = {tuple(sorted(b for b in nodes if (a, b) in dist and (b, a) in dist)) for a in inLoop}
    assert loopSets(findLoops(graph)) == sorted(list(group) for group in expected)
    assert snapshot(graph) == before


# ---------------- small graphs ----------------
def testEmptyGraph():
    g = Graph()
    assert deleteOrder(g) == ([], [])
    assert findLoops(g) == []


def testOneNode():
    g = makeGraph([], ["a"])
    assert breadthFirst("a", g.uses) == []
    assert depthFirst("a", g.uses) == ["a"]
    assert deleteOrder(g) == (["a"], [])
    assert findLoops(g) == []


def testUnknownStartRaises():
    g = makeGraph([], ["a"])
    with pytest.raises(ValueError):
        breadthFirst("x", g.uses)
    with pytest.raises(ValueError):
        depthFirst("x", g.usedBy)


def testTwoSeparateParts():
    g = makeGraph([("a", "b"), ("x", "y")])
    assert names(breadthFirst("a", g.uses)) == ["b"]
    assert depthFirst("x", g.uses) == ["x", "y"]
    order, stuck = deleteOrder(g)
    assert sorted(order) == ["a", "b", "x", "y"] and stuck == []
    checkEverything(g)


def testDiamond():
    g = makeGraph([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])
    result = breadthFirst("a", g.uses)
    assert [(r.node, r.steps, r.cameFrom) for r in result] == [("b", 1, "a"), ("c", 1, "a"), ("d", 2, "b")]
    assert depthFirst("a", g.uses) == ["a", "b", "d", "c"]
    order, stuck = deleteOrder(g)
    assert order[0] == "a" and order[3] == "d" and stuck == []
    assert findLoops(g) == []
    checkEverything(g)


def testBfsTakesTheShortWay():
    # d is reached directly and also over b and c
    g = makeGraph([("a", "b"), ("b", "c"), ("c", "d"), ("a", "d")])
    steps = {r.node: r.steps for r in breadthFirst("a", g.uses)}
    assert steps == {"b": 1, "d": 1, "c": 2}


def testDfsVisitsANodeOnTheFirstWayLikeTheRecursiveVersion():
    # c is a neighbour of a, but it is reached earlier through b
    g = makeGraph([("a", "b"), ("a", "c"), ("a", "d"), ("b", "d"), ("d", "c")])
    assert depthFirst("a", g.uses) == ["a", "b", "d", "c"]
    checkEverything(g)


def testLoopOfTwo():
    g = makeGraph([("a", "b"), ("b", "a")])
    assert names(breadthFirst("a", g.uses)) == ["b"]
    assert depthFirst("a", g.uses) == ["a", "b"]
    order, stuck = deleteOrder(g)
    assert order == [] and sorted(stuck) == ["a", "b"]
    assert loopSets(findLoops(g)) == [["a", "b"]]
    checkEverything(g)


def testLoopOfThree():
    g = makeGraph([("a", "b"), ("b", "c"), ("c", "a")])
    assert names(breadthFirst("a", g.uses)) == ["b", "c"]
    assert names(breadthFirst("a", g.usedBy)) == ["c", "b"]
    assert loopSets(findLoops(g)) == [["a", "b", "c"]]
    checkEverything(g)


def testTwoLoopsThatShareANodeAreOneGroup():
    g = makeGraph([("a", "m"), ("m", "a"), ("m", "z"), ("z", "m")])
    assert loopSets(findLoops(g)) == [["a", "m", "z"]]
    checkEverything(g)


def testTwoLoopsWithAnArrowBetweenThemStayTwo():
    g = makeGraph([("a", "b"), ("b", "a"), ("b", "c"), ("c", "d"), ("d", "c")])
    assert loopSets(findLoops(g)) == [["a", "b"], ["c", "d"]]
    checkEverything(g)


def testLoopThatUsesANormalFile():
    # normal and deeper are stuck, but they are not in the loop
    g = makeGraph([("a", "b"), ("b", "a"), ("b", "normal"), ("normal", "deeper")])
    order, stuck = deleteOrder(g)
    assert order == []
    assert sorted(stuck) == ["a", "b", "deeper", "normal"]
    assert loopSets(findLoops(g)) == [["a", "b"]]
    checkEverything(g)


def testNormalFileThatUsesALoop():
    g = makeGraph([("normal", "a"), ("a", "b"), ("b", "a")])
    order, stuck = deleteOrder(g)
    assert order == ["normal"]
    assert sorted(stuck) == ["a", "b"]
    assert loopSets(findLoops(g)) == [["a", "b"]]
    checkEverything(g)


def testFileThatLinksToItselfIsNotALoop():
    g = makeGraph([("a", "a")])
    assert deleteOrder(g) == (["a"], [])
    assert findLoops(g) == []


# ---------------- big graphs: no recursion error ----------------
def testChainOf5000():
    chain = ["n" + str(i) for i in range(5000)]
    g = makeGraph(zip(chain, chain[1:]))
    before = snapshot(g)
    result = breadthFirst("n0", g.uses)
    assert names(result) == chain[1:]
    assert result[-1].steps == 4999
    assert depthFirst("n0", g.uses) == chain
    assert depthFirst("n4999", g.usedBy) == chain[::-1]
    assert deleteOrder(g) == (chain, [])
    assert findLoops(g) == []
    assert snapshot(g) == before


def testLoopOf5000():
    chain = ["n" + str(i) for i in range(5000)]
    g = makeGraph(zip(chain, chain[1:] + chain[:1]))
    before = snapshot(g)
    assert names(breadthFirst("n0", g.uses)) == chain[1:]
    assert depthFirst("n0", g.uses) == chain
    order, stuck = deleteOrder(g)
    assert order == [] and len(stuck) == 5000
    loops = findLoops(g)
    assert len(loops) == 1
    assert sorted(loops[0]) == sorted(chain)
    assert snapshot(g) == before


# ---------------- each list is asked for only once ----------------
def testEachListIsAskedForOncePerAlgorithm():
    g = makeGraph([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d"), ("d", "a"), ("c", "b")])
    for algorithm in [breadthFirst, depthFirst]:
        asked = []

        def nextOf(node):
            asked.append(node)
            return g.uses(node)

        algorithm("a", nextOf)
        assert sorted(asked) == ["a", "b", "c", "d"]


def testDeleteOrderAsksForEachListOnce():
    class CountingGraph(Graph):
        asked = []

        def uses(self, f):
            self.asked.append(("uses", f))
            return super().uses(f)

        def usedBy(self, f):
            self.asked.append(("usedBy", f))
            return super().usedBy(f)

    g = CountingGraph()
    for a, b in [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")]:
        g.addEdge(a, b)
    deleteOrder(g)
    assert len(g.asked) == 8
    assert len(set(g.asked)) == 8


# ---------------- random graphs against the slow way ----------------
def testRandomGraphsMatchTheSlowWay():
    rng = random.Random(2026)
    withLoop = 0
    withoutLoop = 0
    for _ in range(400):
        nodes = ["f" + str(i) for i in range(rng.randint(1, 8))]
        g = makeGraph([], nodes)
        for _ in range(rng.randint(0, 2 * len(nodes))):
            g.addEdge(rng.choice(nodes), rng.choice(nodes))
        checkEverything(g)
        if len(findLoops(g)) > 0:
            withLoop += 1
        else:
            withoutLoop += 1
    # the check means something only if both kinds were made
    assert withLoop > 50 and withoutLoop > 50

# ---------------- Dijkstra ----------------
def cheapest(graph, start, costs):
    # The slow way (Bellman-Ford): try every edge again until no cost gets lower
    best = {start: 0}
    changed = True
    while changed:
        changed = False
        for a in graph.nodes():
            for b in graph.uses(a):
                if a in best and best[a] + costs[(a, b)] < best.get(b, float("inf")):
                    best[b] = best[a] + costs[(a, b)]
                    changed = True
    del best[start]
    return best


def testDijkstraTakesTheCheapWayAndNotTheShortOne():
    costs = {("a", "d"): 10, ("a", "b"): 1, ("b", "c"): 2, ("c", "d"): 3}
    g = makeGraph(list(costs))
    result = dijkstra("a", g.uses, lambda a, b: costs[(a, b)])
    assert [(w.node, w.cost, w.steps, w.cameFrom) for w in result] == [
        ("b", 1, 1, "a"), ("c", 3, 2, "b"), ("d", 6, 3, "c")]
    assert [(r.node, r.steps) for r in breadthFirst("a", g.uses)][0] == ("d", 1)      # BFS: fewest steps


def testDijkstraAloneAndInALoop():
    assert dijkstra("a", makeGraph([], ["a"]).uses, lambda a, b: 1) == []
    g = makeGraph([("a", "b"), ("b", "a")])
    assert names(dijkstra("a", g.uses, lambda a, b: 0)) == ["b"]


def testDijkstraRefusesBadInput():
    g = makeGraph([("a", "b")])
    with pytest.raises(ValueError, match="negative"):
        dijkstra("a", g.uses, lambda a, b: -1)
    with pytest.raises(ValueError):
        dijkstra("x", g.uses, lambda a, b: 1)


def testDijkstraOnRandomGraphs():
    rng = random.Random(7)
    for _ in range(150):
        nodes = ["n" + str(i) for i in range(rng.randint(1, 9))]
        edges = [(a, b) for a in nodes for b in nodes if a != b and rng.random() < 0.3]
        g = makeGraph(edges, nodes)
        before = snapshot(g)
        costs = {edge: rng.randint(0, 6) for edge in edges}
        for start in nodes:
            result = dijkstra(start, g.uses, lambda a, b: costs[(a, b)])
            assert {w.node: w.cost for w in result} == cheapest(g, start, costs)
            assert len(names(result)) == len(set(names(result)))
            assert [w.cost for w in result] == sorted(w.cost for w in result)
            # cameFrom is a real way with exactly this cost and number of steps
            wayTo = {w.node: w for w in result}
            for w in result:
                node, cost, steps = w.node, 0, 0
                while node != start:
                    cost += costs[(wayTo[node].cameFrom, node)]
                    steps += 1
                    node = wayTo[node].cameFrom
                assert (cost, steps) == (w.cost, w.steps)
            # with equal costs it is BFS
            same = dijkstra(start, g.uses, lambda a, b: 1)
            assert [(w.node, w.steps, w.cameFrom) for w in same] == [
                (r.node, r.steps, r.cameFrom) for r in breadthFirst(start, g.uses)]
        assert snapshot(g) == before
