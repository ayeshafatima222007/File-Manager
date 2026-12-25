import random
import pytest

from core.lruCache import LRUCache


def testCapacityMustBePositive():
    with pytest.raises(ValueError):
        LRUCache(0)


def testStartsEmpty():
    c = LRUCache(3)
    assert c.isEmpty() and c.size == 0 and len(c) == 0
    assert c.getAll() == []
    assert c.get("x") is None
    assert c.get("x", "fallback") == "fallback"


def testTheExampleFromTheProjectDocument():
    # limit 3: open A, B, C -> C B A. Open A again -> A C B. Open D -> D A C (B drops)
    c = LRUCache(3)
    assert c.access("A", "a") is None
    c.access("B", "b")
    c.access("C", "c")
    assert c.keys() == ["C", "B", "A"]
    assert c.access("A", "a") is None
    assert c.keys() == ["A", "C", "B"]
    assert c.access("D", "d") == "B"
    assert c.keys() == ["D", "A", "C"]
    assert c.size == 3
    assert not c.contains("B")


def testGetAllReturnsValuesNewestFirst():
    c = LRUCache(3)
    c.access(1, "one")
    c.access(2, "two")
    assert c.getAll() == ["two", "one"]


def testAccessExistingKeyUpdatesValueWithoutGrowing():
    c = LRUCache(3)
    c.access("A", 1)
    c.access("B", 2)
    c.access("A", 99)
    assert c.size == 2
    assert c.peek("A") == 99
    assert c.keys() == ["A", "B"]


def testGetCountsAsAUseButPeekDoesNot():
    c = LRUCache(3)
    c.access("A", 1)
    c.access("B", 2)
    c.access("C", 3)
    assert c.peek("A") == 1
    assert c.keys() == ["C", "B", "A"]               # peek changed nothing
    assert c.get("A") == 1
    assert c.keys() == ["A", "C", "B"]               # get moved it to the front


def testTheOldestIsTheOneThatDrops():
    c = LRUCache(2)
    c.access("A", 1)
    c.access("B", 2)
    c.get("A")                                        # A is now newer than B
    assert c.access("C", 3) == "B"
    assert c.keys() == ["C", "A"]


def testRemoveFromTheMiddle():
    c = LRUCache(5)
    for k in ["A", "B", "C", "D"]:
        c.access(k, k)
    assert c.remove("B") is True
    assert c.keys() == ["D", "C", "A"]
    assert c.size == 3
    assert c.remove("B") is False
    assert not c.contains("B")


def testRemoveHeadAndTail():
    c = LRUCache(5)
    for k in ["A", "B", "C"]:
        c.access(k, k)
    assert c.remove("C")                              # newest
    assert c.remove("A")                              # oldest
    assert c.keys() == ["B"]


def testEvictLeastRecent():
    c = LRUCache(5)
    c.access("A", 1)
    c.access("B", 2)
    assert c.evictLeastRecent() == "A"
    assert c.keys() == ["B"]
    c.evictLeastRecent()
    with pytest.raises(IndexError):
        c.evictLeastRecent()


def testCapacityOne():
    c = LRUCache(1)
    c.access("A", 1)
    assert c.access("B", 2) == "A"
    assert c.keys() == ["B"]


def testClear():
    c = LRUCache(3)
    c.access("A", 1)
    c.clear()
    assert c.isEmpty()
    assert not c.contains("A")
    c.access("B", 2)
    assert c.keys() == ["B"]


def testIntegerKeysAndLargeNumbers():
    c = LRUCache(2)
    c.access(10 ** 15, "big")
    c.access(7, "seven")
    assert c.contains(10 ** 15)


def testRandomUseMatchesAPlainListModel():
    rng = random.Random(11)
    limit = 5
    c = LRUCache(limit)
    model = []                                        # keys, newest first
    for _ in range(4000):
        key = rng.randint(0, 12)
        action = rng.random()
        if action < 0.6:
            c.access(key, key * 2)
            if key in model:
                model.remove(key)
            model.insert(0, key)
            if len(model) > limit:
                model.pop()
        elif action < 0.8:
            result = c.get(key)
            if key in model:
                assert result == key * 2
                model.remove(key)
                model.insert(0, key)
            else:
                assert result is None
        else:
            removed = c.remove(key)
            assert removed == (key in model)
            if key in model:
                model.remove(key)
        assert c.keys() == model
        assert c.size == len(model) <= limit
