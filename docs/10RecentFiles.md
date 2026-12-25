# Feature 4: Recent files (`core/lruCache.py`, `features/recentFiles.py`)

## In one sentence
A small side panel for getting back quickly to files you opened in the app. The newest is first, and when the panel is full the one used longest ago drops off. Only the entry disappears. The file is safe.

## LRU = least recently used
With a limit of 3:
| Action | The panel now | What happened |
|---|---|---|
| Open A, then B, then C | C, B, A | newest in front |
| Open A again | A, C, B | A moved to the front |
| Open D | D, A, C | the panel was full, so B (used longest ago) dropped off |

A test (`testTheExampleFromTheProjectDocument`) runs exactly this table.

## Two structures, one job each
```
hash map  (key -> node in the list)        doubly linked list (newest -> oldest)
 "A" ---------------------------------+     head                          tail
 "B" ------------------------------+  |      [C] <-> [B] <-> [A]
 "C" ---------------------------+  |  +----------------------------^
                                |  +-------------------^
                                +----------^
```
- The **linked list** keeps the order. Newest at the head, oldest at the tail.
- The **hash map** finds any entry at once, so we never walk the list.

| Operation | What it does | Speed |
|---|---|---|
| `access(key, value)` | already there: `moveToFront`. New: `addFront`, and if the cache is over its limit, drop the tail | O(1) |
| `get(key)` | return the value and move it to the front (counts as a use) | O(1) |
| `peek(key)` | return the value, no change of order | O(1) |
| `remove(key)` | take an entry out of the middle, using the node from the hash map | O(1) |
| `evictLeastRecent()` | drop the tail | O(1) |
| `getAll()` / `keys()` | newest first | O(n) |

This is why the linked list must be doubly linked and the map must hold the node: `remove` and `moveToFront` need the node's neighbours without any searching. Without the hash map, finding the entry would cost O(n).

## The feature on top (`recentFiles.py`)
| Function | What it does |
|---|---|
| `openFile(state, node, opener)` | opens the file with `opener` (the window passes the real "open with the default program"), then puts it at the front. Folders are ignored. If opening fails, nothing is added |
| `getRecentFiles(state)` | the panel, newest first |
| `evictLeastRecent(state)` | drop the oldest entry |
| `removeFromRecent(state, node)` | take one file out |

The cache lives in `state.recent`. The default limit is 10 (`AppState(recentLimit=10)`).

## Why the key is `id(node)`
The panel must survive a rename or a move. If we keyed by the file's path, the key would go stale. `id(node)` is a number that stays the same for the life of the node, so a renamed or moved file keeps its place and the panel simply shows its new path. Two files with the same name in different folders are also two different entries.

## Keeping it right after changes
| Change | What happens |
|---|---|
| A file is deleted (`onRemoved`) | it leaves the panel. Deleting a folder removes all its files from the panel |
| Renamed or moved | the entry stays in place and shows the new name or path |
| Rescan (`state.rescan()`) | the whole tree is new, so each file is found again by its path (`findByPath`) and the order is kept. Files that no longer exist are dropped |

Use `state.rescan()` (not `explorer.rescan()`) for the Rescan button, so the search indexes and the panel are rebuilt too.

## Viva questions
- *Why an LRU cache for ten files?* With ten files the speed gain is tiny. The design stays O(1) even with thousands, and it keeps the code simple.
- *Why a linked list and a hash map together?* The list keeps the order and the map finds the entry at once. Either alone would make some operation O(n).
- *Why doubly linked?* To remove or move an entry from the middle in O(1) we need its previous neighbour.
- *What does "evict" delete?* Only the entry in the panel, never the file.
- *Why key by `id(node)` and not by name?* Names are not unique, and paths change when a file is renamed or moved. `id` does not change.
- *What happens when a recent file is deleted?* The delete hook removes it from the panel.
