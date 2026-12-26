# Shared by all six sorts. A pair is one item together with its key, the value we sort by.
# The sorts move the pairs, never the items in the list of the caller. So that list does
# not change, and key is called only once for each item, even if it is slow.


class SortPair:
    def __init__(self, key, item):
        self.key = key
        self.item = item


def makePairs(items, key):
    # One pair for every item, in the same order. O(n)
    pairs = []
    for item in items:
        pairs.append(SortPair(key(item), item))
    return pairs


def itemsOf(pairs):
    # The items again, in the order of the pairs. O(n)
    items = []
    for pair in pairs:
        items.append(pair.item)
    return items


def swap(pairs, i, j):
    temp = pairs[i]
    pairs[i] = pairs[j]
    pairs[j] = temp
