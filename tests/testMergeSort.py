from algorithms.mergeSort import mergeSort
from algorithms.sortPairs import makePairs
from algorithms import mergeSort as mergeModule
from tests import sortChecks


# ---------------- the rules for every sort ----------------
def testSmallLists():
    sortChecks.checkSmallLists(mergeSort)


def testSortedAndReversedLists():
    sortChecks.checkSortedAndReversed(mergeSort)


def testListIsNotChanged():
    sortChecks.checkListIsNotChanged(mergeSort)


def testKeyIsCalledOncePerItem():
    sortChecks.checkKeyIsCalledOncePerItem(mergeSort)


def testKeyIsCalledBeforeSorting():
    sortChecks.checkKeyIsCalledBeforeSorting(mergeSort, [5, 2, 9, 2])


def testTextKeys():
    sortChecks.checkTextKeys(mergeSort)


# ---------------- generated lists ----------------
def testGeneratedNumbersMatchSorted():
    sortChecks.checkGeneratedNumbers(mergeSort)


def testGeneratedTextsMatchSorted():
    sortChecks.checkGeneratedTexts(mergeSort)


def testAllItemsAreKept():
    sortChecks.checkGeneratedItemsAreAllKept(mergeSort)


# ---------------- merge sort only ----------------
def testStable():
    sortChecks.checkStable(mergeSort)


def testSortByNameThenByTypeKeepsTheNamesInOrder():
    # the example from the viva note
    names = ["b.txt", "c.pdf", "a.txt", "a.pdf"]
    byName = mergeSort(names, sortChecks.same)
    byType = mergeSort(byName, lambda name: name[name.rfind("."):])
    assert byType == ["a.pdf", "c.pdf", "a.txt", "b.txt"]


def testDecimalKeys():
    assert mergeSort([2.5, -1.25, 2.25], sortChecks.same) == [-1.25, 2.25, 2.5]


def testMergeTakesTheLeftItemFirstWhenKeysAreEqual():
    items = sortChecks.makeItems([1, 3, 1, 2])
    pairs = makePairs(items, sortChecks.keyOf)
    mergeModule.merge(pairs, [None] * 4, 0, 2, 4)
    assert [pair.item.label for pair in pairs] == [0, 2, 3, 1]
