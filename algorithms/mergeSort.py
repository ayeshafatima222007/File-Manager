# Merge sort: split the list in the middle, sort each half, then merge the two sorted halves.
# Stable: items with equal keys keep the order they had.
#   best, average and worst case: O(n log n)
#   extra space: O(n)
# Why: halving gives about log2(n) levels, and merging one whole level costs O(n).

from algorithms.sortPairs import itemsOf, makePairs


def mergeSort(items, key):
    # A new list in ascending order of key(item)
    pairs = makePairs(items, key)
    extra = [None] * len(pairs)              # one extra list, used by every merge
    sortPart(pairs, extra, 0, len(pairs))
    return itemsOf(pairs)


def sortPart(pairs, extra, start, end):
    # Sort the positions from start up to end, without end itself
    if end - start <= 1:
        return                               # no item or one item is already sorted
    middle = (start + end) // 2
    sortPart(pairs, extra, start, middle)
    sortPart(pairs, extra, middle, end)
    merge(pairs, extra, start, middle, end)


def merge(pairs, extra, start, middle, end):
    # Both halves are sorted. Take the smaller front item again and again. O(end - start)
    left = start                             # front of the left half
    right = middle                           # front of the right half
    for position in range(start, end):
        if right == end:
            takeLeft = True                  # the right half is used up
        elif left == middle:
            takeLeft = False                 # the left half is used up
        else:
            # <= and not <: if the keys are equal, the left one goes first. This makes it stable
            takeLeft = pairs[left].key <= pairs[right].key
        if takeLeft:
            extra[position] = pairs[left]
            left += 1
        else:
            extra[position] = pairs[right]
            right += 1
    for position in range(start, end):       # copy the merged part back
        pairs[position] = extra[position]
