# The page for links (`ui/linksPage.py` and `ui/linksPicture.py`)

## In one sentence
One button finds all links in the scanned folder, and the page shows them as a table in a safe order for deleting, a line with the loops, and a picture of one file with its direct links.

The backend is `features/dependencyCheck.py`. See `17Graph.md` and `18DependencyCheck.md`. The page only reads. It never changes, moves or opens a file.

## From the button to the picture
| Step | Where it runs | What happens |
|---|---|---|
| 1. Find links | worker thread | `collectLinks(state)`: `safeDeleteOrder` (builds the graph if needed), `findCycles`, and `showLinks` for every file with a link. All of it goes in one `LinksResult` |
| 2. keep it | main thread | `setResult`: the files of `order`, then the files of `stuck`, one row each. The first row is selected |
| 3. table | main thread | `fillTable`. No signals while it fills, because selecting a row in the code sends the same signal as a click |
| 4. picture | main thread | `placeBoxes` makes the list of boxes, and `paintEvent` draws it |
| 5. what breaks | main thread | `formatWarning` for the selected file. The graph is ready, so no file is read |
| 6. click on a box | main thread | selects the row of that file, and the row does steps 4 and 5 again |

## Which data structure does what
| Part | Structure | Why |
|---|---|---|
| uses and used by | graph, lists in both directions | both sides of the picture are one look at a list, not a search through all files |
| from a path to a file, a row or a loop number | hash map | O(1) on average. A click on a box finds its row without searching the table |
| the safe order | queue in Kahn's algorithm | it holds the files that no remaining file uses |
| the loops | queue in BFS | each file enters the queue once, so a loop does not freeze it |
| what breaks | min-heap in Dijkstra | the worst damage comes first, and a finished file is not looked at again |

The page uses no stack. Our `depthFirst` has one, but this page does not need it.

## The table for the demo code
One possible order. Several are right, and which one we get depends on the hash map, so on the full path of the folder.

| Order | File | Folder | Uses | Used by | Note |
|---|---|---|---|---|---|
| 1 | index.html | code | 2 | 0 | |
| 2 | app.py | code | 2 | 0 | |
| 3 | intro.mp4 | Videos | 0 | 1 | |
| 4 | notes.md | code | 1 | 1 | |
| 5 | main.py | code | 1 | 1 | |
| 6 | helper.py | code | 0 | 3 | |
| - | loop_b.py | code | 1 | 1 | in loop 1 |
| - | loop_a.py | code | 1 | 1 | in loop 1 |

The rule that always holds: a numbered file stands after all files that use it. A file without links is not in the graph, so it is not in the table.

## Stuck is not the same as a loop
Kahn cannot give a number to two kinds of files:
- **in loop 1:** the file uses others and comes back to itself. `findCycles` finds these. The row is red.
- **a loop needs it:** a file in a loop uses it, directly or through others. The loop never goes away, so this file is never free. It is not in a loop itself, and the row is not red.

If loop_b.py also used shared.py, then shared.py would be stuck, but it uses nothing, so there is no way back to it.

## How the picture places its boxes
- Three columns: the files that use it, the file, the files that it uses. "a uses b" is an arrow from a to b, so all arrows go from left to right.
- A box is a third of the width without the room for the arrows, and at most 220 pixels.
- The height says how many boxes fit. At most 5 files are shown. The next box says "and 7 more", and its tooltip has all names of that side.
- Each column stands in the middle of the height: first place = middle - half of the column.
- A file on both sides is red and comes first in its column, so it cannot hide in "and 7 more".
- `placeBoxes` fills one list, `boxes`. Drawing, the click, the mouse cursor and the tooltip all read this list, so they can never disagree. The tests read it too, without looking at pixels.
- The arrow head: (dx, dy) is one step along the line. Go 9 steps back from the end, and from there 4 steps to each side, along (-dy, dx), which is at a right angle to the line.

## Why only direct links
With 1,500 files a picture of everything would be a ball of lines. The user looks at one file, and a click on a neighbour goes one step further. What is further away is in the lines under the picture: index.html needs helper.py through notes.md.

## When the result is kept
`refresh()` also runs after a failed job, after the theme button and after another folder is opened. The result stays only if all of these are true (`resultFits`, O(1)):
1. a folder is open,
2. `state.links.isReady` is `True`: no file was changed since the graph was built,
3. `state.links.graph is result.graph`: it is the same graph,
4. the path of the open folder is the same. Undo can rename that folder, and no hook tells us.

Then the page is filled again, because the colours can be new, and the selected file stays. If not, the result is dropped, and the page says "Press Find links again."

**Why the third one?** After a rename the graph is out of date. If the user then presses Move to bin and cancels, the warning has built the graph again, and `isReady` is `True`. Only the new `Graph` object shows that our result is old.

## Why "what breaks" is asked for one file
Measured with 1,500 Python files on this computer:

| Links | one file, on average | all files |
|---|---|---|
| 1 per file | 1 ms | about 2 s |
| 3 per file, no loop | 29 ms | about 43 s |
| 3 per file, one very large loop | 346 ms | about 9 minutes |

The times for all files are worked out from about 50 files. They were measured when this check used BFS. Each file needs its own search, now with Dijkstra, so all of them cost O(V * (V + E) log V). So the page asks only for the selected file.

## Known limits
- With 1,500 linked files in one large loop, selecting a file took 0.5 seconds on average and 0.8 at worst, in the main thread.
- With 1,500 linked files, filling the table took about 1 second. This also happens at every `refresh()`, for example when a folder is opened on the Explorer page. The time grows with the number of files that have links, not with all files.
- For a file with hundreds of links the tooltip of "and 7 more" can be higher than the screen. The files that use it are also in the lines under the picture.
- The limits of `18DependencyCheck.md` hold here too, for example packages and links made by JavaScript.

## Viva questions
- *Why does the order start with index.html and not with helper.py?* No file uses index.html, so nothing breaks when it goes. helper.py is used by three files, so it must wait for them.
- *Why is a file in the table without a number, although it is in no loop?* A loop needs it. The files of the loop never become free, so the number of users of this file never becomes 0.
- *How does a click find the right file?* `boxAt` looks which rectangle of the list holds the point. The box knows its tree node, and a hash map gives the row for the path.
- *Why is `isReady` not enough to know if the result is still right?* Another job can build the graph again and set it back to `True`. That makes a new `Graph` object, so we compare with `is`.
- *Why is the picture not wrong after a change of the theme?* `paintEvent` reads `window.colors` each time. The page does not keep the old colours.
