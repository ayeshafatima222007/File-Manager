from algorithms.quickSort import partition, quickSort
from algorithms.sortPairs import makePairs
from tests import sortChecks
from tests.sortChecks import same


# ---------------- the rules for every sort ----------------
def testSmallLists():
    sortChecks.checkSmallLists(quickSort)


def testSortedAndReversedLists():
    sortChecks.checkSortedAndReversed(quickSort)


def testListIsNotChanged():
    sortChecks.checkListIsNotChanged(quickSort)


def testKeyIsCalledOncePerItem():
    sortChecks.checkKeyIsCalledOncePerItem(quickSort)


def testKeyIsCalledBeforeSorting():
    sortChecks.checkKeyIsCalledBeforeSorting(quickSort, [5, 2, 9, 2])


def testTextKeys():
    sortChecks.checkTextKeys(quickSort)


# ---------------- generated lists ----------------
def testGeneratedNumbersMatchSorted():
    sortChecks.checkGeneratedNumbers(quickSort)


def testGeneratedTextsMatchSorted():
    sortChecks.checkGeneratedTexts(quickSort)


def testAllItemsAreKept():
    sortChecks.checkGeneratedItemsAreAllKept(quickSort)


# ---------------- quick sort only ----------------
def testPartitionMakesThreeParts():
    pairs = makePairs([5, 1, 9, 4, 7, 4, 2], same)         # the pivot is the 4 in the middle
    firstEqual, lastEqual = partition(pairs, 0, 6)
    keys = [pair.key for pair in pairs]
    assert (firstEqual, lastEqual) == (2, 3)
    assert sorted(keys[:2]) == [1, 2]
    assert keys[2:4] == [4, 4]
    assert sorted(keys[4:]) == [5, 7, 9]


def testManyEqualKeys():
    assert quickSort([3] * 20000, same) == [3] * 20000


def testManySortedKeys():
    numbers = list(range(20000))
    assert quickSort(numbers, same) == numbers


def worstList(count):
    # A list where the pivot is the biggest key every time. partition keeps the order of
    # the smaller items, so we know which position is in the middle the next time
    numbers = [0] * count
    positions = list(range(count))
    for value in range(count - 1, -1, -1):
        middle = positions.pop((len(positions) - 1) // 2)
        numbers[middle] = value
    return numbers


def testWorstCaseDoesNotRecurseTooDeep():
    # Each step finishes only one item. With recursion into the longer part this would be
    # 2,000 calls deep, and Python stops at about 1,000
    assert worstList(5) == [1, 3, 4, 2, 0]
    assert quickSort(worstList(2000), same) == list(range(2000))
