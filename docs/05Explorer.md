# Feature 1: Folder explorer (`services/fileSystem.py`, `features/explorer.py`)

## In one sentence
Read the folder the user chose into our own tree, show one folder at a time, and move around with Back and Forward like a web browser.

## The two parts
```
disk --(os.scandir)--> services/fileSystem.py --> TreeNode tree --> features/explorer.py
                         (reads the disk with os)                      (Back, Forward, display)
```

### 1. Scanner (`fileSystem.py`)
`scanFolder(path)` returns `(root, skipped)`.
- Creates one `TreeNode` per file and folder, using `os.scandir`.
- The root's name is the full path with `/` (so `path()` gives real locations).
- **Shortcuts (symbolic links and junctions) are not followed.** They are listed in `skipped`. Following one could count a folder twice or loop forever.
- **Anything unreadable is skipped and reported**, for example a locked file or a folder with no permission. The scan continues. One bad file never stops everything.
- `os` is used only in `services/`: here, and in `storage.py` for saving data. After the scan the features only use our own tree.

### 2. Explorer (`explorer.py`)
| Method | What it does |
|---|---|
| `scanFolder(path)` | scan, run `calculateFolderSize`, show the root, clear Back and Forward |
| `rescan()` | scan the same folder again (the Rescan button) |
| `refreshSizes()` | recalculate sizes after files are moved or deleted |
| `forgetFolder(removed)` | take a deleted folder out of Back and Forward (called by `AppState.onRemoved`) |
| `openFolder(name)` | go into a folder. Returns `False` if it is missing or is a file |
| `goBack()` / `goForward()` | move along the history. Return `False` if there is nowhere to go |
| `canGoBack()` / `canGoForward()` | for enabling or greying the buttons |
| `displayTree()` | text lines for the current folder (the window will show this) |

## How Back and Forward work (two stacks)
```
open "docs":      back = [root]            forward = []             current = docs
open "deep":      back = [root, docs]      forward = []             current = deep
Back:             back = [root]            forward = [deep]         current = docs
Back:             back = []                forward = [deep, docs]   current = root
Forward:          back = [root]            forward = [deep]         current = docs
open "empty":     back = [root, docs]      forward = []             current = empty   <- forward cleared
```
Opening a new folder clears Forward, because the old forward path no longer makes sense. This is how a browser behaves.

**When a folder is deleted**, `forgetFolder` takes it, and every folder inside it, out of both stacks. To test "inside" it walks up through `parent`.
If the folder on screen was deleted, we go to the most recent folder left in Back, or to the root if there is none.
Repeats are dropped too, so a click on Back always shows a different folder. Cost: O(h * depth) for h folders in the history.

## Costs
| Operation | Speed |
|---|---|
| Scan | O(n) for n files and folders |
| Folder sizes | O(n), post-order |
| Open, Back, Forward | O(1) for the stacks. `openFolder` is O(k) to find the child among k children |
| Rescan | O(n) |

## Things to know
- **The scan is the slow part**, because it reads the disk. The window must run it off the main thread so it does not freeze. (We do that when we build the window.)
- **Folder sizes are totals of the files inside**, not the space the folder itself takes on disk.
- `skipped` is a list of `(path, reason)`. Show it to the user so nothing is hidden.

## Viva questions
- *Why two stacks for Back and Forward?* The most recent folder is the first one to go back to (last in, first out). The second stack remembers where Back came from.
- *Why clear Forward when you open a new folder?* The old forward path no longer makes sense, like a browser.
- *Why not follow shortcuts?* They can point back up the tree, so the scan could loop forever or count files twice.
- *What if a file is locked?* It is skipped and listed. The rest of the scan finishes.
- *Why do only `fileSystem.py` and `storage.py`, both in `services/`, use `os`?* So the rest of the project works on our own structures and stays easy to test.
