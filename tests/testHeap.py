import random
import pytest

from core.heap import Heap


def minHeap():
    return Heap(lambda a, b: a < b)


def maxHeap():
    return Heap(lambda a, b: a > b)


def drain(heap):
    result = []
    while not heap.isEmpty():
        result.append(heap.pop())
    return result


# ---------------- basics ----------------
def testStartsEmpty():
    h = minHeap()
    assert h.isEmpty()
    assert h.size == 0
    assert len(h) == 0


def testPeekAndPopOnEmptyRaise():
    h = minHeap()
    with pytest.raises(IndexError):
        h.peek()
    with pytest.raises(IndexError):
        h.pop()
    with pytest.raises(IndexError):
        h.replaceTop(1)


def testMinHeapKeepsSmallestOnTop():
    h = minHeap()
    for x in [5, 3, 8, 1, 9, 2]:
        h.push(x)
        assert h.isValid()
    assert h.peek() == 1
    assert h.size == 6


def testMaxHeapKeepsBiggestOnTop():
    h = maxHeap()
    for x in [5, 3, 8, 1, 9, 2]:
        h.push(x)
    assert h.peek() == 9


def testPeekDoesNotRemove():
    h = minHeap()
    h.push(4)
    h.push(2)
    assert h.peek() == 2
    assert h.size == 2


# ---------------- popping in order ----------------
def testMinHeapPopsInAscendingOrder():
    h = minHeap()
    for x in [5, 3, 8, 1, 9, 2, 7]:
        h.push(x)
    assert drain(h) == [1, 2, 3, 5, 7, 8, 9]


def testMaxHeapPopsInDescendingOrder():
    h = maxHeap()
    for x in [5, 3, 8, 1, 9, 2, 7]:
        h.push(x)
    assert drain(h) == [9, 8, 7, 5, 3, 2, 1]


def testHeapStaysValidAfterEveryPop():
    h = minHeap()
    for x in [9, 4, 7, 1, 8, 2, 6, 3, 5]:
        h.push(x)
    while not h.isEmpty():
        h.pop()
        assert h.isValid()


def testDuplicatesAreKept():
    h = minHeap()
    for x in [3, 1, 3, 1, 2]:
        h.push(x)
    assert drain(h) == [1, 1, 2, 3, 3]


def testOneItem():
    h = minHeap()
    h.push(42)
    assert h.pop() == 42
    assert h.isEmpty()


# ---------------- the rule can be anything ----------------
def testHeapOfFilesByBiggestSize():
    files = [("a", 5), ("b", 50), ("c", 20)]
    h = Heap(lambda x, y: x[1] > y[1])
    for f in files:
        h.push(f)
    assert h.pop() == ("b", 50)
    assert h.pop() == ("c", 20)


def testHeapOfObjectsWithAScore():
    class Item:
        def __init__(self, name, score):
            self.name = name
            self.score = score

    h = Heap(lambda a, b: a.score > b.score)      # max-heap by score
    for name, score in [("x", 10), ("y", 80), ("z", 34)]:
        h.push(Item(name, score))
    assert [h.pop().name for _ in range(3)] == ["y", "z", "x"]


# ---------------- replaceTop and clear ----------------
def testReplaceTop():
    h = minHeap()
    for x in [2, 5, 9]:
        h.push(x)
    assert h.replaceTop(7) == 2
    assert h.isValid()
    assert drain(h) == [5, 7, 9]


def testClear():
    h = minHeap()
    h.push(1)
    h.clear()
    assert h.isEmpty()


# ---------------- the "biggest 3 files" example from the project document ----------------
def testKeepOnlyTheThreeBiggest():
    h = minHeap()                                  # min-heap holding the 3 biggest so far
    for size in [5, 9, 2, 7, 1]:
        if h.size < 3:
            h.push(size)
        elif size > h.peek():
            h.replaceTop(size)
    assert sorted(h.toList()) == [5, 7, 9]


# ---------------- random check ----------------
def testRandomPushPopMatchesSorted():
    rng = random.Random(3)
    h = minHeap()
    model = []
    for _ in range(3000):
        if model and rng.random() < 0.4:
            expected = min(model)
            model.remove(expected)
            assert h.pop() == expected
        else:
            x = rng.randint(0, 500)
            model.append(x)
            h.push(x)
        assert h.size == len(model)
    assert h.isValid()
    assert drain(h) == sorted(model)
