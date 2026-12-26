import pytest

from features import organizer
from features.organizer import SortResult, compareSortPerformance, formatSortResults, makeNumbers


class FakeClock:
    # Each sort asks for the time twice: before and after. steps holds how long each sort takes
    def __init__(self, steps):
        self.steps = steps
        self.now = 100.0
        self.calls = 0

    def read(self):
        if self.calls % 2 == 1:
            self.now += self.steps[self.calls // 2]
        self.calls += 1
        return self.now


def useClock(monkeypatch, steps):
    clock = FakeClock(steps)
    monkeypatch.setattr(organizer, "preciseTime", clock.read)
    return clock


# ---------------- makeNumbers ----------------
def testRandomNumbersAreTheSameEveryTime():
    numbers = makeNumbers(500, "random")
    assert numbers == makeNumbers(500, "random")
    assert len(numbers) == 500
    assert numbers != sorted(numbers)
    assert len(set(numbers)) > 490


def testNumbersLookLikeFileSizes():
    for number in makeNumbers(2000, "random"):
        assert type(number) is int
        assert 0 <= number < 2 ** 25


def testSortedAndReversedHoldTheSameNumbers():
    numbers = makeNumbers(300, "random")
    assert makeNumbers(300, "sorted") == sorted(numbers)
    assert makeNumbers(300, "reversed") == sorted(numbers, reverse=True)


@pytest.mark.parametrize("order", ["random", "sorted", "reversed"])
def testNoNumbersAndOneNumber(order):
    assert makeNumbers(0, order) == []
    assert len(makeNumbers(1, order)) == 1


@pytest.mark.parametrize("order", ["", "Random", "backwards", None])
def testUnknownOrderRaises(order):
    with pytest.raises(ValueError):
        makeNumbers(5, order)


# ---------------- compareSortPerformance ----------------
def testFastestFirst(monkeypatch):
    # in the order of allSorts: merge, radix, quick, insertion, bubble, selection
    clock = useClock(monkeypatch, [3.0, 1.0, 2.0, 5.0, 6.0, 4.0])
    results = compareSortPerformance(makeNumbers(50, "random"))
    assert [r.name for r in results] == ["Radix sort", "Quick sort", "Merge sort",
                                         "Selection sort", "Insertion sort", "Bubble sort"]
    assert [r.seconds for r in results] == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    assert clock.calls == 12


def testEqualTimesKeepTheOrderOfTheSorts(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    results = compareSortPerformance([3, 1, 2])
    assert [r.name for r in results] == [name for name, sort, complexity in organizer.allSorts]


@pytest.mark.parametrize("order", ["random", "sorted", "reversed"])
def testAllSixSortsGiveTheSameOrder(monkeypatch, order):
    useClock(monkeypatch, [1.0] * 6)
    results = compareSortPerformance(makeNumbers(200, order))
    assert len(results) == 6
    for result in results:
        assert result.sameOrder is True
        assert result.complexity.startswith("O(")


def testAWrongSortIsFound(monkeypatch):
    def brokenSort(items, key):
        return list(items)

    useClock(monkeypatch, [2.0, 1.0])
    monkeypatch.setattr(organizer, "allSorts", [organizer.allSorts[0], ("Broken sort", brokenSort, "O(n)")])
    results = compareSortPerformance([3, 1, 2])
    assert [(r.name, r.sameOrder) for r in results] == [("Broken sort", False), ("Merge sort", True)]


def testNumbersAreNotChanged(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    numbers = [3, 1, 2]
    compareSortPerformance(numbers)
    assert numbers == [3, 1, 2]


def testEmptyListCanBeCompared(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    assert len(compareSortPerformance([])) == 6


def testTooManyNumbersRaise(monkeypatch):
    # sorts that do nothing, because here we only test the limit
    useClock(monkeypatch, [1.0])
    monkeypatch.setattr(organizer, "allSorts", [("Quick test", lambda items, key: [], "O(1)")])
    assert len(compareSortPerformance([1] * 5000)) == 1
    with pytest.raises(ValueError):
        compareSortPerformance([1] * 5001)


def testRealClockNeverGoesBack():
    from services.fileSystem import preciseTime
    first = preciseTime()
    assert preciseTime() >= first


# ---------------- formatSortResults ----------------
def testFormatShowsMilliseconds():
    results = [SortResult("Radix sort", 0.0015, "O(d * n)", True),
               SortResult("Bubble sort", 0.25, "O(n^2)", False)]
    assert formatSortResults(results) == ["Radix sort   1.50 ms   O(d * n)   same order",
                                          "Bubble sort   250.00 ms   O(n^2)   DIFFERENT ORDER"]


def testFormatWithoutResults():
    assert formatSortResults([]) == ["Nothing to compare."]
