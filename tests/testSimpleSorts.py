import pytest

from algorithms.simpleSorts import bubbleSort, insertionSort, selectionSort
from tests import sortChecks

everySort = pytest.mark.parametrize("sort", [bubbleSort, insertionSort, selectionSort])
stableSorts = pytest.mark.parametrize("sort", [bubbleSort, insertionSort])


# ---------------- the rules for every sort ----------------
@everySort
def testSmallLists(sort):
    sortChecks.checkSmallLists(sort)


@everySort
def testSortedAndReversedLists(sort):
    sortChecks.checkSortedAndReversed(sort)


@everySort
def testListIsNotChanged(sort):
    sortChecks.checkListIsNotChanged(sort)


@everySort
def testKeyIsCalledOncePerItem(sort):
    sortChecks.checkKeyIsCalledOncePerItem(sort)


@everySort
def testKeyIsCalledBeforeSorting(sort):
    sortChecks.checkKeyIsCalledBeforeSorting(sort, [5, 2, 9, 2])


@everySort
def testTextKeys(sort):
    sortChecks.checkTextKeys(sort)


# ---------------- generated lists ----------------
@everySort
def testGeneratedNumbersMatchSorted(sort):
    sortChecks.checkGeneratedNumbers(sort)


@everySort
def testGeneratedTextsMatchSorted(sort):
    sortChecks.checkGeneratedTexts(sort)


@everySort
def testAllItemsAreKept(sort):
    sortChecks.checkGeneratedItemsAreAllKept(sort)


# ---------------- stable or not ----------------
@stableSorts
def testStable(sort):
    sortChecks.checkStable(sort)


def testSelectionSortIsNotStable():
    # the example from the viva note: the swap carries the first 2 past the second 2
    items = sortChecks.makeItems([2, 2, 1])
    assert [x.label for x in selectionSort(items, sortChecks.keyOf)] == [2, 1, 0]


# ---------------- few comparisons on a sorted list ----------------
@stableSorts
def testSortedListNeedsOnlyOnePass(sort):
    comparisons = []

    class CountedKey(int):
        def __gt__(self, other):
            comparisons.append(1)
            return super().__gt__(other)

    assert sort(list(range(100)), CountedKey) == list(range(100))
    assert len(comparisons) == 99
