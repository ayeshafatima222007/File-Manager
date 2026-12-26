# Feature 6: the sort comparison. It runs all six sorts on the same list and shows the times.

from algorithms.mergeSort import mergeSort
from algorithms.quickSort import quickSort
from algorithms.radixSort import radixSort
from algorithms.simpleSorts import bubbleSort, insertionSort, selectionSort
from services.fileSystem import preciseTime

# With more numbers the O(n^2) sorts would freeze the window
mostNumbers = 5000

# Name, function and complexity. Merge sort is first: the others are checked against it
allSorts = [
    ("Merge sort", mergeSort, "O(n log n)"),
    ("Radix sort", radixSort, "O(d * n)"),
    ("Quick sort", quickSort, "O(n log n) average, O(n^2) worst"),
    ("Insertion sort", insertionSort, "O(n^2), O(n) if already sorted"),
    ("Bubble sort", bubbleSort, "O(n^2), O(n) if already sorted"),
    ("Selection sort", selectionSort, "O(n^2)"),
]


class SortResult:
    def __init__(self, name, seconds, complexity, sameOrder):
        self.name = name
        self.seconds = seconds
        self.complexity = complexity     # text, like "O(n log n)"
        self.sameOrder = sameOrder       # True if the answer is the same as from merge sort


# ---------------- the numbers ----------------
def makeNumbers(count, order):
    # count whole numbers that look like file sizes, from 0 to about 33 million bytes.
    # order is "random", "sorted" or "reversed". The same call always gives the same list.
    # O(n) for random, O(n log n) for the others
    if order != "random" and order != "sorted" and order != "reversed":
        raise ValueError("unknown order: " + str(order))
    numbers = randomNumbers(count)
    if order == "random":
        return numbers
    numbers = mergeSort(numbers, sameNumber)
    if order == "sorted":
        return numbers
    backwards = []
    for i in range(len(numbers) - 1, -1, -1):
        backwards.append(numbers[i])
    return backwards


def randomNumbers(count):
    # Linear congruential generator: each value is worked out from the one before it.
    # The numbers look random, but they are the same every time
    numbers = []
    value = 1
    for i in range(count):
        value = (value * 1103515245 + 12345) % 2147483648    # 2147483648 is 2^31
        numbers.append(value // 64)      # the lowest bits repeat quickly, so we drop them
    return numbers


# ---------------- the comparison ----------------
def sameNumber(number):
    # The key for a list of plain numbers: the number itself
    return number


def secondsOf(result):
    return result.seconds


def compareSortPerformance(numbers):
    # Time all six sorts on the same list. Returns a list of SortResult, fastest first.
    # O(n^2), because of the simple sorts
    if len(numbers) > mostNumbers:
        raise ValueError("at most " + str(mostNumbers) + " numbers can be compared")
    results = []
    expected = None
    for name, sort, complexity in allSorts:
        start = preciseTime()
        answer = sort(numbers, sameNumber)
        seconds = preciseTime() - start
        if expected is None:
            expected = answer            # the answer of merge sort, which runs first
        results.append(SortResult(name, seconds, complexity, answer == expected))
    return mergeSort(results, secondsOf)


# ---------------- showing ----------------
def formatSortResults(results):
    # Lines of text for the window: one per sort, in the order of the list
    lines = []
    for result in results:
        time = format(result.seconds * 1000, ".2f") + " ms"
        order = "same order" if result.sameOrder else "DIFFERENT ORDER"
        lines.append(result.name + "   " + time + "   " + result.complexity + "   " + order)
    if len(lines) == 0:
        lines.append("Nothing to compare.")
    return lines
