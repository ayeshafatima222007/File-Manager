# Smart File Manager

A desktop app that reads a folder, shows what wastes space, and helps to clean it up. It warns before a file is deleted that other files need, and Undo brings deleted files back until the bin is emptied. All searching, sorting and deciding is done with data structures we wrote ourselves.

**Team:** a Data Structures and Algorithms project by two students.
- **Ayesha Fatima:** stack, linked list, hash map, tree, AVL tree, heap, LRU cache, Features 1 to 4, and the main window with their pages.
- **Uswa Nawaz:** queue, graph, the six sorts, Features 5 to 8, and their pages.

![Overview of demo_folder](docs/pictures/overview.png)

| Cleanup Advisor | Links |
|---|---|
| ![Cleanup Advisor with a target of 100 MB](docs/pictures/advisor.png) | ![Links of helper.py](docs/pictures/links.png) |
| **Organize** | **Sort comparison** |
| ![Preview of organizing 26 files](docs/pictures/organize.png) | ![Times of the six sorts](docs/pictures/sorts.png) |

## Start it
You need Python 3.10 or newer. We tested it with Python 3.14 on Windows 11. Open Command Prompt or PowerShell in the project folder:

```
pip install -r requirements.txt
python tools/makeSampleFolder.py
python main.py
```

Then press **Choose folder** and choose `demo_folder` in the project folder.

The second command makes `demo_folder` from `sample_folder`, with realistic sizes and dates. It needs about 200 MB and is not in Git. Running the command again deletes `demo_folder` and makes a fresh one.

## The eight features
n = files, k = results or files asked for, d = digits, V = files with links, E = links.

| | Feature | Page | Structures and algorithms | Time |
|---|---|---|---|---|
| 1 | Folder explorer | Explorer | tree, two stacks, post-order | scan and folder sizes O(n), Back and Forward O(1) |
| 2 | Smart search | Explorer | AVL tree, hash map | start of a name O(log n + k), type O(1) + k |
| 3 | Space and duplicates | Space and duplicates | min-heap, hash map | biggest files O(n log k), copies about O(n) plus reading files |
| 4 | Recent files | panel at the right | LRU cache: linked list and hash map | O(1) |
| 5 | Safe delete and Undo | Bin and history | linked list, hash map, stack | bin and stack O(1), saving the lists O(n) |
| 6 | Auto-organize | Organize | hash map, merge sort, radix sort | plan by type O(n log n), date sort O(d * n) |
| | Sort comparison | Sort comparison | all six sorts | from O(d * n) to O(n^2) |
| 7 | Dependency check | Links, and every delete warning | graph, min-heap, Dijkstra, queue, BFS, Kahn | what breaks O((V + E) log V), safe order O(V + E). Loops: O(S * (V + E)) at worst, S = files that Kahn cannot order |
| 8 | Cleanup Advisor | Cleanup Advisor | max-heap, greedy, hash map, graph | O(n log n) plus reading files |

Hash map times are averages.

## Our own structures
| File | Structure | Why we use it |
|---|---|---|
| `core/stack.py` | stack | Back, Forward and Undo need the last item first |
| `core/linkedList.py` | doubly linked list | removes an item from the middle in O(1) |
| `core/hashMap.py` | hash map with chaining | finds a value by its key in O(1) on average |
| `core/tree.py` | tree | folders inside folders |
| `core/avlTree.py` | AVL tree | names in order, and never slower than O(log n) |
| `core/heap.py` | min-heap or max-heap | the smallest or the best item is always on top. Dijkstra needs it too |
| `core/lruCache.py` | LRU cache | recent files, the oldest drops out |
| `core/queue.py` | queue | BFS and Kahn need the first item first |
| `core/graph.py` | graph with lists in both directions | a file can use many files, and many can use it |

**Our rule:** the core logic (`core/`, `algorithms/`, `features/`) uses no `dict`, no `set`, no `sorted()` and no `.sort()`. [tests/testProjectRules.py](tests/testProjectRules.py) reads every file there and checks it. These folders import only our own code. The one exception is `unquote` from `urllib.parse` in `algorithms/linkFinder.py`. It turns `%20` in a link into a space and is not a data structure.

## Folders
| Folder | What is in it |
|---|---|
| `core/` | our data structures |
| `algorithms/` | sorts, graph search, walking through the tree, finding links in a text |
| `features/` | the logic of the eight features |
| `services/` | the only place that reads and changes files, and the shared state |
| `ui/` | the window, made with PyQt6 |
| `tests/` | the tests |
| `tools/` | the script that makes `demo_folder` |
| `sample_folder/` | small test files. The app never needs to change them |
| `docs/` | the plan, one note for each part, and the pictures |

## Tests
```
python -m pytest -q
```
Result: **1558 passed, 2 skipped**, in about 5 minutes. The two skipped tests need symbolic links, which Windows did not allow on our account. [tests/testDemo.py](tests/testDemo.py) plays the whole demo with the real buttons.

## Safety
- A deleted file goes to our own bin first. The space is free only after **Empty bin**, and that cannot be undone.
- **Undo** takes back the last delete, move, rename, new folder, cleanup or organize run, also after a restart.
- Before a delete, a rename or a move, the app shows which files need this one.
- The bin, the history and the theme are in `appData/` in the project folder. It is not in Git. Do not delete it while files are in the bin.
- Please test only on `demo_folder`, not on your real files.

## Known limits
- Links are found only in Python, HTML and Markdown files. Links that JavaScript or CSS makes, and Python packages, are not found.
- After a rename or a move the app warns, but it does not correct the links in other files.
- The search box finds only the start of a name: `final` does not find `report_final.pdf`.
- The Advisor is greedy: fast, but not always the best list. So the user checks the list first.
- The bin holds 50 items. If it is full, the app asks before it deletes the oldest ones forever.
- Changes by other programs are seen only after **Rescan**.

## More
- [The demo script and viva questions](docs/26Demo.md)
- [The plan](docs/finalPlan.md) and [the progress record](docs/progress.md)
- Structures: [stack](docs/01Stack.md), [linked list](docs/02LinkedList.md), [hash map](docs/03HashMap.md), [tree](docs/04Tree.md), [AVL tree](docs/06AvlTree.md), [heap](docs/08Heap.md), [queue](docs/11Queue.md), [graph](docs/17Graph.md), [sorting](docs/15Sorting.md)
- Features: [explorer](docs/05Explorer.md), [search](docs/07Search.md), [space and duplicates](docs/09SpaceDuplicates.md), [recent files](docs/10RecentFiles.md), [safe delete](docs/13SafeDelete.md), [undo](docs/14UndoHistory.md), [auto-organize](docs/16AutoOrganize.md), [dependency check](docs/18DependencyCheck.md), [Cleanup Advisor](docs/19CleanupAdvisor.md)
- Disk and window: [disk and storage](docs/12DiskAndStorage.md), [the window](docs/20Window.md), [deleting](docs/21DeleteScreens.md), [bin and changes](docs/22BinAndChanges.md), [organize and sort pages](docs/23OrganizeAndSortPages.md), [Advisor page](docs/24AdvisorPage.md), [Links page](docs/25LinksPage.md)
