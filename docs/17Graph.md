# Graph (`core/graph.py` and `algorithms/graphAlgorithms.py`)

## In one sentence
Files are dots, and an arrow from a to b means "a uses b". The four algorithms follow the arrows to answer questions about the files.

## The example
```
index.html --> notes.md ---+
                           v
main.py --> app.py --> helper.py        loop_a.py <--> loop_b.py
   |                       ^
   +-----------------------+
```
7 nodes, 7 edges. The two loop files use each other, so that is two edges.
In the real `sample_folder/code` it is the other way round: app.py uses main.py.

## How it is stored
Two of our hash maps, each from a node to a list:

| Node | uses | used by |
|---|---|---|
| main.py | app.py, helper.py | |
| app.py | helper.py | main.py |
| helper.py | | main.py, app.py, notes.md |
| notes.md | helper.py | index.html |
| index.html | notes.md | |
| loop_a.py | loop_b.py | loop_b.py |
| loop_b.py | loop_a.py | loop_a.py |

- Every edge is stored twice: once in "uses" of a, and once in "used by" of b.
- The same edge twice is stored once. A file that links to itself gets no edge.
- `nodes()` gives the order of the hash map, not the order of adding. Here: helper.py, app.py, main.py, loop_b.py, notes.md, loop_a.py, index.html.

| Operation | Speed |
|---|---|
| addNode, hasNode | O(1) on average |
| addEdge(a, b) | O(number of files that a uses), to look for a duplicate |
| uses, usedBy | O(length of the list), because they return a copy |
| nodes | O(V) |
| removeNode | O(total length of the lists it is in), at most O(V + E) |
| nodeCount, edgeCount | O(1) |

V is the number of nodes and E the number of edges.

## The four algorithms
| Algorithm | Structure | Question | Time | Extra space |
|---|---|---|---|---|
| `breadthFirst` | queue, hash map | What breaks if I delete X, nearest first? | O(V + E) | O(V) |
| `depthFirst` | stack, hash map | What can I reach, one way to its end first? | O(V + E) | O(V + E) |
| `deleteOrder` (Kahn) | queue, hash map | In which order can I delete, so that nothing breaks? | O(V + E) | O(V) |
| `findLoops` | `deleteOrder`, BFS, hash map | Which files use each other in a loop? | O(V + E) without a loop, O(S * (V + E)) at worst | O(V) |

S is the number of stuck nodes. Hash map steps are O(1) on average.

## BFS: what breaks if I delete helper.py?
Start at helper.py and follow "used by".

| Take out | New files found | Queue after |
|---|---|---|
| helper.py | main.py, app.py, notes.md (1 step) | main.py, app.py, notes.md |
| main.py | none | app.py, notes.md |
| app.py | none, main.py is already seen | notes.md |
| notes.md | index.html (2 steps, came from notes.md) | index.html |
| index.html | none | empty |

Result: main.py 1, app.py 1, notes.md 1, index.html 2. `cameFrom` gives the way: index.html came from notes.md, which came from helper.py.

## DFS from the same start
| Take from the top | Push (last one first) | Stack after, top first |
|---|---|---|
| helper.py | notes.md, app.py, main.py | main.py, app.py, notes.md |
| main.py | nothing | app.py, notes.md |
| app.py | nothing, main.py is visited | notes.md |
| notes.md | index.html | index.html |
| index.html | nothing | empty |

Result: helper.py, main.py, app.py, notes.md, index.html. We push the last neighbour first, so the first one is on top.

## Kahn: a safe order to delete
Count for each file how many remaining files use it. Count 0 means ready.

| Delete | Queue after | helper | app | main | notes | index | loop_a | loop_b |
|---|---|---|---|---|---|---|---|---|
| (start) | main, index | 3 | 1 | 0 | 1 | 0 | 1 | 1 |
| main.py | index, app | 2 | 0 | 0 | 1 | 0 | 1 | 1 |
| index.html | app, notes | 2 | 0 | 0 | 0 | 0 | 1 | 1 |
| app.py | notes | 1 | 0 | 0 | 0 | 0 | 1 | 1 |
| notes.md | helper | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| helper.py | empty | 0 | 0 | 0 | 0 | 0 | 1 | 1 |

`order` = main.py, index.html, app.py, notes.md, helper.py. `stuck` = loop_b.py, loop_a.py: each waits for the other.

**Stuck does not mean "in a loop".** `stuck` holds the files in a loop, and also the files that a loop uses, directly or indirectly. Add "loop_b.py uses shared.py": then shared.py is stuck too, because loop_b.py never goes away. But shared.py uses nothing, so it is in no loop. This is why we also need `findLoops`.

## findLoops: which files are in the loop?
1. Kahn gives stuck = loop_b.py, loop_a.py. Only these are checked.
2. For loop_a.py, run BFS twice:

| BFS from loop_a.py | Result |
|---|---|
| along "uses": what can loop_a.py reach? | loop_b.py |
| along "used by": what can reach loop_a.py? | loop_b.py |

3. loop_b.py is in both, so there is a way there and a way back: loop_a.py and loop_b.py are in one loop.

The code starts with loop_b.py, because it is first in `stuck`. The result is one loop: loop_b.py, loop_a.py. Then loop_a.py is skipped, because its loop is already found.

With shared.py added, BFS from shared.py along "uses" finds nothing. Nothing is in both results, so it is not in a loop.

Two loops that share a file come back as one group, because every file in them can reach every other one.

## Viva questions
- *Why a graph and not a tree?* In a tree every item has one parent. helper.py is used by three files, and two files can use each other. A tree cannot store that.
- *Why adjacency lists and not a matrix?* A matrix needs V * V cells, and almost all would be empty, because a file uses only a few others. Lists need O(V + E).
- *Why store both directions?* "What breaks if I delete X?" needs "used by". With only "uses" we would search all lists, O(V + E), just to find the direct users. The cost is that each edge is stored twice.
- *Why does BFS use a queue and DFS a stack?* The queue takes the oldest file first, so the near level is finished before the next one. The stack takes the newest file first, so it goes deep.
- *Why is BFS O(V + E)?* Every node enters the queue at most once, because we mark it when we find it. Its list is read once, and all lists together have E entries.
- *How do two BFS runs find a loop?* One finds what f can reach, the other finds what can reach f. A file in both has a way from f and a way back to f. Together that is a loop.
- *How does Kahn show that there is a loop?* It stops while files are left. Each of those is still used by another one that is left. Follow "used by" from file to file: there is always a next one, and the number of files is limited, so one must come again. That is a loop.
- *Why can stuck hold a file that is not in a loop?* It is used by a loop. The loop never goes away, so the file never becomes ready.
- *Why is Kahn alone not enough to list the files of a loop?* It gives one list of stuck files. It does not say which of them are only used by a loop, or which belong to the same loop.
- *Why iterative and not recursive?* Python stops at about 1,000 calls inside each other. A chain of 5,000 files would crash. Our queue and stack have no such limit.
- *Why does DFS mark a file when it leaves the stack?* It can be pushed from two places. The recursive version visits it on the first deep way, so we wait to see which copy comes out first. BFS marks at once, because the first way it finds is already the shortest.
- *Is there a faster way?* Yes. Tarjan's algorithm finds all loops in O(V + E). Ours is simpler and uses only BFS and Kahn. It is fast enough here, because few files are in or behind a loop. It gets slow when a loop uses a very long chain of files, because every file of the chain is stuck and needs its own two BFS runs.
