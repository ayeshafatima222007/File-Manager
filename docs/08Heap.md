# Heap (`core/heap.py`)

## In one sentence
A pile that always keeps the most important item on top. With a smallest-first rule it is a **min-heap**, with a biggest-first rule it is a **max-heap**, and used to pull the best item out again and again it is a **priority queue**.

## One class, any rule
We give the heap a rule: `higherPriority(a, b)` is True if `a` belongs above `b`.
```python
minHeap = Heap(lambda a, b: a < b)             # smallest on top
maxHeap = Heap(lambda a, b: a > b)             # biggest on top
byScore = Heap(lambda a, b: a.score > b.score) # biggest score on top
```
So Feature 3 (min-heap of sizes) and Feature 8 (max-heap of scores) share one class.

## How it is stored: a list, read as a tree
```
index:   0   1   2   3   4   5
item:    1   3   2   7   4   5

            1            parent of i  = (i - 1) // 2
           / \           left child   = 2 * i + 1
          3   2          right child  = 2 * i + 2
         / \  /
        7  4 5
```
The tree is always full except possibly the last row, so a plain list holds it with no gaps. The **heap rule:** no child is more important than its parent.

## Push (insert): sift up, O(log n)
Put the new item at the end, then swap it with its parent while it is more important.
```
push 0 into the min-heap above:
 add at the end            0 is smaller than its parent 2 -> swap
        1                          1
       / \                        / \
      3   2                      3   0         0 is smaller than 1 -> swap
     / \  / \                   / \  / \
    7  4 5   0                 7  4 5   2
                                   (then 0 is the root)
```

## Pop (delete the top): sift down, O(log n)
1. Save the top. It is the answer.
2. Take the **last** item and put it at the top. The tree is still full.
3. Swap it with its more important child while a child beats it.

Each step goes one level down, and the height is about log2(n), so it is O(log n).

## Costs
| Operation | Speed |
|---|---|
| peek | O(1) |
| push | O(log n) |
| pop | O(log n) |
| replaceTop (pop then push in one go) | O(log n) |

## Finding the biggest k files (Feature 3)
A **min-heap of size k** keeps the k biggest so far. Its top is the smallest of them, so it is the next one to throw out.
```
sizes 5, 9, 2, 7, 1  with k = 3
 5, 9, 2 fit -> heap holds {2, 5, 9}   top = 2
 7 > 2 -> replaceTop(7)  -> {5, 7, 9}
 1 < 5 -> ignore
 answer 9, 7, 5
```
Each file costs at most O(log k), so the total is O(n log k), and we never sort the whole list. A test in `testHeap.py` runs exactly this example.

## The Advisor (Feature 8)
A **max-heap by score**: pop the best candidate again and again until the target size is reached. No re-sorting is needed after each pick.

## Notes
- `pop` and `peek` on an empty heap raise `IndexError`. Check `isEmpty()` first.
- The heap is not sorted. Only the top is guaranteed. `toList()` shows the heap order.
- Equal items can come out in any order.
- `size` is an attribute: `h.size`, not `h.size()`.

## Viva questions
- *Why a min-heap to find the largest files?* The smallest of the k we keep is the one to throw out next. A min-heap has it on top, ready to compare.
- *Why is the cost O(n log k) and not O(n log n)?* The heap never holds more than k items, so each push or replace costs log k.
- *How do you store a tree in a list?* A full tree has no gaps, so the parent of i is (i - 1) // 2 and the children are 2i + 1 and 2i + 2.
- *Why take the last item to the top on a pop?* It keeps the tree full, so the list stays gap-free. Then one sift down fixes the order.
- *How is a heap different from a sorted list?* A sorted list costs O(n) to insert. A heap gives the top in O(1) and inserts in O(log n), but it does not keep everything in order.
