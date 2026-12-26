# Radix sort: for whole numbers only. Sort by the lowest digit, then by the next digit, and
# so on. It never compares two items. Our digits are in base 256, so one digit is one byte.
# Stable: items with equal keys keep the order they had.
#   best, average and worst case: O(d * n), for d digits in the biggest number
#   extra space: O(n)
# Why: there is one counting sort for each digit, and each one costs O(n + 256).
# d comes from the distance between the smallest and the biggest key.

from algorithms.sortPairs import itemsOf, makePairs

base = 256


def radixSort(items, key):
    # A new list in ascending order of key(item). TypeError if a key is not a whole number.
    # File dates are decimals, so use int(node.modified) as the key
    pairs = makePairs(items, key)
    for pair in pairs:
        checkWholeNumber(pair.key)
    if len(pairs) == 0:
        return []
    biggest = moveToZero(pairs)
    place = 1                                # 1, then 256, then 256 * 256 ...
    while biggest // place > 0:              # stop when no number has a digit at this place
        pairs = sortByDigit(pairs, place)
        place = place * base
    return itemsOf(pairs)


def checkWholeNumber(value):
    # Python counts True and False as whole numbers, but we do not
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("radix sort needs whole numbers, not " + repr(value))


def moveToZero(pairs):
    # Subtract the smallest key from all keys. The order stays the same, and no key is
    # negative any more. Returns the biggest new key. O(n)
    smallest = pairs[0].key
    biggest = pairs[0].key
    for pair in pairs:
        if pair.key < smallest:
            smallest = pair.key
        if pair.key > biggest:
            biggest = pair.key
    for pair in pairs:
        pair.key = pair.key - smallest
    return biggest - smallest


def digitAt(number, place):
    # The digit of number at this place. In base 10, digitAt(472, 10) would be 7
    return (number // place) % base


def sortByDigit(pairs, place):
    # Counting sort by one digit. Returns a new list. Stable. O(n + 256)
    counts = [0] * base
    for pair in pairs:                       # 1. how many numbers have each digit
        counts[digitAt(pair.key, place)] += 1

    nextPlace = [0] * base                   # 2. where the first number with each digit goes:
    for digit in range(1, base):             #    after all numbers with a smaller digit
        nextPlace[digit] = nextPlace[digit - 1] + counts[digit - 1]

    result = [None] * len(pairs)
    for pair in pairs:                       # 3. from front to back, which makes it stable
        digit = digitAt(pair.key, place)
        result[nextPlace[digit]] = pair
        nextPlace[digit] += 1
    return result
