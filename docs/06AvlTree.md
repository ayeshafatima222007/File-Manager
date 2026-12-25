# AVL tree (`core/avlTree.py`)

## In one sentence
A binary search tree that keeps itself balanced, so find, insert and delete are always O(log n). We use it as the file-name index for Feature 2 (search by the start of a name).

## Refresher: the binary search tree rule
For every node, all keys on its **left** are smaller and all keys on its **right** are bigger.
```
        m
       / \
      f   t
     / \   \
    c   h   w
```
Finding a key means going left or right at each step, so the cost is the **height** of the tree.

## Why plain BST is not enough for us
A folder scan returns names in alphabetical order. Inserting sorted keys into a plain BST makes a chain:
```
a
 \
  b
   \
    c   ...  height n, every search is O(n)
```
AVL fixes this by rotating, so the height stays about 1.44 * log2(n). For 1000 names that is about 14 levels, not 1000. The test `testSortedInsertionStaysBalanced` proves it.

## The AVL rule
For every node, `height(left) - height(right)` (the **balance factor**) must be -1, 0 or +1. If an insert or delete makes it +2 or -2, we rotate.

Each node stores its own `height`. After every change, `rebalance` recomputes the height and fixes the node if needed.

## The four cases
| Case | Looks like | Fix |
|---|---|---|
| Left-left | left child's left side is too tall | rotate right |
| Right-right | right child's right side is too tall | rotate left |
| Left-right | left child's **right** side is too tall | rotate left on the child, then rotate right |
| Right-left | right child's **left** side is too tall | rotate right on the child, then rotate left |

```
rotateRight(y):         y              x
                       / \            / \
                      x   C    ->    A   y
                     / \                / \
                    A   B              B   C
```
The order of A < x < B < y < C never changes, so it is still a valid search tree. Only the heights change.

In `rebalance`, the "bend it straight first" step is `balanceOf(child) < 0` (for the left side) or `> 0` (for the right side).

## Delete
1. **Leaf:** just remove it.
2. **One child:** the child takes its place.
3. **Two children:** copy in the **in-order successor** (the smallest key on the right), then delete that successor from the right side.

After the delete, every node on the path back to the root is rebalanced. A delete can need several rotations, one at each level, unlike insert, which needs at most one.

## One key, many values
`values` is a list on each node. Two folders can both contain `notes.txt`, so `find("notes.txt")` returns both. `remove(key, value)` removes one value, and removes the node only when its last value is gone.

## Prefix search (the reason we use it)
Keys that start with `rep` sit **side by side** in sorted order. They begin at the first key that is `>= "rep"`.
```
collect(node):
    key < prefix        -> skip this node and its whole left side, go right
    key >= prefix       -> go left (more matches may be there)
                           if key starts with prefix: keep it, go right
                           else: we are past the block, stop
```
Cost: **O(log n + k)** for k results. We do not look at the other n - k names.

## Costs
| Operation | Speed |
|---|---|
| insert, find, remove | O(log n) |
| prefixSearch | O(log n + k) |
| keys (in order) | O(n) |

## Notes
- The tree compares keys with Python's `<` on strings. The caller must **lowercase** names first, so capital letters make no difference.
- `size` counts values, not keys.
- `isValid()` checks the three AVL promises. It exists for the tests.
- Recursion depth equals the tree height, which is at most about 14 for 1000 names, so recursion is safe here.

## Viva questions
- *Why AVL and not a plain BST?* A scan gives sorted names, which turns a plain BST into a chain with O(n) search. AVL keeps the height at O(log n).
- *What is the balance factor?* Height of the left side minus the right side. It must stay in -1, 0, +1.
- *How many rotations on insert? On delete?* At most one (or one double rotation) for an insert. A delete can need one at every level up to the root.
- *Why a tree and not a hash map for search by prefix?* A hash map finds an exact key. It cannot give "everything starting with rep" without scanning every key. The tree keeps keys in order, so the matches are one block.
- *Why not a trie?* Not covered in our course. The AVL tree gives the same prefix search in O(log n + k).
- *How do you handle two files with the same name?* Each key holds a list of values.
