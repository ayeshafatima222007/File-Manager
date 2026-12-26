import random

import pytest
from core.graph import Graph


def checkBothDirections(graph):
    # b is in uses(a) exactly when a is in usedBy(b), and both counts are correct
    forward = []
    backward = []
    for node in graph.nodes():
        for other in graph.uses(node):
            forward.append((node, other))
        for other in graph.usedBy(node):
            backward.append((other, node))
    assert sorted(forward) == sorted(backward)
    assert len(forward) == len(set(forward))
    assert graph.edgeCount == len(forward)
    assert graph.nodeCount == len(graph.nodes()) == len(set(graph.nodes()))


def testStartsEmpty():
    g = Graph()
    assert g.nodeCount == 0
    assert g.edgeCount == 0
    assert g.nodes() == []
    assert not g.hasNode("a")


def testAddNode():
    g = Graph()
    g.addNode("a")
    assert g.hasNode("a")
    assert g.nodes() == ["a"]
    assert g.uses("a") == []
    assert g.usedBy("a") == []
    assert g.nodeCount == 1


def testAddingANodeAgainKeepsItsEdges():
    g = Graph()
    g.addEdge("a", "b")
    g.addNode("a")
    g.addNode("b")
    assert g.uses("a") == ["b"]
    assert g.usedBy("b") == ["a"]
    assert g.nodeCount == 2


def testAddEdgeAddsMissingNodesAndBothDirections():
    g = Graph()
    g.addEdge("a", "b")
    assert g.hasNode("a") and g.hasNode("b")
    assert g.uses("a") == ["b"]
    assert g.usedBy("b") == ["a"]
    assert g.uses("b") == []
    assert g.usedBy("a") == []
    assert g.edgeCount == 1


def testSameEdgeTwiceIsStoredOnce():
    g = Graph()
    g.addEdge("a", "b")
    g.addEdge("a", "b")
    assert g.uses("a") == ["b"]
    assert g.usedBy("b") == ["a"]
    assert g.edgeCount == 1


def testOppositeEdgesAreTwoEdges():
    g = Graph()
    g.addEdge("a", "b")
    g.addEdge("b", "a")
    assert g.edgeCount == 2
    checkBothDirections(g)


def testEdgeToItselfIsNotStoredButTheNodeIsAdded():
    g = Graph()
    g.addEdge("a", "a")
    assert g.hasNode("a")
    assert g.nodeCount == 1
    assert g.edgeCount == 0
    assert g.uses("a") == [] and g.usedBy("a") == []


def testNeighboursKeepTheOrderOfAdding():
    g = Graph()
    for name in ["z", "m", "a"]:
        g.addEdge("start", name)
        g.addEdge(name, "end")
    assert g.uses("start") == ["z", "m", "a"]
    assert g.usedBy("end") == ["z", "m", "a"]
    g.removeNode("m")
    assert g.uses("start") == ["z", "a"]
    assert g.usedBy("end") == ["z", "a"]


def testUsesAndUsedByReturnCopies():
    g = Graph()
    g.addEdge("a", "b")
    g.uses("a").append("x")
    g.usedBy("b").clear()
    g.nodes().clear()
    assert g.uses("a") == ["b"]
    assert g.usedBy("b") == ["a"]
    assert g.nodeCount == 2 and len(g.nodes()) == 2


def testUnknownNodeRaises():
    g = Graph()
    g.addNode("a")
    with pytest.raises(ValueError):
        g.uses("b")
    with pytest.raises(ValueError):
        g.usedBy("b")


def testRemoveNodeRemovesEdgesInBothDirections():
    g = Graph()
    g.addEdge("a", "b")
    g.addEdge("b", "c")
    g.addEdge("a", "c")
    assert g.removeNode("b") is True
    assert not g.hasNode("b")
    assert g.uses("a") == ["c"]
    assert g.usedBy("c") == ["a"]
    assert g.nodeCount == 2
    assert g.edgeCount == 1
    with pytest.raises(ValueError):
        g.uses("b")


def testRemoveNodeInALoopOfTwo():
    g = Graph()
    g.addEdge("a", "b")
    g.addEdge("b", "a")
    assert g.removeNode("a")
    assert g.edgeCount == 0
    assert g.uses("b") == [] and g.usedBy("b") == []


def testRemoveUnknownNode():
    g = Graph()
    g.addEdge("a", "b")
    assert g.removeNode("x") is False
    assert g.nodeCount == 2 and g.edgeCount == 1


def testRemovedNodeComesBackWithoutOldEdges():
    g = Graph()
    g.addEdge("a", "b")
    g.removeNode("b")
    g.addNode("b")
    assert g.usedBy("b") == []
    assert g.uses("a") == []


def testManyAdditionsAndRemovalsMatchASimpleModel():
    rng = random.Random(7)
    names = ["n" + str(i) for i in range(25)]
    g = Graph()
    nodes = set()
    edges = set()
    for step in range(3000):
        a = rng.choice(names)
        b = rng.choice(names)
        if rng.random() < 0.9:
            g.addEdge(a, b)
            nodes.update([a, b])
            if a != b:
                edges.add((a, b))
        else:
            assert g.removeNode(a) == (a in nodes)
            nodes.discard(a)
            edges = {(x, y) for (x, y) in edges if x != a and y != a}
        if step % 20 == 0:
            checkBothDirections(g)
    checkBothDirections(g)
    assert set(g.nodes()) == nodes
    for node in nodes:
        assert set(g.uses(node)) == {y for (x, y) in edges if x == node}
        assert set(g.usedBy(node)) == {x for (x, y) in edges if y == node}
