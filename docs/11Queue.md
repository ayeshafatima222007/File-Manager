# Queue (`core/queue.py`)

## In one sentence
A line at a shop: the first one to join is the first one served (FIFO).

## How it works
It is our doubly linked list, used in only two places: join at the tail, leave from the head.

```
        front                back
        head                 tail
enqueue A, B, C:   [A] <-> [B] <-> [C]
dequeue -> A:      [B] <-> [C]
enqueue D:         [B] <-> [C] <-> [D]
```

- **enqueue:** the old tail's `next` points to the new node, the new node's `prev` points back, and `tail` moves to the new node.
- **dequeue:** `head` moves to the second node, and that node's `prev` becomes `None`.
- **Edge cases:** the first item in is both head and tail. When the last item leaves, both become `None`.

## Operations
| Operation | Speed | What it does |
|---|---|---|
| enqueue | O(1) | add at the back |
| dequeue | O(1) | remove and return the front |
| peek | O(1) | look at the front, do not remove |
| isEmpty / size / clear | O(1) | |
| toList | O(n) | copy of the items, front to back |

Dequeue and peek on an empty queue raise an error, so the caller must check `isEmpty()` first.

## Queue compared with stack
| | Queue | Stack |
|---|---|---|
| Order | first in, first out | last in, first out |
| Add | at the back | on top |
| Remove | from the front | from the top |
| Ends used | two | one |
| Put in 1, 2, 3, take all out | 1, 2, 3 | 3, 2, 1 |
| Built on | doubly linked list | Python list |

## Where we use it
Both are in `algorithms/graphAlgorithms.py`, for Feature 7 (dependency check).
- **BFS:** the files waiting to be visited, when `findLoops` looks for the files of a loop. The question "what breaks if I delete this?" uses Dijkstra with a min-heap instead
- **Kahn's topological sort:** the files that are ready to be handled next.

## Viva questions
- *Why not a Python list with `pop(0)`?* When the first item leaves, every other item moves one place left: O(n) for each dequeue. Emptying n items that way is O(n^2). Ours is O(1) for each, so O(n) in total.
- *Then why can the stack use a Python list?* It only touches the end of the list, so nothing has to move.
- *Why a linked list?* We work at both ends, and it has a pointer to each. Only a few pointers change, however long the queue is.
- *Why reuse our own list and not write new nodes?* It already has `addBack` and `removeFront` in O(1), with the edge cases tested. Less code means fewer places for bugs.
- *Does a queue need a doubly linked list?* No. A singly linked list with head and tail is enough, because we never remove from the middle. We use the doubly linked one because we already have it. The cost is one extra pointer per node.
- *Why does BFS need a queue and not a stack?* BFS visits level by level: first the files that use X directly, then the files that use those. A queue finishes the older, nearer level first. A stack takes the newest file first and goes deep, which is DFS.
- *Would a stack find different files?* No, it reaches the same files, but not nearest first. The queue is what gives the level order.
- *Can `None` be stored?* Yes. We check `size` to see if the queue is empty, not the value.
