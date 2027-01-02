# Deleting in the window (`ui/deleteFlow.py`, `ui/confirmDialog.py`)

## In one sentence
The red button asks first and shows which files need this one, makes room if the bin is full, moves the file to the bin, and Undo brings it back.

## From the click to the bin
| Step | Where it runs | What happens |
|---|---|---|
| 1. click on Move to bin | main thread | `startDelete(window, node)`. Nothing selected: an error, and stop |
| 2. check | worker thread | `checkNode` refuses the scanned folder. `findAffectedFiles` and `formatWarning` find the files that need this one |
| 3. question | main thread | `askUser` shows the file and the warnings. No: stop, nothing has changed |
| 4. make room | main thread, then a worker | `makeRoom`: only if the bin is full. It asks a second time, then `removeOldest` once for each item |
| 5. delete | worker thread | `deleteFile`: saves the action in the history, then moves the file to `appData/bin` |
| 6. show | main thread | `refresh()` fills every table again, and the status bar says what happened |

Each job starts the next step in its `whenDone`, so there is always only one job at a time.

## Which data structure does what
| Part | Structure | Why |
|---|---|---|
| the warning | graph and Dijkstra (with our min-heap) | an arrow a to b means "a uses b". Dijkstra on "used by" finds everything that breaks, the worst first. O((V + E) log V) |
| the oldest item in a full bin | doubly linked list | the oldest is at the head, so it is found and removed in O(1) |
| one item of the bin by its ID | hash map | Undo has only the ID. The map gives its list node in O(1) on average, and then it leaves the middle of the list in O(1) |
| Undo | stack | the last action is on top and must be undone first. Push and pop are O(1) |

Saving the lists on the disk is O(n) for each action.

## The two questions
- **Move to bin:** the item, its folder and its size, and the files that need it. With a warning the button says Move to bin anyway.
- **Delete forever:** only if the bin is full. It lists the oldest items. Undo cannot bring them back. After no, `whenReady` is not called, so the new file is not deleted either.

One warning is special: some files could not be read, but no file is known to need this one. `formatWarning` gives a line in both cases, so we look at the list of `findAffectedFiles`. If it is empty, the window does not say that other files need it. We do not look for words in the line, because that would break when the text changes.

## The functions
| Function | What it does |
|---|---|
| `startDelete(window, node)` | the whole way from the click to the bin |
| `askToDelete(window, node, isNeeded, lines)` | makes the texts and asks. `True` for yes |
| `deleteNow(window, node)` | `deleteFile` in the background, only after yes |
| `makeRoom(window, count, whenReady)` | calls `whenReady()` when `count` new items fit. The Advisor page uses it too |

## If something goes wrong
- An error in a job is shown, and before that the tables are filled again, because the job may have changed some files.
- If making room fails, the new file is not deleted.
- If another program removed the file after the question, `deleteFile` raises. There is no entry in the bin or in the history. The row stays until the next scan.
- If the bin was full in that case, the oldest item is already deleted forever, because room is made first.

## Viva questions
- *Why do the checks run in the background?* The first question about links reads every code, web and Markdown file, which can take seconds. In the main thread the window would freeze.
- *Why is Cancel the default button?* Enter, Escape and closing the dialog must be harmless. A user who presses Enter too fast loses nothing.
- *Why must the selection be cleared after a delete?* The table remembers the row number, not the file. After a delete another file stands in that row, so a second click would offer a file that nobody chose.
- *Why does the space not get free at once?* The file is only moved to our bin on the same computer. That is why Undo works. The space is free when the item is deleted forever.
- *Why does Undo work after a restart?* The history is saved in `history.json` before each action, with full paths. `startUp` reads it, and the first item of the stack is the last action.
