# Three simple sorts. They are slow on long lists, O(n^2), so the app only uses them on the
# screen that compares the sorts. Extra space: O(n) for the pairs, the sorting needs O(1).

from algorithms.sortPairs import itemsOf, makePairs, swap


def bubbleSort(items, key):
    # Swap neighbours that are in the wrong order. After each pass the biggest one left is
    # at the end. Stable: equal neighbours are never swapped.
    # Best case O(n), if already sorted. Average and worst case O(n^2)
    pairs = makePairs(items, key)
    for end in range(len(pairs) - 1, 0, -1):             # the last position not finished yet
        swapped = False
        for i in range(end):
            if pairs[i].key > pairs[i + 1].key:
                swap(pairs, i, i + 1)
                swapped = True
        if not swapped:
            break                                        # no swap, so everything is sorted
    return itemsOf(pairs)


def insertionSort(items, key):
    # The front part is always sorted. Take the next item and put it in its place there.
    # Stable: an item never moves in front of an equal one.
    # Best case O(n), if already sorted. Average and worst case O(n^2)
    pairs = makePairs(items, key)
    for i in range(1, len(pairs)):
        current = pairs[i]
        gap = i
        while gap > 0 and pairs[gap - 1].key > current.key:
            pairs[gap] = pairs[gap - 1]                  # move the bigger one to the right
            gap -= 1
        pairs[gap] = current
    return itemsOf(pairs)


def selectionSort(items, key):
    # Find the smallest item that is left and swap it to the front of the unsorted part.
    # Not stable: the swap can carry an item past an equal one.
    # Best, average and worst case O(n^2): it always looks at everything that is left
    pairs = makePairs(items, key)
    for start in range(len(pairs) - 1):
        smallest = start
        for i in range(start + 1, len(pairs)):
            if pairs[i].key < pairs[smallest].key:
                smallest = i
        swap(pairs, start, smallest)
    return itemsOf(pairs)
