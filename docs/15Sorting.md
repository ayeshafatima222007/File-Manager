# Sorting (`algorithms/` and `features/organizer.py`)

## In one sentence
Six ways to put a list in ascending order: **merge sort** is our main sort, **radix sort** is for sizes and dates, and the other four are there to compare the speed.

## The rules for all six
```python
mergeSort(files, lambda node: node.name.lower())      # by name
radixSort(files, lambda node: node.size)              # by size
radixSort(files, lambda node: int(node.modified))     # by date: radix needs whole numbers
```
- `key` gives the value to sort by. The result is a new list, and the old list never changes.
- `algorithms/sortPairs.py` first makes one **pair** (key, item) for each item. So `key` is called once per item, and the sorts move the pairs.

| Sort | Best | Average | Worst | Extra space | Stable |
|---|---|---|---|---|---|
| Merge | O(n log n) | O(n log n) | O(n log n) | O(n) | yes |
| Radix | O(d * n) | O(d * n) | O(d * n) | O(n) | yes |
| Quick | O(n log n), or O(n) if all keys are equal | O(n log n) | O(n^2) | O(log n) for the recursion | no |
| Bubble | O(n) | O(n^2) | O(n^2) | O(1) | yes |
| Insertion | O(n) | O(n^2) | O(n^2) | O(1) | yes |
| Selection | O(n^2) | O(n^2) | O(n^2) | O(1) | no |

`d` is the number of digits. The pairs need O(n) more space in all six.

## Merge sort
Split the list in the middle, sort each half, then merge the two sorted halves.
```
        5 2 9 2
       /       \
     5 2       9 2          split
     / \       / \
    5   2     9   2         one item is always sorted
     \ /       \ /
     2 5       2 9          merge: take the smaller front item each time
       \       /
        2 2 5 9
```
**Why O(n log n):** halving gives about log2(n) levels, and merging one level costs O(n). The order of the list does not matter.

## Radix sort
Sort by the lowest digit, then by the next digit, and so on. It never compares two items.
```
start:             170  45  75  90   2  24
by ones:           170  90   2  24  45  75
by tens:             2  24  45 170  75  90       170 stays before 75: both have the digit 7
by hundreds:         2  24  45  75  90 170
```
Each step must be stable, or it would destroy the work of the step before. The example uses base 10. Our code uses **base 256**, so one digit is one byte.

One step is a **counting sort**: count how many numbers have each digit, work out where each digit starts, then put the numbers there from front to back.
```
digits 2 0 2 1  ->  counts: 0:1  1:1  2:2  ->  starts: 0 at 0, 1 at 1, 2 at 2  ->  0 1 2 2
```
**Negative numbers:** we first subtract the smallest key from all keys. `-3, 0, 5` becomes `0, 3, 8`. The order is the same.

**Why O(d * n):** there are d counting sorts, and each costs O(n + 256).

## Quick sort
Choose the middle item as the pivot, make three parts (smaller, equal, bigger), and sort the smaller and the bigger part the same way.
```
5 1 9 4 7 4 2      pivot = 4, the middle item
2 1 | 4 4 | 7 9 5  the equal part is finished, so many equal keys are not slow
1 2 | 4 4 | 5 7 9
```
**Why O(n log n) on average:** one partition costs O(n), and the parts are usually balanced enough for about log n levels.

**Why O(n^2) in the worst case:** if the pivot is always the smallest or the biggest key, each step finishes only one item: n + (n - 1) + (n - 2) + ...

**Recursion:** only into the shorter part. A loop goes on with the longer part. The shorter part is at most half as long, so the recursion is at most log2(n) deep, also in the worst case.

## Bubble sort
Swap neighbours that are in the wrong order. After each pass the biggest one left is at the end.
```
5 2 9 2  ->  pass 1: 2 5 2 9  ->  pass 2: 2 2 5 9  ->  pass 3: no swap, stop
```
**Why O(n^2):** up to n - 1 passes, and each looks at up to n neighbours. On a sorted list the first pass makes no swap, so it is O(n).

## Insertion sort
The front part is always sorted. Take the next item and move it left to its place.
```
5 | 2 9 2  ->  2 5 | 9 2  ->  2 5 9 | 2  ->  2 2 5 9
```
**Why O(n^2):** each of the n items can move past all the items before it. On a sorted list nothing moves, so it is O(n).

## Selection sort
Find the smallest item that is left and swap it to the front of the unsorted part.
```
| 5 2 9 2  ->  2 | 5 9 2  ->  2 2 | 9 5  ->  2 2 5 | 9
```
**Why always O(n^2):** it must look at everything that is left to be sure which one is the smallest, also on a sorted list.

## What stable means
Items with equal keys keep the order they had. This lets us sort twice: first by name, then by type.
```
by name:             a.pdf  a.txt  b.txt  c.pdf
then by type:        a.pdf  c.pdf  a.txt  b.txt      inside each type, still by name
```
With a sort that is not stable, the names inside a type could be mixed again. Selection sort shows why: in `2a 2b 1` it swaps `2a` with `1`, and the result is `1 2b 2a`.

## The comparison
- `makeNumbers(count, order)` makes numbers that look like file sizes, in the order `"random"`, `"sorted"` or `"reversed"`. A formula works out each number from the one before it, so the list is the same every time.
- `compareSortPerformance(numbers)` runs all six on the same list and returns the results, fastest first. It checks each answer against merge sort. More than 5,000 numbers raise `ValueError`, because the O(n^2) sorts would freeze the window.
- `formatSortResults(results)` makes lines of text. The page Sort comparison does not use it: it shows the results in a table.

Real times for 2,000 numbers, in milliseconds. They are from **one run on one computer**, so another run gives other numbers.

| Sort | Random | Sorted | Reversed |
|---|---|---|---|
| Radix | 5.22 | 6.57 | 6.88 |
| Merge | 7.62 | 9.41 | 9.03 |
| Quick | 9.79 | 4.03 | 7.94 |
| Insertion | 146.11 | 0.64 | 502.66 |
| Selection | 151.32 | 173.37 | 240.75 |
| Bubble | 304.49 | 0.59 | 458.96 |

All six gave the same order every time. Bubble and insertion sort win on the sorted list only, because one pass is enough there. Small differences, such as merge against quick on the reversed list, can change from run to run.

## Viva questions
- *Why is merge sort our main sort?* It is O(n log n) for every list, it is stable, and it works with any key, such as names. Quick sort can become O(n^2) and is not stable.
- *Why is radix sort faster for sizes and dates?* They are whole numbers with few digits. In base 256, all sizes below 4 GB need at most 4 digits, so 4 steps. Merge sort needs about log2(n) levels: 11 for 2,000 files, and more for more files.
- *Why can radix sort not sort names here?* Our version works out digits with division, so it takes whole numbers only. Names are texts of different lengths, up to 255 characters, so there could be 255 steps.
- *When does quick sort become O(n^2)?* When the pivot is the smallest or the biggest key every time. With the middle item as pivot, a sorted list is fine, but a list such as `1 3 4 2 0` is bad: the pivots are 4, 3, 2 and 1.
- *Why is insertion sort fast on a sorted list?* Each item is compared once with the item before it and stays where it is. That is n - 1 comparisons, so O(n).
- *Why can a sort that only compares not be faster than O(n log n)?* n items can be in n! different orders, and the sort must find the right one. One comparison has two answers, so it can at best halve the orders that are left. That takes log2(n!) comparisons, which is about n log n. This is the limit for the average and the worst case. Radix sort gets around it because it does not compare.
