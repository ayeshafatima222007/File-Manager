# Progress record

For the next Claude Code session. Everything here was checked in the code.

## Stages
- **Stage 0 (done):** `.gitignore`; `tools/makeSampleFolder.py` (builds `demo_folder/` from `sample_folder/`); `Explorer.forgetFolder`, called by `AppState.onRemoved`; drive root paths such as `C:/` work in `cleanPath`, `fillFolder` and `TreeNode.path`. Tests: 214 passed, 1 skipped.
- **Stage 1 (done):** `core/queue.py`, `tests/testQueue.py` (11 tests), `docs/11Queue.md`. Tests: 225 passed, 1 skipped.

The skipped test is `tests/testExplorer.py:97`: Windows does not allow symbolic links on this account.

## Interfaces added
- `core/queue.py`, class `Queue`: `enqueue(item)`, `dequeue()`, `peek()`, `isEmpty()`, `clear()`, `toList()` (front to back), `size` (attribute), `len(queue)`.
  `dequeue()` and `peek()` raise `IndexError("queue is empty")` when it is empty.
- `features/explorer.py`: `Explorer.forgetFolder(removed)`. `AppState.onRemoved(node)` already calls it, so do not call it again.
- `tools/makeSampleFolder.py`: `makeSampleFolder(source, target)` deletes and rebuilds `target`, and returns the special files missing from `source`. Run `python tools/makeSampleFolder.py` to make `demo_folder/`.

## Decisions
- Import the queue as `from core.queue import Queue`, and run everything from the project root. Reason: Python has its own `queue` module, and running a script that sits inside `core/` would make ours hide it.
- `enqueue` returns nothing, not the list node. Reason: a queue only removes from the front. Code that must remove from the middle should use `DoublyLinkedList` directly.
- `demo_folder/` is not in Git. Reason: it holds large files, and Git does not keep file dates, so it is made again when needed.

## Do not change
- `DoublyLinkedList.addBack`, `removeFront`, `clear`, `toList` and `head`: `Queue` is built on them.
- The method names of `Queue`: they match section 6 of `docs/finalPlan.md`.
- The `forgetFolder` call in `AppState.onRemoved`: without it, Back and Forward can open a deleted folder.

## Open issues
- `docs/finalPlan.md` tells us to call `syncAfterChange`, but no such function exists. The real hooks are `onAdded`, `onRemoved`, `onRenamed` and `onMoved` on `AppState`.
- The PyQt window is not built: `ui/` holds only `__init__.py`.
