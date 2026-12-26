# Progress record

For the next Claude Code session. Everything here was checked in the code.

## Stages
- **Stage 0 (done):** `.gitignore`; `tools/makeSampleFolder.py` (builds `demo_folder/` from `sample_folder/`); `Explorer.forgetFolder`, called by `AppState.onRemoved`; drive root paths such as `C:/` work in `cleanPath`, `fillFolder` and `TreeNode.path`. Tests: 214 passed, 1 skipped.
- **Stage 1 (done):** `core/queue.py`, `tests/testQueue.py` (11 tests), `docs/11Queue.md`. Tests: 225 passed, 1 skipped.
- **Stage 2 (done):** disk operations in `services/fileSystem.py`, `services/storage.py`, `nameProblem` in `algorithms/fileNames.py`, `docs/12DiskAndStorage.md`. Tests: 287 passed, 2 skipped (new: `tests/testFileOperations.py`, `tests/testStorage.py`, 8 in `tests/testFileNames.py`). A real move from C: to D: was also tried by hand. 
- **Stage 3 (done):** the bin of Feature 5: `features/safeDelete.py`, `tests/testSafeDelete.py`, `docs/13SafeDelete.md`, small additions in `services/fileSystem.py`, `state.bin` in `AppState`. Tests: 406 passed, 2 skipped. Not built: moving, renaming, undo and history. No window calls the bin yet.

The skipped tests are `testSymbolicLinkIsNotFollowed` and `testOtherDriveKeepsALinkAsALink`: Windows does not allow symbolic links on this account.

## Interfaces added
- `core/queue.py`, class `Queue`: `enqueue(item)`, `dequeue()`, `peek()`, `isEmpty()`, `clear()`, `toList()` (front to back), `size` (attribute), `len(queue)`.
  `dequeue()` and `peek()` raise `IndexError("queue is empty")` when it is empty.
- `features/explorer.py`: `Explorer.forgetFolder(removed)`. `AppState.onRemoved(node)` already calls it, so do not call it again.
- `tools/makeSampleFolder.py`: `makeSampleFolder(source, target)` deletes and rebuilds `target`, and returns the special files missing from `source`. Run `python tools/makeSampleFolder.py` to make `demo_folder/`.
- `services/fileSystem.py` (paths come back with forward slashes):
  - `appDataFolder`: full path of `appData/`. Read it as `fileSystem.appDataFolder`, do not import the name.
  - `pathExists(path)`: also `True` for a link whose target is gone.
  - `movePath(oldPath, newPath)`: returns nothing. Raises `FileNotFoundError`, `FileExistsError`, `ValueError` (folder into itself), or the `OSError` of the system.
  - `makeFolder(path)`: `True` if created, `False` if it was already a folder. The parent must exist.
  - `removeEmptyFolder(path)`: `True` if removed. `False` if not empty, missing, a file or a link.
  - `binPath(binId, name)`: returns `appData/bin/<binId>_<name>` and creates the bin folder. Raises `ValueError` for a slash in the name.
  - `deleteForever(path)`: raises `ValueError` outside `appData/bin`, `FileNotFoundError` if missing.
  - `scanFolder` now raises `ValueError` for `appData/` or a folder inside it, and leaves `appData/` out of other scans.
  - `currentTime()`: seconds, as a number.
  - `freePath(path, isFolder=None)`: `path` or the first free `name (1).ext`. Pass `isFolder` when you know what will be put there. Without it, it looks at what is there now.
  - `readNode(path)`: returns `(node, skipped)`. The node has only its last name and no parent. Folder sizes are not worked out. Raises `OSError` for a link.
  - `listBin()`: names in `appData/bin`, in no special order. Does not create the folder.
  - `partsInside(path, folder)`: the names from `folder` down to `path`, spelled as on the disk, or `[]` if it is not inside.
- `features/safeDelete.py` (all take `state` first, and all load the bin first):
  - `loadBin(state)`: messages for the user. The window must call it at the start and show them: if another function loads the bin first, the messages are lost.
  - `moveToBin(state, node)`: returns the `BinItem`. `ValueError` when the bin is full.
  - `restoreFile(state, binId)`: returns the path. It can differ from `originalPath`.
  - `itemsToRemoveFor(state, count)`, `removeOldest(state)`, `getBinItems(state)`, `formatBin(state)`.
  - `emptyBin(state)`: returns `(freedBytes, problems)`, with `problems` a list of `(path, reason)`.
  - They call the hooks and change the tree themselves, so do not call the hooks again.
- `AppState(recentLimit=10, binLimit=50)`: `state.bin` is a `Bin`, empty until `loadBin`.
- `algorithms/fileNames.py`: `nameProblem(name)` returns `""` if the name is allowed, or a short reason.
- `services/storage.py`: `saveData(fileName, data)` and `loadData(fileName)`, which returns `(data, problem)`. `fileName` is a plain name such as `bin.json`. Both raise `ValueError` for a bad `fileName`.

## Decisions
- Import the queue as `from core.queue import Queue`, and run everything from the project root. Reason: Python has its own `queue` module, and running a script that sits inside `core/` would make ours hide it.
- `enqueue` returns nothing, not the list node. Reason: a queue only removes from the front. Code that must remove from the middle should use `DoublyLinkedList` directly.
- `demo_folder/` is not in Git. Reason: it holds large files, and Git does not keep file dates, so it is made again when needed.
- When a folder is moved to another drive and the original cannot be fully deleted, the copy stays and `movePath` raises. Reason: part of the original may be gone. After this error both paths can exist.
- A folder with a junction inside is not moved to another drive. Reason: Python would copy what is behind the junction.
- `loadData` raises if the file cannot be opened. Reason: a locked file is not damaged, and going on with empty data would replace it at the next save.
- `deleteForever` refuses a link that leads out of the bin. A link inside a deleted folder is removed, and its target stays.
- Bin files without a record become the newest items, with the time of loading as `deletedAt`. Reason: they are then the last to be deleted forever.
- When a restore worked but `bin.json` cannot be saved, the tree is updated and the error is raised. Reason: the file is back, and `loadBin` drops the old record.
- When the file of an item is already gone, `removeOldest` and `emptyBin` just drop the record. Reason: a full bin would be stuck.

## Do not change
- The order in `moveToBin` (record, file, tree) and `restoreFile` (file, record, tree): a crash is safe only in this order.
- `DoublyLinkedList.addBack`, `removeFront`, `clear`, `toList` and `head`: `Queue` is built on them.
- The method names of `Queue`: they match section 6 of `docs/finalPlan.md`.
- The `forgetFolder` call in `AppState.onRemoved`: without it, Back and Forward can open a deleted folder.
- The bin check in `deleteForever`. `removeAll` in the same file has no check, so features must never call it.
- The order in `moveByCopy`: copy everything, then delete the original.
- The `appDataFolder` fixtures in the new tests: without them the tests would write in the real `appData/`.

## Open issues
- `docs/finalPlan.md` tells us to call `syncAfterChange`, but no such function exists. The real hooks are `onAdded`, `onRemoved`, `onRenamed` and `onMoved` on `AppState`.
- The PyQt window is not built: `ui/` holds only `__init__.py`.
- `movePath` does not call `nameProblem`. The code that takes a new name from the user must call it first.
- `binPath` adds the ID to the name, so a name of about 253 characters or more passes the Windows limit of 255 and cannot go to the bin.
- If the app stops while a folder is copied from or to another drive, an incomplete copy can stay. The original is still complete.
- Two windows of the app at the same time would each save their own `bin.json`. Nothing prevents that.
- If `bin.json` is damaged, `nextId` comes from the files in the bin only, so an ID of an item that already left can be used again.
