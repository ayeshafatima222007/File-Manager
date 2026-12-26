# Handover: Ayesha to Uswa

Smart File Manager, DSA project for Mam Tazeem. Written by Ayesha (2025-CS-341) for Uswa Nawaz (2025-CS-312).

Status when this was written: **195 tests pass, 1 skipped** (the symlink test, because Windows will not create symlinks on this account). Features 1 to 4 work on the backend. The PyQt window is **not built yet**.

---

## 1. Start here (15 minutes)

1. Open `docs/visualGuide.html` in a browser. Step through every topic. It shows each structure moving.
2. Read the viva note for each structure in `docs/` (`01Stack.md` to `10RecentFiles.md`).
3. Run the tests:
   ```
   python -m pytest -q
   ```
4. Read Section 3 below (the interfaces you will call).

Test only on `sample_folder/`. Never point the app at real files.

---

## 2. Rules you must keep

- Core logic (`core/`, `algorithms/`, `features/`) must **not** use `dict`, `set`, `deque`, `heapq`, `sorted()` or `list.sort()`. Use our `HashMap`, `Heap`, `Stack`, `DoublyLinkedList` and our own sorts. Plain `list` with `append()` is fine.
- `os`, `shutil`, `json`, `hashlib` and `time` are allowed only in `services/` and `ui/`.
- Naming: camelCase for functions, methods, attributes and file names. PascalCase for classes. No leading underscore. `head`, `tail` and `size` are attributes, not methods.
- One-line comments use `#`, not triple quotes.
- Every test file is named `test*.py`, with camelCase test names.
- **Every change to the tree must be followed by its hook** (Section 4). If you forget, search and the recent panel show files that are gone.

---

## 3. What is built (interfaces you can call)

### Structures (`core/`)
| Class | Main methods |
|---|---|
| `Stack` | `push`, `pop`, `peek`, `isEmpty`, `clear`, `size` |
| `DoublyLinkedList` | `addFront`, `addBack`, `removeNode`, `removeFront`, `removeBack`, `moveToFront`, `toList`, `head`, `tail`, `size` |
| `HashMap` | `put`, `get(key, default)`, `contains`, `remove`, `keys`, `values`, `items`, `size` (keys: str or int only) |
| `TreeNode` | `name`, `isFolder`, `size`, `modified`, `parent`, `children`, `addChild`, `removeChild`, `findChild`, `path()` |
| `AVLTree` | `insert(key, value)`, `find`, `remove(key, value)`, `prefixSearch`, `keys`, `isValid` |
| `Heap(higherPriority)` | `push`, `peek`, `pop`, `replaceTop`, `toList`, `size` (comparator makes it min-heap, max-heap or priority queue) |
| `LRUCache(capacity)` | `access(key, value)`, `get`, `peek`, `remove`, `evictLeastRecent`, `getAll`, `size` |

### Algorithms (`algorithms/`)
`calculateFolderSize`, `collectFiles`, `collectNodes`, `findByPath`, `countNodes`, `extensionOf`, `normalizeExtension`.

### Services (`services/`)
- `fileSystem.py`: `scanFolder(path)` returns `(root, skipped)`; `openInSystem(path)` opens a file with the default program.
- `fileHash.py`: `partialHash`, `fullHash` (SHA-256).
- `appState.py`: `AppState` holds `explorer`, `nameIndex` (AVL), `extMap` (hash map), `recent` (LRU). Use `state.scan(path)` and `state.rescan()`. **Rescan must call `state.rescan()`, not `explorer.rescan()`**, or the search indexes go stale.

### Features (`features/`)
- Explorer: `Explorer.openFolder`, `goBack`, `goForward`, `displayTree`, `formatSize`.
- Search: `searchByPrefix`, `searchByType`, `searchByPrefixAndType`, `searchContains`, `formatResults`.
- Space and duplicates: `findLargestFiles(state, k)`, `findDuplicates(state, partialHasher, fullHasher)`, `orderByWaste`, `showRecoverableSpace`.
- Recent files: `openFile(state, node, opener)`, `getRecentFiles`, `removeFromRecent`.

---

## 4. The sync hooks (most important rule)

After you change the tree, call exactly one of these on `AppState`:

| You did | Call |
|---|---|
| created a file or folder | `state.onAdded(node)` |
| deleted one | `state.onRemoved(node)` |
| renamed one | `state.onRenamed(node, oldName)` |
| moved one | `state.onMoved(node, oldParent)` |

The hook updates the AVL tree, the hash map, the recent panel and the folder sizes. Your Feature 5 (delete, move, undo) must call them. Undo of a delete calls `onAdded`.

---

## 5. Your work (Uswa), in order

**Day 2 afternoon**
1. `core/queue.py` (the course's queue). Write `tests/testQueue.py` first or alongside.
2. Feature 5: file operations (delete to bin, rename, move), bin, undo, JSON storage, and the Remove button in Feature 3. Uses `shutil` and `json` in `services/` only. Call the hooks.
3. Sorting: merge sort (main), radix sort (sizes and dates), quick sort and the simple sorts (comparison screen only), each with tests.

**Day 3 morning**
4. Feature 6: preview, organize by type and date, comparison screen.
5. Graph and Feature 7: links between files (adjacency lists both directions), BFS for affected files, Kahn's topological sort for loops and a safe delete order, BFS to find the files of each loop, warning dialog.

**Day 3 midday**
6. Feature 8, the Advisor: score, max-heap (our `Heap`), greedy loop, review screen. It must always keep one copy of each duplicate group.

**Day 3 afternoon (both):** run the demo twice and practise the viva.

Cut order if you fall behind: `docs/finalPlan.md`, Section 9. Never cut Feature 5 undo or the dependency warning.

---

## 6. Still open on Ayesha's side

- The PyQt6 window (scan off the main thread, Back, Forward, Rescan, search box with type filter, recent panel using `openInSystem`). It is low priority, and it will be added before or in parallel with your later features only if we agree on who edits `ui/`.
- Pushing to GitHub and tagging `handover-v1`.
- Open questions for Mam Tazeem: collision method taught (we assume chaining), AI-use policy, deadline.

---

## 7. Working together without merge conflicts

- Ayesha does not edit your files after the handover. She reads them each evening and asks questions.
- You may add tests in new files for your own features only after the `handover-v1` tag exists.
- If you need a change in one of Ayesha's files, write it down and ask. Do not edit it silently.
- Commit small and often. Pull before you start each session.

---

## 8. Explain-back checklist (Uswa ticks when she can explain it without looking)

- [ ] Stack and Back/Forward
- [ ] Doubly linked list: why `removeNode` is O(1)
- [ ] Hash map: hash, bucket, collision, resize at 0.75
- [ ] Tree: post-order for sizes, pre-order for files
- [ ] AVL: balance factor, the four rotations, prefix search
- [ ] Heap: parent `(i-1)//2`, top-k in O(n log k)
- [ ] Duplicates: size, then first 64 KB, then whole file
- [ ] LRU cache: list plus map
- [ ] The four hooks and why they exist
