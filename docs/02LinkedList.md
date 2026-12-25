# Doubly linked list (`core/linkedList.py`)

## In one sentence
A chain of nodes where every node knows the one before it and the one after it, so a node can be removed from the middle without searching.

## The picture
```
head                          tail
 [A] <-> [B] <-> [C] <-> [D]
 prev=None                next=None
```
Each `Node` has `value`, `prev` and `next`. The list keeps `head`, `tail` and `size`.

## Why doubly (and not singly)?
To remove node B we must join A and C together. We need A (B.prev) and C (B.next).
A singly linked list has no `prev`, so it would have to search from the head to find A: O(n).
With `prev` we do it in O(1).

```
remove B:   A.next = C      C.prev = A      (B is now cut out)
```

## The three edge cases (where bugs hide)
1. **Removing the head:** there is no `prev`, so the head moves to `node.next`.
2. **Removing the tail:** there is no `next`, so the tail moves to `node.prev`.
3. **Adding to an empty list:** the new node is both head and tail.

`unlink`, `linkFront` and `linkBack` handle these once. Every other method reuses them.

## Operations
| Operation | Speed | Note |
|---|---|---|
| addFront, addBack | O(1) | return the node, so callers can keep it |
| removeNode(node) | O(1) | the key advantage over an array |
| removeFront, removeBack | O(1) | |
| moveToFront(node) | O(1) | unlink, then link at the front |
| toList | O(n) | walks the chain |
| find a value | O(n) | not provided: we use a hash map for that |

## Where we use it
- **LRU cache (Feature 4):** the front is the newest file, the back is the oldest. A hash map finds a node at once, `moveToFront` marks it as used, `removeBack` drops the oldest.
- **Bin (Feature 5):** the front is the oldest deleted file. A hash map from ID to node lets us restore a file from the middle in O(1).

## Viva questions
- *Why doubly linked and not singly?* Removing a node we hold needs its previous neighbour, which only a doubly linked list has in O(1).
- *Why keep a tail pointer?* So adding or removing at the end is O(1), not a walk through the whole chain.
- *Why not a Python list for the bin?* Removing from the middle shifts every item after it: O(n).
- *What is the cost of finding a value?* O(n). That is why the list is always paired with a hash map.
