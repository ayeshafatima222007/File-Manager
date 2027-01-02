# Smart File Manager: Final Instructions

Team: **Ayesha Fatima (2025-CS-341)** and **Uswa Nawaz (2025-CS-312)**
Language: Python 3, PyQt6 for the window, pytest for tests.
Time: **3 days**, one person at a time (Ayesha first, then Uswa). No parallel work, so no merge conflicts.

This document replaces the feature list in the proposal and the earlier project document. If they disagree, follow this one.

---

## 1. What we are building

A desktop app that reads a folder, shows what wastes space, warns before risky deletes, and lets you undo. The operating system is used only to read, move, rename and delete files. All searching, sorting and decision-making is done by data structures we write ourselves.

Full journey: choose a folder -> look around -> see biggest files and duplicates -> ask the Advisor "I need 500 MB" -> dependency warning -> accepted files go to the bin -> Undo brings them back, or emptying the bin frees the space.

---

## 2. Rules (both of you, and tell Claude Code at the start of every session)

1. **Allowed in core logic:** Python `list` with `append()`, `pop()`, `len()`, indexing, strings, numbers, `range`.
2. **Banned in core logic:** `dict`, `set`, `deque`, `heapq`, `sorted()`, `list.sort()`, `collections`, `bisect`. Write our own hash map, heap, queue and sorts.
3. **Allowed only in `services/` and `ui/`:** `os`, `shutil`, `json`, `hashlib`, `time`, PyQt6. Convert to our structures straight away. `hashlib` gives SHA-256 only.
4. **Style:** one-line comments use `#`, not triple quotes. Names are camelCase (`addFront`, `isEmpty`). Classes are PascalCase. File names are camelCase too (`linkedList.py`, `testHashMap.py`). `pytest.ini` makes pytest find files starting with `test`. Counters are plain attributes (`size`, `head`, `tail`), not methods. Attributes are public, with no leading underscore.
5. **Choose the algorithm with the better time complexity** whenever there are two valid options (see Section 4).
6. **Tests:** one test file per structure and per feature. Test on `sample_folder/` only, never on real files.
7. **Understanding:** for every structure, Claude writes it, then explains it. The person who owns it must explain it back before moving on. Each structure gets a short viva note in `docs/`.
8. **Git:** only `main`, one person at a time. Commit after every feature. Ayesha tags `handover-v1` at the handover. Uswa starts from that tag.
9. **Keep everything in step:** after every move, rename or delete, call `syncAfterChange` so the tree, name index, extension map and recent files all match the disk.

---

## 3. What we studied vs what we use

| Studied in class | Where we use it |
|---|---|
| Array, linked list, stack, queue | Everywhere |
| Hashing | Our own hash map (extensions, duplicates, rules, graph, bin IDs) |
| Tree, traversal, BST, **AVL** | Folder tree (post-order sizes), file-name index (AVL) |
| Heap, priority queue, deletion | Biggest files, Cleanup Advisor |
| Graph, adjacency list, BFS, DFS, Dijkstra, topological order | Dependency check |
| Merge, quick, radix, bubble, insertion, selection, bucket sorts | Auto-organize and the sort comparison screen |
| Prim, Kruskal, bipartite | **Not used.** They answer no question this project asks |

Changes from the earlier document:
- **Trie replaced by an AVL tree** (not studied).
- **Fuzzy search (edit distance) cut** (not studied, and the slowest idea).
- **Merge sort is the main sort**, and radix sort handles sizes and dates.
- **Topological order and finding loops with BFS added** to the dependency check.
- **Dijkstra added** to the dependency check, because our teacher asked for it. It shows the worst damage first.

---

## 4. Algorithm choices (the lower time complexity wins)

| Task | We use | Time | Not used because |
|---|---|---|---|
| Lookup by label | Hash map, chaining, resize at load factor 0.75 | O(1) average | List scan O(n) |
| File-name index and prefix search | **AVL tree** of lowercase names | O(log n) insert, delete, find. Prefix search O(log n + k) | Plain BST degrades to O(n) because scans return sorted names |
| Search by type | Hash map: extension -> list of files | O(1) + k results | Scanning all files O(n) |
| Folder sizes | Post-order traversal | O(n) | |
| Back / Forward, Undo | Stacks | O(1) | |
| Recent files | LRU: doubly linked list + hash map | O(1) | List scan O(n) |
| Biggest k files | Min-heap of size k | O(n log k) | Sorting all O(n log n) |
| Duplicates | Hash map by size, then hash of first 64 KB, then full SHA-256 | about O(n) | Comparing all pairs O(n²) |
| Main sort (name, any key) | **Merge sort** | O(n log n) always | Quick sort has an O(n²) worst case |
| Sort by size or date (whole numbers) | **Radix sort** | O(d·n) | Comparison sorts O(n log n) |
| Sort comparison screen | All six timed on the same list | | Bubble, insertion, selection (O(n²)) only appear here for comparison |
| Bin | Doubly linked list + hash map (acts as a queue with O(1) removal from the middle) | O(1) | |
| Dependency graph | Adjacency list in both directions (uses / used by), stored with our hash map | O(V + E) space | Matrix O(V²) |
| What breaks if I delete X, the worst first | Dijkstra on the "used by" direction, with our min-heap | O((V + E) log V) | BFS is faster, O(V + E), but counts only steps |
| Loops and safe delete order | Topological sort (Kahn) | O(V + E) | |
| Loop groups | Two BFS runs from a stuck file: along "uses" and along "used by" | O(V + E) without a loop, O(S * (V + E)) at worst, S = files that Kahn could not order | |
| Cleanup Advisor | Max-heap + greedy | O(n log n) | Re-sorting after every pick |

---

## 5. Folder structure

```
Project-3/
├── main.py                    # starts the app (wiring only)
├── requirements.txt           # PyQt6, pytest
├── core/                      # data structures, no disk access
│   ├── stack.py               # DONE
│   ├── linkedList.py         # doubly linked list
│   ├── hashMap.py
│   ├── heap.py                # comparator-based (min or max)
│   ├── tree.py                # folder tree nodes
│   ├── avlTree.py            # file-name index
│   ├── lruCache.py
│   ├── queue.py
│   └── graph.py
├── algorithms/
│   ├── treeTraversal.py      # post-order sizes
│   ├── mergeSort.py
│   ├── quickSort.py
│   ├── radixSort.py
│   ├── simpleSorts.py        # bubble, insertion, selection
│   ├── fileNames.py           # file extension helpers
│   └── graphAlgorithms.py    # BFS, Dijkstra, DFS, topological sort, loops
├── services/                  # the only place os, shutil, json are used
│   ├── fileSystem.py         # scan, move, rename, delete
│   ├── fileHash.py           # partial and full SHA-256 (uses hashlib)
│   ├── storage.py             # JSON save and load of bin and history
│   └── appState.py           # holds tree, indexes, recent files, syncAfterChange
├── features/                  # the eight features, backend logic only
│   ├── explorer.py            # F1
│   ├── search.py              # F2
│   ├── spaceDuplicates.py    # F3
│   ├── recentFiles.py        # F4
│   ├── safeDelete.py         # F5
│   ├── organizer.py           # F6
│   ├── dependencyCheck.py    # F7
│   └── cleanupAdvisor.py     # F8
├── ui/                        # PyQt6, kept thin
├── tests/                     # one test file per file above
├── tools/makeSampleFolder.py
├── sample_folder/             # test data only
└── docs/                      # finalPlan.md and one viva note per structure
```

---

## 6. Interfaces (agree these before Uswa starts; do not change the names)

`size`, `head` and `tail` are attributes, so write `stack.size`, not `stack.size()`.

Uswa must be able to use these without changing their insides.

- **Stack:** `push(x)`, `pop()`, `peek()`, `isEmpty()`, `size`, `clear()`, `itemsTopFirst()`
- **DoublyLinkedList:** `addFront(v)` and `addBack(v)` (both return the node), `removeNode(node)`, `removeFront()`, `removeBack()`, `moveToFront(node)`, `toList()`, `size`, `isEmpty()`. Node has `value`, `prev`, `next`.
- **HashMap:** `put(key, value)`, `get(key, default=None)`, `contains(key)`, `remove(key)`, `keys()`, `values()`, `items()`, `size`, `clear()`. Keys are strings or integers.
- **Heap(higherPriority):** `push(x)`, `pop()`, `peek()`, `size`, `isEmpty()`. `higherPriority(a, b)` returns True if `a` belongs above `b`. The same class makes a min-heap or a max-heap.
- **Queue:** `enqueue(x)`, `dequeue()`, `peek()`, `size`, `isEmpty()`
- **TreeNode:** `name`, `isFolder`, `size`, `modified`, `parent`, `children`; `addChild(node)`, `removeChild(node)`, `findChild(name)`, `path()`
- **AVLTree:** `insert(key, value)`, `remove(key, value)`, `find(key)` (returns a list), `prefixSearch(prefix)` (returns a list), `size`. One key can hold many values, because two folders may contain the same file name.
- **LRUCache(capacity):** `access(key, value)` (returns the dropped key or None), `get(key)`, `peek(key)`, `contains(key)`, `remove(key)`, `evictLeastRecent()`, `getAll()` (newest first), `keys()`, `size`
- **Graph:** `addNode(f)`, `addEdge(a, b)` ("a uses b"), `removeNode(f)`, `hasNode(f)`, `nodes()`, `uses(f)`, `usedBy(f)`
- **AppState:** `explorer` (holds the tree as `explorer.root`), `nameIndex` (AVL), `extMap` (HashMap), `recent` (LRU, keyed by `id(node)`). `scan(path)` builds everything, and `rescan()` rebuilds it, keeping the recent panel. `onAdded(node)`, `onRemoved(node)`, `onRenamed(node, oldName)`, `onMoved(node, oldParent)`.

---

## 7. The eight features

### Feature 1: Folder explorer (Ayesha)
- **Structures:** tree, two stacks. **Algorithm:** post-order traversal, O(n).
- **Functions:** `scanFolder(path)`, `openFolder(name)`, `goBack()`, `goForward()`, `calculateFolderSize(node)`.
- **How:** build one `TreeNode` per file and folder. Folder size = sum of children, children first. Opening a folder pushes the old one on Back and clears Forward. Symlinks are not followed. Locked files are skipped and reported. The scan must run off the UI thread so the window does not freeze.
- **Done when:** sizes match the real sizes, Back and Forward work, and a locked file does not crash the scan.

### Feature 2: Smart search (Ayesha)
- **Structures:** AVL tree, hash map.
- **Functions:** `searchByPrefix(prefix)`, `searchByType(ext)`, `searchContains(text)` (optional, linear scan).
- **How:** insert every lowercase name into the AVL tree. A prefix search finds the first name >= prefix and walks in order while names still start with it. The extension hash map gives all PDFs at once. Limit to know: prefix search does not find `final` inside `report_final`.
- **Done when:** both searches are correct, capital letters make no difference, and a name that exists in two folders returns both.

### Feature 3: Space and duplicates (Ayesha)
- **Structures:** min-heap, hash map.
- **Functions:** `findLargestFiles(k)`, `groupBySize()`, `findDuplicates()`, `showRecoverableSpace()`.
- **How:** keep a min-heap of size k and replace its top when a bigger file arrives. Group files by size in a hash map. Inside each group compare the hash of the first 64 KB, then the full hash only if those match. Read files in chunks.
- **Done when:** the largest list is correct, a renamed copy is found, two different files of equal size are not duplicates, and empty (0-byte) files are not reported as duplicates.

### Feature 4: Recent files (Ayesha)
- **Structures:** LRU = doubly linked list + hash map. O(1).
- **Functions:** `openFile(state, node, opener)`, `getRecentFiles(state)`, `evictLeastRecent(state)`, `removeFromRecent(state, node)`.
- **Done when:** the order is always right, the limit is respected, and a deleted file disappears from the panel.

### Feature 5: Safe delete (Uswa)
- **Structures:** doubly linked list + hash map (the bin), stack (undo), queue.
- **Functions:** `moveFile()`, `renameFile()`, `moveToBin(file)`, `restoreFile(id)`, `removeOldest()`, `emptyBin()`, `recordAction(action)`, `undo()`, `viewHistory()`.
- **How:** every deleted file gets a unique ID (kept across restarts), so two files with the same name never clash. When the bin is full, the oldest file leaves first, and only after the user confirms. Each action is pushed on the undo stack, and a group of actions is one entry. Undo of a file that has permanently left the bin says so and does not crash. Space is freed only when the bin is emptied. Save the bin and history as JSON through `storage.py`. After every change call `syncAfterChange`.
- **Done when:** delete, restore and undo work, still work after a restart, and search is correct after every change.

### Feature 6: Auto-organize (Uswa)
- **Structures:** hash map (rules), merge sort, radix sort. **Also:** quick, bubble, insertion, selection for the comparison screen.
- **Functions:** `previewOrganize()`, `organizeByType()`, `organizeByDate()`, `mergeSort(items, key)`, `radixSort(items, key)`, `compareSortPerformance()`.
- **How:** a hash map holds the rules (`.jpg` -> `Images`) with an "Other" folder. Show a preview and move nothing until the user confirms. A name clash is renamed, never overwritten. The whole run is one undo group. Mark files that other files depend on in the preview (uses Feature 7). The comparison screen times all six sorts on the same list. Keep the list small enough for the O(n²) sorts to finish.
- **Done when:** the preview matches what really happens, nothing is overwritten, one Undo restores everything, and all sorts give the same order.

### Feature 7: Dependency check (Uswa)
- **Structures:** graph (adjacency lists, both directions), queue, hash map.
- **Functions:** `buildGraph()`, `extractLinks(file)`, `findAffectedFiles(file)`, `findCycles()`, `safeDeleteOrder()`, `showLinks(file)`.
- **How:** read `.py` files for simple same-folder `import` lines, and `.html` and `.md` files for `src`, `href` and link targets. Keep only links that point to files inside the scanned folder. Dijkstra on the "used by" direction lists what would break, the worst first (cost of a link: `.py` 1, `.html` 2, `.md` 5). Topological sort (Kahn) gives a safe deletion order and detects loops. Two BFS runs, along "uses" and along "used by", list the files in each loop. Draw only the selected file and its direct links. Rebuild links after a move or rename. Use iterative DFS or raise the recursion limit.
- **Limit to know:** works for code, HTML and notes. A folder of photos has no links.
- **Done when:** the warning lists the right files, a loop is found and does not freeze the app, and files without links delete normally.

### Feature 8: Cleanup Advisor (Uswa)
- **Structures:** max-heap, hash map, graph. **Algorithm:** greedy.
- **Functions:** `scoreFile(file)`, `suggestCleanup(targetSize)`, `showReasons()`, `acceptSuggestions()`.
- **Score (adjustable):** 50 for an extra copy, 1 per 10 MB (max 30), 1 per month unchanged (max 20).
- **How:** put all files in a max-heap. Take the top. Skip it if another file still needs it (graph). Otherwise add it. Stop when the total reaches the target. Track per duplicate group how many were taken, so one copy always stays.
- **Rules:** always show the reason, never remove without review, accepted files go to the bin as one undo group, say that space is freed only when the bin is emptied, and say how much was found if the target cannot be reached.
- **Done when:** the target is reached when possible, needed files are skipped, one copy of every duplicate stays, and one Undo restores everything.

---

## 8. Work division

### Ayesha: Day 1 (full day) and Day 2 morning

**Day 1**

| Order | Work | Done when |
|---|---|---|
| 1 | Stack (done) | 7 tests pass, you can explain it |
| 2 | Doubly linked list | tests pass, you can explain it |
| 3 | Hash map (chaining, resize, remove, iterate) | tests pass, you can explain it |
| 4 | Tree and Feature 1, with a basic window | sizes match disk, Back and Forward work |
| 5 | AVL tree (insert, delete, find, prefix search) | stays balanced after many inserts and deletes |
| 6 | `appState.py` and Feature 2 | both searches correct |

**Day 2 morning**

| Order | Work |
|---|---|
| 7 | Heap (comparator-based) and Feature 3 |
| 8 | LRU cache and Feature 4 |
| 9 | `onAdded`, `onRemoved`, `onRenamed`, `onMoved` hooks, tested |
| 10 | Handover |

**Handover checklist (about 1 pm Day 2). Uswa does not start until all are true:**
1. The window opens, and Features 1 to 4 work on `sample_folder`.
2. All tests pass.
3. Everything is pushed to GitHub and tagged `handover-v1`.
4. Every interface in Section 6 exists and works.
5. Ayesha has explained each structure to Uswa, and Uswa can explain it back.

### Uswa: Day 2 afternoon and Day 3

**Day 2 afternoon**

| Order | Work |
|---|---|
| 1 | Queue |
| 2 | Feature 5: file operations, bin, undo, JSON storage, Remove button from Feature 3 |
| 3 | Merge sort, radix sort, quick sort, simple sorts, with tests |

**Day 3 morning**

| Order | Work |
|---|---|
| 4 | Feature 6: preview, organize by type and date, comparison screen |
| 5 | Graph and Feature 7: links, BFS, topological sort, finding loops, warning dialog |

**Day 3 midday**

| Order | Work |
|---|---|
| 6 | Feature 8: score, max-heap, greedy loop, review screen |

**Day 3 afternoon: both together**

| Order | Work |
|---|---|
| 7 | Full run-through of the demo twice, bug fixes |
| 8 | Viva practice: each of you explains both halves |

### What each person can safely do while waiting
- **Ayesha, after the handover:** read Uswa's code each evening and ask questions, but do not edit it.
- **Uswa, before starting:** read the interface list and the viva notes in `docs/`. She may write tests for her own features in new files only after the handover tag exists.

---

## 9. If you fall behind (cut in this order)

1. The graph diagram: show a text list of links instead.
2. The sort comparison screen: print the times to the console, or time only three sorts.
3. Organize by date: keep organize by type.
4. `searchContains`.
5. The list of files in each loop: keep the topological sort for loop detection.

**Never cut:** Feature 5 (undo) and the dependency warning. The demo story depends on them.

---

## 10. The demo (about 2 minutes)

Prepare `sample_folder` with a renamed copy of a photo, a few large files, about 30 mixed files, and a small code folder with `app.py`, `main.py`, `helper.py`, `loop_a.py`, `loop_b.py`.

| Step | Action | Proves |
|---|---|---|
| 1 | Scan and open some folders, Back, Forward | Tree and stacks |
| 2 | Search `rep`, then filter by `.pdf` | AVL tree and hash map |
| 3 | Show the biggest files and the renamed copy | Heap and hash map |
| 4 | Try to delete `helper.py`, read the warning, cancel | Graph and Dijkstra |
| 5 | Ask the Advisor for space and read the reasons | Max-heap, greedy, graph |
| 6 | Accept the list and show the bin | Linked list and hash map |
| 7 | Press Undo | Stack |
| 8 | Organize the mixed folder, then show the sort times | Merge, radix and the others |

Choose a target that suits your files. If they add up to 80 MB, ask for 50 MB.

---

## 11. Viva questions and answers

- **Why didn't you use Python's `dict`?** The goal is to show how a hash map works inside, so we wrote our own. `hashlib` is used only for SHA-256 of file content.
- **Why an AVL tree for names?** A scan returns names in alphabetical order, which turns a plain BST into a chain with O(n) search. AVL keeps it balanced, so it is O(log n) always.
- **Why a min-heap to find the largest files?** The smallest of the k we keep is the next to be thrown out, and the min-heap has it on top. Total O(n log k) and no full sort.
- **Why merge sort and radix sort?** Merge sort has no bad case. Sizes and dates are whole numbers, so radix sort avoids comparisons and is O(d·n).
- **Why can't a tree store dependencies?** An item in a tree has one parent. A file can be used by many files, and files can use each other in a loop. Only a graph stores that.
- **How do you find what breaks?** Dijkstra from the file along the "used by" arrows, so the worst damage comes first. O((V + E) log V).
- **How do you find a loop?** Kahn's topological sort cannot finish if there is a loop. Two BFS runs from a file that is left, along "uses" and along "used by", list the files in it: they are the ones in both results. O(V + E) without a loop, O(S * (V + E)) at worst, where S is the number of files left.
- **Does the Advisor always find the best list?** No. Greedy is fast and easy to explain but not guaranteed best, so the user reviews the list.
- **Why an LRU cache for ten files?** The speed gain is tiny at ten, but the design stays O(1) with thousands.
- **Is the space free as soon as I delete?** No. The file is in our bin so it can be restored. It is freed when the bin is emptied.
- **Why Dijkstra and not BFS?** Links do not all do the same damage, so each has a cost. BFS counts only steps.
- **Why not Prim or Kruskal?** No question in the app needs a minimum spanning tree.
- **Why does the bin use a linked list and a hash map instead of a plain queue?** A queue only removes from the front. We must restore a file from the middle in O(1), so we keep a hash map from ID to list node.

---

## 12. Open questions

| Question | Why it matters | Answer |
|---|---|---|
| Does Mam Tazeem accept the changes (AVL, no fuzzy search, graph, Advisor)? | Organize by size and compression were in the proposal | |
| What is the submission deadline? | The plan needs three full days | |
| Which collision method did the course teach (chaining or open addressing)? | We default to chaining | |
| Is the course AI-use policy OK with Claude Code writing the code? | Both of you must still explain every structure | |
| Where is the GitHub repository? | Must exist before Day 1 ends | |

---

## 13. Progress tracker

Tick a box only when the "Done when" line is true.

| Item | Who | Built | Tests pass | Explained back |
|---|---|---|---|---|
| Stack | Ayesha | [x] | [x] | [ ] |
| Doubly linked list | Ayesha | [ ] | [ ] | [ ] |
| Hash map | Ayesha | [ ] | [ ] | [ ] |
| Tree + Feature 1 | Ayesha | [ ] | [ ] | [ ] |
| AVL tree + Feature 2 | Ayesha | [ ] | [ ] | [ ] |
| Heap + Feature 3 | Ayesha | [ ] | [ ] | [ ] |
| LRU + Feature 4 | Ayesha | [x] | [x] | [ ] |
| Queue | Uswa | [x] | [x] | [ ] |
| Feature 5 Safe delete | Uswa | [x] | [x] | [ ] |
| Sorts | Uswa | [x] | [x] | [ ] |
| Feature 6 Auto-organize | Uswa | [x] | [x] | [ ] |
| Graph + Feature 7 | Uswa | [x] | [x] | [ ] |
| Feature 8 Advisor | Uswa | [x] | [x] | [ ] |

| Milestone | Done |
|---|---|
| Mam Tazeem has seen the changes | [ ] |
| Repository and sample folder ready | [ ] |
| Handover complete | [ ] |
| Full demo works start to end | [ ] |
| Each of us can explain both halves | [ ] |
