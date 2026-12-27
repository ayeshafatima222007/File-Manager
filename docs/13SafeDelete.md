# Feature 5: Safe delete, the bin (`features/safeDelete.py`)

## In one sentence
A deleted file is moved to our own bin with a record of where it came from, so it can be put back, and a crash at any moment never loses it.

## Two structures, one job each
```
hash map  (ID -> node in the list)        doubly linked list (oldest -> newest)
  1 ----------------------------------+     head                        tail
  2 -------------------------------+  |      [1] <-> [2] <-> [3]
  3 ----------------------------+  |  +-------^       ^       ^
                                |  +------------------+       |
                                +----------------------------+
```
- The **linked list** keeps the order. A new item goes to the tail, so the oldest is always the head.
- The **hash map** finds any item by its ID, so we never walk the list.

This is the LRU cache of Feature 4 turned around: there the newest is at the head, and using an entry moves it. In the bin nothing moves.

| Operation | What it does | Speed |
|---|---|---|
| `add(item)` | put it at the tail, and its node in the map | O(1) |
| `get(binId)` / `contains(binId)` | ask the map | O(1) |
| `remove(binId)` | the map gives the node, the list cuts it out, also from the middle | O(1) |
| `oldest()` | the head | O(1) |
| `isFull()` / `isEmpty()` | compare `size` | O(1) |
| `getAll()` | from tail to head, newest first | O(n) |

## The feature on top
| Function | What it does |
|---|---|
| `loadBin(state)` | read the saved bin once and repair it. Returns messages for the user |
| `moveToBin(state, node)` | delete a file or a folder safely |
| `restoreFile(state, binId)` | put it back. Returns the path |
| `itemsToRemoveFor(state, count)` | which old items must leave before `count` new ones fit |
| `removeOldest(state)` | delete the oldest item forever, after the user confirmed |
| `emptyBin(state)` | delete everything forever. Returns `(freedBytes, problems)` |
| `getBinItems(state)` / `formatBin(state)` | the items, or lines of text, newest first |

Saving the list is O(n) each time, because the whole file `bin.json` is written again. The limit is 50 items (`AppState(binLimit=50)`).

## Delete and restore, and a crash after each step
| Delete | A crash right after it | What `loadBin` does |
|---|---|---|
| 1. add the record and save it | the file is still in its own place | drops the record, because it has no file |
| 2. move the file to the bin | the file is in the bin with a record | keeps it. It can be restored |
| 3. update the tree and the indexes | the same | the same. The tree is read again by the scan |

| Restore | A crash right after it | What `loadBin` does |
|---|---|---|
| 1. make missing folders, move the file back | the file is in its own place | drops the record, because it has no file |
| 2. remove the record and save | the same | nothing to repair |
| 3. update the tree and the indexes | the same | nothing to repair |

A file in the bin without a record (for example when `bin.json` was damaged) becomes an item again. Its ID and name come from its file name, `7_report.pdf`. Its original place is not known, so it cannot be restored by the app, and the message says where it is.

## Things to know
- **A full bin refuses the delete.** So the window makes room first: it asks the user and calls `removeOldest`, and only then deletes the file.
- **If the name is taken**, the file comes back as `report (1).pdf`. Nothing is overwritten.
- **If the folder is gone**, it is created again, with every missing folder above it.
- **If another folder is open**, the file comes back on the disk only, and our tree does not change.
- **On another drive a move is a copy.** After a crash during the copy, the original is still complete, and the bin can hold an incomplete copy with a record.

## Viva questions
- *Why a linked list and a hash map together?* The list keeps the order, so the oldest is found at once. The map finds any item at once. Either alone would make some operation O(n).
- *Why not a plain queue?* The oldest leaves first, like in a queue, but the user can restore any item, also from the middle. A queue only removes from the front, so we would have to search it: O(n).
- *Why doubly linked?* To cut out a node in the middle in O(1) we need the node before it.
- *Why unique IDs?* Two deleted files can both be called `report.pdf`. With the ID they are `1_report.pdf` and `2_report.pdf`, so neither overwrites the other, and the user restores the right one.
- *How is an ID never used twice, also after a restart?* `nextId` is saved with the items. When loading, we also make it higher than every ID in the records and in the file names.
- *Why is the record saved before the file moves?* A crash between the two steps leaves a record without a file, and that is easy to drop. The other way round, it would leave a file in the bin and nobody would know where it came from.
- *Why is it the other way round for restore?* The same rule: while the file is in the bin, it has a record. So the record goes only after the file is out.
- *When is space really freed?* Only when an item is deleted forever, by `emptyBin` or `removeOldest`. Moving a file to the bin frees nothing, because its bytes are still on the disk.
- *Why take the path before removing the node from the tree?* `path()` walks up through the parents. Outside the tree there is no parent, so only the name is left.
