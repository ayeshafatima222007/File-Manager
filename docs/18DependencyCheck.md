# Feature 7: Dependency check (`features/dependencyCheck.py` and `algorithms/linkFinder.py`)

## In one sentence
We read the text of code, web pages and notes, store "a uses b" in the graph, and follow "used by" with Dijkstra to warn before a file is deleted that others need.

It only reads. It never changes a file, and it never runs the code of one.

## How a link is found
```
notes.md:  See [helper](helper.py#top)
   |  readText          the text of the file, at most 5 MB
   |  markdownLinks     "helper.py#top"       exactly as written
   |  cleanTarget       "helper.py"           a plain relative path
   |  findTarget        C:/data/code + helper.py  ->  C:/data/code/helper.py
   v  hash map          path -> tree node. Found, so: notes.md uses helper.py
```

| File type | What we look for |
|---|---|
| `.py` | `import helper`, `from helper import x`, `from .helper import x`, `from . import a, b`. `helper` means `helper.py` in the same folder |
| `.html`, `.htm` | `src="..."` and `href="..."`, not inside `<!-- -->` |
| `.md` | `[text](target)`, `![text](target)`, and also `src` and `href` |
| all others | nothing, and the file is not even opened |

A target is dropped if it is a web address, a full path, a folder, a missing file, the file itself, or outside the scanned folder. `import os` gives no link, unless there really is an `os.py` in the same folder. An exact name is better, but other capital letters count too, because for Windows they are the same.

## The graph of `sample_folder/code`
```
app.py ---> main.py ---> helper.py <--- notes.md <--- index.html ---> Videos/intro.mp4
   |                         ^
   +-------------------------+                loop_a.py <--> loop_b.py
```
8 nodes and 8 edges. Only files with a link are in the graph, so the photos are not in it.

- **Loop:** loop_a.py, loop_b.py.
- **Safe order:** index.html, app.py, intro.mp4, notes.md, main.py, helper.py. Stuck: the two loop files. This is one of several right orders: which ready file comes first depends on the hash map, so on the full path of the folder. app.py always comes before main.py, and main.py before helper.py.

## Deleting helper.py
We use Dijkstra, because links do not all do the same damage. The cost of a link depends on the file that has the link. **Lower is worse:**

| File with the link | Cost | Why |
|---|---|---|
| `.py` | 1 (`codeCost`) | the program may stop working |
| `.html`, `.htm` | 2 (`pageCost`) | the page loses a picture or a link |
| `.md` | 5 (`noteCost`) | only a link in a note is dead |

Dijkstra starts at a point that is not a file. From there, one step that costs nothing leads to every deleted file. So one file and a whole folder work in the same way, and the real number of steps is one less.

| Take from the heap (cost) | New ways found | Heap after |
|---|---|---|
| start (0) | helper.py 0 | helper.py 0 |
| helper.py (0) | app.py 1, main.py 1, notes.md 5 | app.py 1, main.py 1, notes.md 5 |
| app.py (1) | none | main.py 1, notes.md 5 |
| main.py (1) | none, app.py is finished | notes.md 5 |
| notes.md (5) | index.html 5 + 2 = 7 | index.html 7 |
| index.html (7) | none | empty |

The result is sorted by name and then by cost. Merge sort is stable, so files with equal costs stay sorted by name:
```
app.py uses it
main.py uses it
notes.md uses it
index.html needs it through notes.md
```
The window shows these lines first. It calls `deleteFile` only when the user agrees.

## Why the graph is built only when it is needed
Every rename, move, delete and undo can change links. Building the graph after each one would build it 600 times when 600 files are organized. So the hooks only set `isReady = False`, which is O(1). The next question builds the graph once.

Reading files is the slow part. So `alreadyRead` remembers the raw targets of each file. After a rename the text of the other files is the same, and only the meaning of their targets is worked out again. A new scan forgets everything.

## The functions
n = files, c = characters to read, V and E = nodes and edges of the graph, k = links of one file, S = stuck files. Hash map steps are O(1) on average. The times are for a graph that is ready.

| Function | What it gives | Time |
|---|---|---|
| `pythonImports`, `webLinks` | raw targets in a text | O(c) |
| `markdownLinks` | the same, with one sort by position | O(c + k log k) |
| `cleanTarget` | plain relative path, or empty | O(length) |
| `buildGraph` | the graph, with the files sorted by path | O(n log n + c + E) |
| `extractLinks` | files that this file uses | O(k) |
| `findAffectedFiles`, `formatWarning` | what breaks, the worst first. a = files found, d = files deleted | O((V + E) log V + a log a + d log d) |
| `findCycles`, `formatCycles` | the loops | O(V + E) without a loop, O(S * (V + E)) at worst |
| `safeDeleteOrder` | `(order, stuck)` | O(V + E) |
| `showLinks`, `usedByText`, `formatLinks` | the direct links | O(k log k) |

`addEdge` looks for a duplicate in the list of a, so one page with very many links costs O(k^2). For normal files k is small.

## Limits
- Only simple imports from the same folder are found, not packages or `importlib`.
- Text in a comment or in quotes that looks like a link can count as one. That gives a warning too many, never a missing one. Comments in `<!-- -->` and after `#` in Python are left out.
- Links that JavaScript or CSS makes are not found. Also not found: `href=a.html` without quotes, Markdown links like `[text][name]`, codes like `&amp;` in a target, and names after `from . import (` that stand on the next lines.
- A file that another program changed is read again only after a new scan.
- Auto-organize marks files that others use. It does not mark a file whose own links break because it moves away.
- A file that is locked, or larger than 5 MB, cannot be checked. The warning then says that the check may not be complete.

## Viva questions
- *Why a graph?* One file can be used by many, and two files can use each other. A tree cannot store that.
- *Why Dijkstra and not BFS?* BFS finds the nearest files first. We want the worst damage first. A program that breaks two steps away is worse than a note with a dead link one step away.
- *Can a direct user be shown with a longer way?* No. Every way to a file ends with a link in that file, so the last cost is always the same. The direct way has only that cost.
- *Is the nearest file always first?* Not any more. `steps` is the number of steps on the cheapest way, and the list is in the order of the costs.
- *Why "used by" and not "uses"?* If helper.py goes, the files that need it break. What helper.py itself uses does not break.
- *Why does a loop not freeze it?* Dijkstra marks each file as finished when it leaves the heap, and a finished file is never looked at again.
- *How does it work for a folder?* All files inside are deleted together, so Dijkstra starts from all of them at once. They are not in the warning, because they are deleted too. One search is enough, not one for each file.
- *Why two hash maps for the paths?* One has the exact path. The other has it in lowercase, and is asked only if the exact one is not there. Both answer in O(1) on average, without searching the tree.
- *Why is `id(node)` not enough as a key?* Python can give the id of a deleted object to a new one. So the node is kept in the value too, and we check with `is` that it is the same one.
- *Why do we not import the Python file to see what it uses?* That would run the code of the user, which could do anything. We only read its text.
- *Why does the preview fill the warnings?* Just before organizing, the preview is made again and compared, warnings too. If the links have changed, the user has seen an old warning, so nothing is moved.
- *Why is a file that could not be read not remembered?* It may be locked only now. It is tried again the next time the graph is built.
