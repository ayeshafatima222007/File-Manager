# Shared by the tests of the six sorts. Not a test file itself.
# Each check takes the sort to test.

import random


class Item:
    # Cannot be compared with < or >, so a sort that compares items and not keys fails
    def __init__(self, key, label):
        self.key = key
        self.label = label


def keyOf(item):
    return item.key


def same(value):
    return value


def makeItems(keys):
    # The label is the position in the list, so we can see the order of equal keys
    items = []
    for i in range(len(keys)):
        items.append(Item(keys[i], i))
    return items


def checkSmallLists(sort):
    assert sort([], same) == []
    assert sort([7], same) == [7]
    assert sort([2, 1], same) == [1, 2]
    assert sort([5, 2, 9, 2], same) == [2, 2, 5, 9]
    assert sort([4, 4, 4, 4], same) == [4, 4, 4, 4]


def checkSortedAndReversed(sort):
    numbers = list(range(100))
    assert sort(numbers, same) == numbers
    assert sort(numbers[::-1], same) == numbers


def checkListIsNotChanged(sort):
    for numbers in [[], [1], [3, 1, 2, 1], [1, 2, 3]]:
        before = list(numbers)
        result = sort(numbers, same)
        assert numbers == before
        assert result is not numbers


def checkKeyIsCalledOncePerItem(sort):
    for keys in [[], [1], [5, 2, 9, 2, 0, 7], list(range(50)), list(range(50, 0, -1))]:
        items = makeItems(keys)
        calls = []

        def countingKey(item):
            calls.append(item.label)
            return item.key

        sort(items, countingKey)
        assert sorted(calls) == list(range(len(items)))


def checkKeyIsCalledBeforeSorting(sort, exampleKeys):
    # A key counts how often it is compared. No comparison before the last call of key
    log = []

    class LoggedKey(type(exampleKeys[0])):
        def __lt__(self, other):
            log.append("compare")
            return super().__lt__(other)

        def __le__(self, other):
            log.append("compare")
            return super().__le__(other)

        def __gt__(self, other):
            log.append("compare")
            return super().__gt__(other)

    def loggedKey(value):
        log.append("key")
        return LoggedKey(value)

    assert sort(exampleKeys, loggedKey) == sorted(exampleKeys)
    assert log[:len(exampleKeys)] == ["key"] * len(exampleKeys)
    assert "key" not in log[len(exampleKeys):]
    assert "compare" in log


def checkTextKeys(sort):
    names = ["notes.txt", "Report.pdf", "app.py", "Zebra.png", "b.jpg", "APP2.py", "", "a.txt"]
    assert sort(names, str.lower) == ["", "a.txt", "app.py", "APP2.py", "b.jpg", "notes.txt",
                                      "Report.pdf", "Zebra.png"]


def checkGeneratedNumbers(sort):
    # 400 lists with 0 to 79 numbers. A small range gives many equal keys
    rng = random.Random(5)
    for i in range(400):
        limit = rng.choice([1, 5, 100, 10 ** 6, 10 ** 12])
        numbers = [rng.randint(-limit, limit) for _ in range(i % 80)]
        assert sort(numbers, same) == sorted(numbers)


def checkGeneratedTexts(sort):
    rng = random.Random(6)
    for i in range(200):
        words = ["".join(rng.choice("abcAB") for _ in range(rng.randint(0, 4))) for _ in range(i % 60)]
        assert [w.lower() for w in sort(words, str.lower)] == sorted(w.lower() for w in words)


def checkGeneratedItemsAreAllKept(sort):
    # Equal keys: every item must still be there exactly once
    rng = random.Random(7)
    for i in range(200):
        items = makeItems([rng.randint(0, 5) for _ in range(i % 60)])
        result = sort(items, keyOf)
        assert [x.key for x in result] == sorted(x.key for x in items)
        assert sorted(x.label for x in result) == list(range(len(items)))


def checkStable(sort):
    items = makeItems([2, 1, 2, 1, 2])
    assert [(x.key, x.label) for x in sort(items, keyOf)] == [(1, 1), (1, 3), (2, 0), (2, 2), (2, 4)]
    # Python's sorted() is stable, so the items must come out in exactly the same order
    rng = random.Random(8)
    for i in range(300):
        items = makeItems([rng.randint(0, 6) for _ in range(i % 70)])
        assert sort(items, keyOf) == sorted(items, key=keyOf)
