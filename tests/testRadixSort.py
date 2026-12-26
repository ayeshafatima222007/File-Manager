import random
import pytest

from algorithms.radixSort import digitAt, radixSort
from tests import sortChecks
from tests.sortChecks import same


# ---------------- the rules for every sort ----------------
def testSmallLists():
    sortChecks.checkSmallLists(radixSort)


def testSortedAndReversedLists():
    sortChecks.checkSortedAndReversed(radixSort)


def testListIsNotChanged():
    sortChecks.checkListIsNotChanged(radixSort)


def testKeyIsCalledOncePerItem():
    sortChecks.checkKeyIsCalledOncePerItem(radixSort)


def testKeyIsCalledBeforeSorting():
    sortChecks.checkKeyIsCalledBeforeSorting(radixSort, [5, 2, 9, 2])


# ---------------- generated lists ----------------
def testGeneratedNumbersMatchSorted():
    sortChecks.checkGeneratedNumbers(radixSort)


def testAllItemsAreKept():
    sortChecks.checkGeneratedItemsAreAllKept(radixSort)


def testStable():
    sortChecks.checkStable(radixSort)


# ---------------- which numbers ----------------
def testNegativeNumbersAndZero():
    assert radixSort([3, -1, 0, -500, 256, -256], same) == [-500, -256, -1, 0, 3, 256]
    assert radixSort([-3, -1, -2], same) == [-3, -2, -1]
    assert radixSort([0, 0], same) == [0, 0]


def testNumbersAroundADigitBorder():
    numbers = [65536, 255, 257, 65535, 256, 1, 0, 65537]
    assert radixSort(numbers, same) == [0, 1, 255, 256, 257, 65535, 65536, 65537]


def testNumbersBiggerThan32Bits():
    numbers = [2 ** 40, 2 ** 32, 2 ** 32 - 1, 5, 2 ** 100, -2 ** 70, 2 ** 40 + 1]
    assert radixSort(numbers, same) == [-2 ** 70, 5, 2 ** 32 - 1, 2 ** 32, 2 ** 40, 2 ** 40 + 1, 2 ** 100]


def testGeneratedBigNumbersMatchSorted():
    rng = random.Random(9)
    for i in range(100):
        numbers = [rng.randint(-2 ** 80, 2 ** 80) for _ in range(i % 50)]
        assert radixSort(numbers, same) == sorted(numbers)


def testFileDatesAsWholeNumbers():
    # -86400.5 is a date before 1970
    dates = [1700000000.75, -86400.5, 0.0, 1600000000.25]
    assert radixSort(dates, lambda date: int(date)) == [-86400.5, 0.0, 1600000000.25, 1700000000.75]


@pytest.mark.parametrize("bad", [1.0, 2.5, "3", None, True, False])
def testKeyThatIsNotAWholeNumberRaises(bad):
    with pytest.raises(TypeError):
        radixSort([bad], same)
    with pytest.raises(TypeError):
        radixSort([1, 2, bad], same)


def testDigitAt():
    number = 7 * 65536 + 5 * 256 + 3
    assert digitAt(number, 1) == 3
    assert digitAt(number, 256) == 5
    assert digitAt(number, 65536) == 7
    assert digitAt(number, 65536 * 256) == 0
