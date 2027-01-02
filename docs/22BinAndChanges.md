# The bin, the history and changing files (`ui/binPage.py`, `ui/changeFlow.py`, `ui/changeDialogs.py`)

## In one sentence
One page shows what is in the bin and what Undo can take back, and the explorer page can rename, move and make folders.

## What each button calls
| Button | Steps |
|---|---|
| Restore | `restoreFile(state, binId)` in the background, `forgetDuplicates()`, `refresh()`, and the status bar shows the path |
| Empty bin | `askUser` with all items. Only after yes: `emptyBin(state)` in the background. It gives the freed bytes and the problems |
| Undo last action | `undoLast()`, the same function as Undo in the toolbar |
| New folder | `askName`, then `createFolder(state, explorer.current, name)` in the background |
| Rename | `askName`, `checkLinks`, `askUser` only if other files need it, then `renameFile` in the background |
| Move | `askFolder`, `checkLinks`, `askUser` only if other files need it, then `moveFile(..., keepBoth=True)` in the background |
| Dark theme / Light theme | `applyTheme`, then `saveData` in the background |

## Which data structure does what
| Part | Structure | Why |
|---|---|---|
| the order of the bin | doubly linked list | oldest at the head, newest at the tail. The page reads it from the tail, so the newest is first. O(n) |
| Restore of any item | hash map and linked list | the map gives the list node of a `binId` in O(1) on average, and the node leaves the middle of the list in O(1) |
| the history | stack | the newest group is on top. `viewHistory` gives the groups from the top down |
| the folder dialog | tree | one row for each folder of our tree, made with recursion. O(n) nodes, and the disk is not read. For each folder `isInside` walks up the parents |
| the warning | graph and Dijkstra | "used by" finds all files that break after a rename or a move, the worst first. O((V + E) log V) |

Saving the bin or the history is O(n) for each action.

## Restore and Undo
| | Restore | Undo |
|---|---|---|
| which one | any item in the bin | only the newest entry of the history |
| what it takes back | a delete | a delete, a rename, a move, a new folder, or a whole group |
| structure | hash map and linked list | stack |

**Why can Restore take any item?** The items in the bin do not depend on each other. Each has its own file in `appData/bin` and its own original path.

**Why only the newest for Undo?** The actions depend on each other. After "rename a to b" and "move b to docs", the rename can be taken back only when b is out of docs again. So the last action must be undone first, and that is what a stack gives.

**Restore does not change the history.** The entry "Delete a.txt" stays. A later Undo of it finds nothing in the bin, says so, and removes the entry. The same happens after the bin was emptied.

## When is the space free?
A delete only moves the file to `appData/bin`, so the disk is as full as before. That is why it can come back. `emptyBin` really deletes the files. After that nothing can bring them back, so the window asks first.

## The dialogs
- **Name:** `nameProblem` runs after every key. The yes button works only with a good name that is not the old one. For a file only the part before the extension is selected. A taken name is found by the backend, which looks at the disk, and its error is shown.
- **Folder:** the item itself, everything inside it, and the folder it is in now cannot be chosen.

## How the theme is remembered
A click makes a new `Colors` object and a new style sheet, and `refresh()` paints the dots again. The choice is saved in `appData/settings.json` as a hash map with one entry. `startUp` reads it. If there is no file, or it is damaged, locked or has a wrong value, the window follows the computer. If saving fails, the theme still changes, and the status bar says that it was not saved.

`ShareBarDelegate` keeps the window and asks for `window.colors` each time it paints. If it kept the `Colors` object, the bars would keep the old colours.

## Known limits
- Links in other files are not corrected after a rename or a move. The window only warns.
- There is no warning about the links inside the moved file itself.

## Viva questions
- *Why does Restore use the `binId` and not the name?* Two files with the same name can be in the bin. The ID is never the same for two items.
- *Why does `refresh()` check `state.bin.loaded`?* `refresh()` also runs before `startUp()`. `getBinItems` would load the bin there, and its messages, for example about a damaged file, would never be shown.
- *Why can a restored file have another name?* A new file can have the old name now. Nothing is overwritten, so the restored one becomes `a (1).txt`, and the status bar shows the full path.
- *Why does the folder dialog use our tree and not the disk?* The scan has read all folders already, so it is fast. And a move must end in a folder that our tree knows.
- *Why is a folder not allowed to move into itself?* It would become its own parent. The tree would have a loop and no way from the root to it.
