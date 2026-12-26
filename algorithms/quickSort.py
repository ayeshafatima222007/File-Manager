# Quick sort: choose one item as the pivot. Put the smaller items before it and the bigger
# items after it. Then do the same with the smaller part and with the bigger part.
# Not stable: the swaps can change the order of items with equal keys.
#   best case: O(n log n), or O(n) if all keys are equal
#   average case: O(n log n)
#   worst case: O(n^2), when the pivot is the smallest or the biggest key every time
#   extra space: O(n) for the pairs, and O(log n) for the recursion

from algorithms.sortPairs import itemsOf, makePairs, swap


def quickSort(items, key):
    # A new list in ascending order of key(item)
    pairs = makePairs(items, key)
    sortPart(pairs, 0, len(pairs) - 1)
    return itemsOf(pairs)


def sortPart(pairs, start, end):
    # Sort the positions from start to end, with end itself.
    # Recursion only for the shorter part, and the loop goes on with the longer part.
    # The shorter part is at most half as long, so the recursion is at most log2(n) deep
    while start < end:
        firstEqual, lastEqual = partition(pairs, start, end)
        if firstEqual - start < end - lastEqual:
            sortPart(pairs, start, firstEqual - 1)       # the left part is shorter
            start = lastEqual + 1
        else:
            sortPart(pairs, lastEqual + 1, end)          # the right part is shorter
            end = firstEqual - 1


def partition(pairs, start, end):
    # Three parts: smaller than the pivot, equal to it, bigger than it. O(end - start)
    # Returns the first and the last position of the equal part, which is then finished.
    #
    #   start ... | firstEqual ... | i ...           | lastEqual + 1 ... end
    #   smaller   | equal          | not looked at   | bigger
    pivot = pairs[(start + end) // 2].key
    firstEqual = start
    lastEqual = end
    i = start
    while i <= lastEqual:
        if pairs[i].key < pivot:
            swap(pairs, i, firstEqual)
            firstEqual += 1
            i += 1
        elif pairs[i].key > pivot:
            swap(pairs, i, lastEqual)
            lastEqual -= 1                   # i stays: the item that came here is new
        else:
            i += 1
    return firstEqual, lastEqual
