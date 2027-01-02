# Progress record

For the next Claude Code session. Everything here was checked in the code.

## Stages
- **Stage 0 (done):** `.gitignore`; `tools/makeSampleFolder.py` (builds `demo_folder/` from `sample_folder/`); `Explorer.forgetFolder`, called by `AppState.onRemoved`; drive root paths such as `C:/` work in `cleanPath`, `fillFolder` and `TreeNode.path`. Tests: 214 passed, 1 skipped.
- **Stage 1 (done):** `core/queue.py`, `tests/testQueue.py` (11 tests), `docs/11Queue.md`. Tests: 225 passed, 1 skipped.
- **Stage 2 (done):** disk operations in `services/fileSystem.py`, `services/storage.py`, `nameProblem` in `algorithms/fileNames.py`, `docs/12DiskAndStorage.md`. Tests: 287 passed, 2 skipped (new: `tests/testFileOperations.py`, `tests/testStorage.py`, 8 in `tests/testFileNames.py`). A real move from C: to D: was also tried by hand. 
- **Stage 3 (done):** the bin of Feature 5: `features/safeDelete.py`, `tests/testSafeDelete.py`, `docs/13SafeDelete.md`, small additions in `services/fileSystem.py`, `state.bin` in `AppState`. Tests: 406 passed, 2 skipped.
- **Stage 4 (done):** moving, renaming, new folders, undo, groups and history: `features/fileActions.py`, `tests/testFileActions.py` (314 tests), `docs/14UndoHistory.md`, `state.history` in `AppState`, `CopyStayedError` in `services/fileSystem.py`. The backend of Feature 5 is complete. Tests: 720 passed, 2 skipped.
- **Stage 5 (done):** the six sorts and the speed comparison: `algorithms/sortPairs.py`, `mergeSort.py`, `radixSort.py`, `quickSort.py`, `simpleSorts.py`, `features/organizer.py` (the comparison only), `preciseTime` in `services/fileSystem.py`, `docs/15Sorting.md`. Tests: 820 passed, 2 skipped (100 new, in `testMergeSort`, `testRadixSort`, `testQuickSort`, `testSimpleSorts` and `testOrganizer`).
- **Stage 6 (done):** the backend of auto-organize: rules, preview and organizing in `features/organizer.py`, `monthOf` and `namesIn` in `services/fileSystem.py`, `newName` and `removeNewFolder` in `features/fileActions.py`, `docs/16AutoOrganize.md`. Tests: 915 passed, 2 skipped (95 new).
- **Stage 7 (done):** the graph and its algorithms: `core/graph.py`, `algorithms/graphAlgorithms.py`, `docs/17Graph.md`. Tests: 949 passed, 2 skipped (34 new, in `testGraph` and `testGraphAlgorithms`).
- **Stage 8 (done):** the backend of the dependency check: `algorithms/linkFinder.py`, `features/dependencyCheck.py`, `readText` in `services/fileSystem.py`, `state.links` in `AppState`, the warnings in `previewOrganize`, `docs/18DependencyCheck.md`. Tests: 1128 passed, 2 skipped (179 new, in `testLinkFinder`, `testDependencyCheck`, `testOrganizer` and `testFileOperations`).
- **Stage 9 (done):** the backend of the Cleanup Advisor: `features/cleanupAdvisor.py`, `docs/19CleanupAdvisor.md`. `buildGraph` and `findAffectedFiles` now sort the files by path, so a warning names the same file on every computer. Tests: 1198 passed, 2 skipped (70 new: 69 in `testCleanupAdvisor`, 1 in `testDependencyCheck`). The backend of Features 5 to 8 is complete.

- **Window (done, by Ayesha):** `main.py`, `ui/mainWindow.py`, `ui/explorerPage.py`, `ui/spacePage.py`, `ui/display.py`, `tests/testWindow.py` (35 tests), `docs/20Window.md`. Pages for Features 1 to 4 are finished. Tests: 1233 passed, 2 skipped. One test helper was fixed: `makeJunction` in `tests/testFileOperations.py` now passes backslash paths to `mklink`.
- **Stage 10 (done):** deleting in the window: `ui/deleteFlow.py`, `ui/confirmDialog.py`, the bar with Move to bin on both pages, the Undo button, `danger` and `dangerQuiet` in `ui/theme.py`, `docs/21DeleteScreens.md`. Fixed: the tables kept the selected row number after they were filled again, so another file was selected. Tests: 1271 passed, 2 skipped (38 new, in `tests/testDeleteFlow.py`). 
- **Stage 11 (done):** the bin, the history, rename, move, new folder and the theme button: `ui/binPage.py`, `ui/changeFlow.py`, `ui/changeDialogs.py`, `docs/22BinAndChanges.md`. Fixed: in the smallest window the last columns of the explorer table were cut off. Tests: 1355 passed, 2 skipped (84 new, in `tests/testTheme.py`, `tests/testBinPage.py` and `tests/testChangeFlow.py`).
- **Stage 12 (done):** the pages for auto-organize and for the sort comparison: `ui/organizePage.py`, `ui/sortPage.py`, `docs/23OrganizeAndSortPages.md`. `makeTable`, `fillRow` and `makeTableCard` moved from `ui/binPage.py` to `ui/widgets.py`. Tests: 1411 passed, 2 skipped (56 new: 39 in `tests/testOrganizePage.py`, 17 in `tests/testSortPage.py`).
- **Stage 13 (done):** the page of the Cleanup Advisor: `ui/advisorPage.py`, `TickDelegate` in `ui/widgets.py`, the tick boxes and the disabled button of the yellow card in `ui/theme.py`, `docs/24AdvisorPage.md`. Tests: 1455 passed, 2 skipped (44 new, in `tests/testAdvisorPage.py`). `tests/testOrganizePage.py` and `tests/testSortPage.py` now find their page with `window.stack.indexOf(page)` and not with a row number, so a new page does not break them. Only the list of page names in `testThePagesDoNotMakeTheWindowHigher` needs every new page.
- **Stage 14 (done):** the page for the links: `ui/linksPage.py`, `ui/linksPicture.py`, `docs/25LinksPage.md`. `shortFolder` moved from `ui/advisorPage.py` to `ui/display.py`. Tests: 1498 passed, 2 skipped (43 new, in `tests/testLinksPage.py`). **All pages of the plan exist now.**
- **Stage 15 (done):** `README.md`, `docs/pictures/`, the demo script `docs/26Demo.md`, `tests/testDemo.py` (the whole demo with the real buttons, and Undo after the app was closed), `tests/testProjectRules.py` (the rules of section 2 of the plan, read with `ast`). Sentences that were out of date were corrected in the notes 11, 13, 15 and 19 and in this file. No code of the app was changed. Tests: 1526 passed, 2 skipped (28 new: 2 in `testDemo`, 26 in `testProjectRules`).

- **Dijkstra (done):** our teacher asked for it. `dijkstra` in `algorithms/graphAlgorithms.py`, used by `findAffectedFiles`, so the warning shows the worst damage first and not the nearest file. Tests: 1533 passed, 2 skipped (7 new: 4 in `testGraphAlgorithms`, 3 in `testDependencyCheck`).

**All stages are done.** The boxes in `docs/finalPlan.md` are ticked by the team.

The skipped tests are `testSymbolicLinkIsNotFollowed` and `testOtherDriveKeepsALinkAsALink`: Windows does not allow symbolic links on this account.

**2027-01-02, new look:** the window has tabs, a strip of picture buttons, a tree of all folders, and a new first page called Overview. Added `features/spaceOverview.py`, `ui/overviewPage.py`, `ui/sidePanel.py`, `ui/spaceCharts.py`, and `goTo(folder)` in `Explorer`. Choose folder and Rescan are now at the left. All other pages work as before. See `20Window.md`.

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
- `features/fileActions.py` (all take `state` first, load the history first, and call the hooks themselves):
  - `loadHistory(state)`: messages for the user. The window must call it at the start, like `loadBin`.
  - `renameFile(state, node, newName)`, `moveFile(state, node, folder, keepBoth=False, newName=None)`: return nothing. Read the new name from `node.name`. With `newName` the file gets exactly this name, or `ValueError` if it is taken.
  - `createFolder(state, folder, name)`: returns the new node.
  - `removeNewFolder(state, node)`: takes back a `createFolder` if it is the newest action and the folder is empty. `True` if removed.
  - `deleteFile(state, node)`: returns the `BinItem`. Use this and not `moveToBin`, or the delete cannot be undone.
  - `startGroup(state, label)`, `endGroup(state)`: use `try` and `finally`, because undo is refused while a group is open.
  - `recordAction(state, action)`: only for work that is not done by the functions above. They record by themselves.
  - `undo(state)`: returns an object with `label`, `undone` and `problems`, a list of `(path, reason)`.
  - `canUndo(state)`, `viewHistory(state)` (newest first), `formatHistory(state)`.
- The sorts, all as `sortName(items, key)`. They return a new list, ascending, and call `key` once per item:
  - `mergeSort` (stable, any key), `radixSort` (stable, whole numbers only), `quickSort`, `bubbleSort`, `insertionSort`, `selectionSort`. The last three are in `algorithms/simpleSorts.py`.
  - `radixSort` raises `TypeError` for a decimal, a text, `True` or `False`. For dates use `int(node.modified)`.
- `features/organizer.py`:
  - `makeNumbers(count, order)`: `order` is `"random"`, `"sorted"` or `"reversed"`, otherwise `ValueError`.
  - `compareSortPerformance(numbers)`: a list of `SortResult` (`name`, `seconds`, `complexity`, `sameOrder`), fastest first. `ValueError` for more than 5,000 numbers.
  - `formatSortResults(results)`: lines of text.
  - `makeRules()`, `folderForType(rules, name)`, `folderForDate(node)`.
  - `previewOrganize(state, folder, mode)`: `mode` is `"type"` or `"date"`. Returns an `OrganizePreview` (`folder`, `mode`, `moves`, `newFolders`, `leftOut`, `namesOnDisk`). Can also raise `OSError` if the folder cannot be read.
  - `PlannedMove`: `node`, `folderName`, `newName`, `isRenamed`, `warning`.
  - `formatPreview(preview)`: lines of text.
  - `organizeByType(state, preview)`, `organizeByDate(state, preview)`: return an object with `moved` and `problems`, a list of `(path, reason)`. `ValueError` if anything changed since the preview.
- `services/fileSystem.py`: `monthOf(modified)` gives `2026-12` or an empty text. `namesIn(path)` gives the names in a folder, or `[]` if it does not exist.
- `preciseTime()` in `services/fileSystem.py`: only for measuring how long something takes. It is not a date.
- `core/graph.py`, class `Graph` (nodes are texts): `addNode(f)`, `addEdge(a, b)` ("a uses b"), `removeNode(f)`, `hasNode(f)`, `nodes()` (hash map order), `uses(f)`, `usedBy(f)` (copies, `ValueError` for an unknown node), `nodeCount`, `edgeCount` (attributes).
- `algorithms/graphAlgorithms.py`: `breadthFirst(start, nextOf)` gives `Reached` objects (`node`, `steps`, `cameFrom`) without `start`. `dijkstra(start, nextOf, costOf)` gives `Way` objects (`node`, `cost`, `steps`, `cameFrom`) without `start`, cheapest first, and raises `ValueError` for a negative cost. `depthFirst(start, nextOf)` gives nodes, `start` first. `nextOf` is `graph.uses` or `graph.usedBy`. `deleteOrder(graph)` returns `(order, stuck)`. `findLoops(graph)` returns a list of lists of nodes.
- `algorithms/linkFinder.py`: `pythonImports(text)`, `webLinks(text)`, `markdownLinks(text)` give raw targets. `cleanTarget(target)` gives a relative path or an empty text.
- `services/fileSystem.py`: `readText(path)`. `ValueError` above 5 MB, `OSError` if it cannot be opened.
- `features/dependencyCheck.py` (all take `state` first and build the graph if needed. `ValueError` for a node that is not in the open folder):
  - `formatWarning(state, node)`: lines for the dialog, empty if all is fine. The window calls it before `deleteFile`, which does not check by itself.
  - `findAffectedFiles(state, node)`: `AffectedFile` objects (`node`, `cost`, `steps`, `through`), lowest cost (worst) first. `node` can be a folder.
  - `extractLinks(state, node)`, `findCycles(state)`, `safeDeleteOrder(state)` (`(order, stuck)`): tree nodes.
  - `showLinks(state, node)`: an object with `node`, `uses`, `usedBy`. `usedByText(state, node)`, `formatLinks(state, node)`, `formatCycles(state)`: text.
  - `state.links`: `graph`, `isReady`, `problems` (list of `(path, reason)`). Read them only after one of the functions above, because the hooks only set `isReady` to `False`.
- `tests/sortChecks.py`: the checks that the four sort test files share. It has no tests of its own.
- `features/cleanupAdvisor.py`:
  - `suggestCleanup(state, targetSize)`: a `CleanupPlan` (`targetSize`, `suggestions`, `total`, `isReached`, `skipped`, `notes`). A `Suggestion` has `node`, `path`, `size`, `modified`, `score`, `reasons`, `group`. `showReasons(plan)`: lines of text.
  - `acceptSuggestions(state, plan, chosen)`: `chosen` are the ticked `Suggestion` objects. Returns `moved`, `movedSize`, `problems`. `ValueError` if it cannot start, and then nothing has moved. A plan works once.
- `CopyStayedError` in `services/fileSystem.py`: the `OSError` of `movePath` when a folder was fully copied to another drive, but the original could not be fully deleted.
- `AppState(recentLimit=10, binLimit=50, historyLimit=100)`: `state.bin` is a `Bin`, empty until `loadBin`. `state.history` is a `History`, empty until `loadHistory`.
- `algorithms/fileNames.py`: `nameProblem(name)` returns `""` if the name is allowed, or a short reason.
- `services/storage.py`: `saveData(fileName, data)` and `loadData(fileName)`, which returns `(data, problem)`. `fileName` is a plain name such as `bin.json`. Both raise `ValueError` for a bad `fileName`.

## Window interface (`ui/mainWindow.py`)
- `MainWindow.state` (the one `AppState`), `addPage(title, page)`, `refresh()`, `selectedNode()`, `runInBackground(text, work, whenDone)` (one job at a time, returns `False` if busy), `showError(text)`, `showLines(title, lines)`, `openNode(node)`, `isBusy()`, `startUp()`.
- `MainWindow.askUser(title, message, items, warnings, yesText, isDanger=True)`: `True` only for the yes button. With `isDanger=False` that button is not red. `items` is a list of `(name, folder, sizeText)`. `undoLast()`: what the Undo button does.
- `ui/deleteFlow.py`: `startDelete(window, node)`, `makeRoom(window, count, whenReady)`. `whenReady` is not called if the user says no or if it fails. `makeRoom` can raise `ValueError` if `count` is more than the bin holds.
- `ExplorerPage.extraLayout`, `SpacePage.extraLayout`: the row for buttons. `selectionBar` is in it. Both pages have `selectedNode()`, `None` after every `refresh()`.
- `ui/widgets.py`: `SelectionBar` (`showNode(node)`, `label`, `button`), `ShortLabel` (`showText(text)`, `fullText`).
- `MainWindow.askName(title, oldName, isFolder, yesText)`, `askFolder(title, node)`: the answer or `None`. The tests replace them, like `askUser`.
- `MainWindow.applyTheme(isDark)`, `switchTheme()` (what the button does), `loadTheme()` (called by `startUp`). The choice is in `appData/settings.json`: `{"theme": "dark"}` or `"light"`.
- `ui/deleteFlow.py`: `checkLinks(window, node, whenChecked)` runs the check of the links in the background and calls `whenChecked(isNeeded, lines)`. `warningLines(node, isNeeded, lines)` puts the heading above them.
- `ui/changeFlow.py`: `startRename(window, node)`, `startMove(window, node)`, `startNewFolder(window, folder)`.
- `ui/binPage.py`: `BinPage` with `selectedItem()`, `None` after every `refresh()`.
- `ui/organizePage.py`: `OrganizePage` with `preview` (the shown `OrganizePreview`, or `None`) and `groups` (its moves, one list for each target folder). `window.organizePage`.
- `ui/advisorPage.py`: `AdvisorPage` with `plan` (the shown `CleanupPlan`, or `None`), `ticks` (`True` or `False` for each suggestion), `chosen()`, and `getSuggestions(targetSize)` in bytes. `window.advisorPage`.
- `ui/linksPage.py`: `LinksPage` with `result` (the shown `LinksResult`, or `None`), `nodes` (the node of every row), `selected` (a node or `None`), `selectFile(node)`. `collectLinks(state)` makes a `LinksResult` in the worker thread. `window.linksPage`.
- `ui/linksPicture.py`: `LinksPicture` with `showFile(links, shown)`, the signal `fileClicked(node)`, and `boxes`, a list of `Box` (`area`, `node`, `text`, `side`, `tip`, `isBoth`). `node` is `None` for "and 7 more".
- `ui/sortPage.py`: `SortPage` with `results`, the `SortResult` list of the last comparison. It stays after `refresh()`. `window.sortPage`.
- `ui/widgets.py`: `makeTable(titles, widths)`, `fillRow(table, row, values, numberColumn)`, `makeTableCard(title, hint, table, buttons)`, `markRow(table, row, color)` (the table needs a `MarkDelegate`), `TickDelegate(parent)` (for a column with tick boxes), `makeChoices(parent, texts)` (a `QButtonGroup`, `checkedId()` is the chosen place).
- `ui/display.py`: `timeText(seconds)`, `placeText(item)`, `shortFolder(folder, rootPath)`. `ShareBarDelegate(parent, window)` takes the window now, not the colours.
- `SpacePage.forgetDuplicates()`: `undone` and a restore call it, because a copy can be back that the old search does not know.
- How to add a page: `docs/20Window.md`.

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
- When undo gives a file another name, older actions are followed back in time, through renamed folders, up to the action that gave the file that name. Reason: before that, the name belonged to another file.
- When an action cannot be undone because of a disk error, older actions of the group on the same path wait too. Reason: undoing them first would break the order.
- A folder that holds `appData/` cannot be moved or renamed. Reason: the app would lose its bin and its history.
- The sorts work on pairs of key and item. Reason: `key` is called once per item, and the list of the caller cannot change.
- Quick sort recurses only into the shorter part. Reason: a test with a worst-case list of 2,000 items goes past the recursion limit otherwise.
- The preview keeps the names on the disk (`namesOnDisk`). Reason: a file that another program added is not in the tree, but it must still stop the run.
- When the first file of a new folder fails, the folder is removed at once, not at the end. Reason: `createFolder` is then still the newest action, so it can leave the history too.
- Loops are found with BFS, not with Tarjan. Reason: we did not study Tarjan. `stuck` of `deleteOrder` also holds files that a loop uses, so only `findLoops` tells what is in a loop.
- For a folder, Dijkstra starts at a point that is not a file and leads to all deleted files with cost 0. Reason: one search is enough.
- The cost of a link depends on the file that has the link: `.py` 1, `.html` 2, `.md` 5, lower is worse. Reason: broken code is worse than a dead link in a note. The three numbers are at the top of `features/dependencyCheck.py`.
- A `<!--` that never ends is not a comment. Reason: a warning too many is better than a missing one.
- In the Advisor, a file that another program deleted still counts as a user until the next scan. Reason: it may only have been renamed, and only a scan can tell.

- The window looks at `findAffectedFiles` to know if other files need the deleted one. Reason: `formatWarning` also gives a line if some files could not be read.
- Rename and Move ask for the name or the folder first and show the link warning after it. Reason: Rename anyway can then do the work at once.
- If some files could not be read, but no file is known to need the item, a rename or a move does not ask. Reason: both can be taken back with Undo.
- A saved theme that cannot be used gives a line in the status bar and no box. Reason: it is not important enough to stop the user at the start.
- A click on By type or By month drops the preview. Reason: the cards would show the other way of organizing.
- After a No the preview stays. Reason: nothing has changed, so it is still right.
- The line about files that could not be read is shown only if the preview has moves. Reason: without moves `previewOrganize` does not ask for the links, so `state.links.problems` can be old.
- The text under the sort comparison depends on the chosen order and not on the times. Reason: times change from run to run.
- `startUp` reads the bin and the history separately. Reason: if one fails, the messages of the other are still shown, and Undo still works.

- The Advisor page checks the choice before the question and before making room. Reason: `makeRoom` deletes old items forever, and that must not happen for a cleanup that the backend refuses. It also asks `hasOtherCopy`, because the user can delete the other copy after the plan was made.
- The plan of the Advisor stays after `refresh()` if every suggested file is still at its place. Reason: a failed job or the theme button must not cost the user a reviewed list.
- A plan without suggestions is dropped at every `refresh()`. Reason: it has no ticks to lose, and an Undo can make "Nothing to suggest" wrong.
- The folder column of the Advisor starts below the open folder, and the tooltip has the full path. Reason: full paths were cut off so much that they said nothing.
- The Links page asks `formatWarning` only for the selected file. Reason: for all of 1,500 files it would take from 2 seconds to about 9 minutes, depending on the links.
- A file on both sides of the picture comes first in its column. Reason: it must not hide in "and 7 more".
- A double click in the picture goes one file further, not two. Reason: the second click would hit a box of the new picture.

- `tests/testDemo.py` makes its folder of 200 MB once, and again only if a test changed it. Reason: making it takes about a second, and each test must still work alone.
- In the picture of the Organize page, the label with the folder shows only the part from `demo_folder`. Reason: the app shows the full path, and the repository can be seen by others.

## Do not change
- The comparison with `is` in `LinksPage.resultFits`: a delete warning can build the graph again, and then `isReady` is `True` for a new graph.
- The check of `resultFits` in `LinksPage.rowSelected`: without it an old result could read files in the main thread.
- The order in `AdvisorPage`: check, ask, make room, move.
- `blockSignals` in `AdvisorPage.fillTable`: without it, filling the table overwrites the ticks.
- The checks of `state.bin.loaded` and `state.history.loaded` in `BinPage.refresh`: without them the messages of `loadBin` and `loadHistory` are lost.
- `OrganizePage.showPreview` never calls `window.refresh()`: `refresh()` drops the preview, so it would vanish at once.
- `MarkDelegate` paints the background of a marked row before the cell: the style sheet hides a normal cell background.
- `ShareBarDelegate` keeps the window, not the `Colors` object: after a change of the theme the old object has the old colours.
- The check of `state.history.loaded` in `showUndo`: without it `refresh()` loads the history before `startUp()`, and its messages are lost.
- `clearSelection` and `setCurrentCell(-1, -1)` where the tables are filled, and the check of `selectedItems` in `selectedNode`: without them Move to bin could offer a file that nobody chose.
- The order in `moveToBin` (record, file, tree) and `restoreFile` (file, record, tree): a crash is safe only in this order.
- The order in `fileActions.py`: history, disk, tree. In undo, `renameInPast` saves the corrected paths before the file moves.
- `DoublyLinkedList.addBack`, `removeFront`, `clear`, `toList` and `head`: `Queue` is built on them.
- The method names of `Queue`: they match section 6 of `docs/finalPlan.md`.
- The `forgetFolder` call in `AppState.onRemoved`: without it, Back and Forward can open a deleted folder.
- The bin check in `deleteForever`. `removeAll` in the same file has no check, so features must never call it.
- The order in `moveByCopy`: copy everything, then delete the original.
- `<=` in `merge` in `algorithms/mergeSort.py`: with `<` merge sort is not stable any more.
- Merge sort as the first entry of `allSorts` in `features/organizer.py`: the other sorts are checked against it.
- `isSamePreview` in `features/organizer.py` also compares `warning`. So warnings must be filled inside `previewOrganize`, or every run is refused.
- In `graphAlgorithms.py`, ask for the list of a node once per search: `uses` and `usedBy` copy it, so asking again breaks O(V + E).
- The check of `rootPath` in `makeReady`: undo can rename the open folder itself, and no hook is called for that.
- The `appDataFolder` fixtures in the new tests: without them the tests would write in the real `appData/`.

## For the window
- **At the start:** call `loadBin(state)` and `loadHistory(state)` before anything else of Features 5 to 8, and show their messages.
- **Outside the main thread, one at a time (`AppState` has no lock):** `scan`, `rescan`, `findDuplicates`, `formatWarning` and the other questions about links, `previewOrganize`, `organizeByType`, `organizeByDate`, `suggestCleanup`, `acceptSuggestions`, `undo`, `emptyBin`. Suggesting from 600 small files took 0.9 seconds, accepting 50 of them 0.3 seconds.
- **Delete:** `formatWarning`, show it, make room, `deleteFile`. **Make room:** `itemsToRemoveFor(state, count)`, show the items, and after the user confirms `removeOldest` once for each.
- **Organize:** `previewOrganize`, `formatPreview`, the user confirms, `organizeByType` or `organizeByDate`, show `problems`.
- **Cleanup:** `suggestCleanup`, show the plan, the user unticks, `checkChosen`, `checkUsers` and `hasOtherCopy`, ask, make room for `len(chosen)`, `acceptSuggestions`, show `problems`.
- **Links:** `safeDeleteOrder`, `findCycles`, and `showLinks` for each file, in one job. Read `state.links` only after it.

## Open issues
- With 1,500 linked files, every `refresh()` takes about 1 second to fill the table of the Links page, also when another page is open. Selecting a file in a loop of about 1,400 files took 0.5 seconds.
- If another program changes the ticked files after the plan and the bin is full, old items can be deleted forever for files that then stay. The early check looks at the links and the other copies, not at the ticked files on the disk.
- If two of three copies are ticked and the third one is deleted after the plan, the early check does not notice it, because each ticked copy still sees the other one. The last copy stays, but with a full bin one old item too many is deleted forever.
- The links inside other files are not corrected after a rename or a move. The window only warns. It also does not warn about the links inside the moved file itself, because `findAffectedFiles` finds only the files that need it.
- If a restore worked but `bin.json` could not be saved, the error is shown and the tables are right, but an old duplicate search is not forgotten.
- If the bin is full and another program removes the file after the question, the oldest item is already deleted forever when the error comes, because room is made first.
- The first question after a scan reads all code, web and Markdown files. 600 new small files took 4 seconds on this computer, almost all of it for opening them. The window does it in the background.
- A file that was locked when the graph was built is tried again only after the next change or scan.
- The preview of auto-organize also warns if both files go to the same folder, where the link between them would still work.
- Auto-organize moves only files that the tree knows. A file that another program added after the scan is not in the preview until the next scan.
- `docs/finalPlan.md` tells us to call `syncAfterChange`, but no such function exists. The real hooks are `onAdded`, `onRemoved`, `onRenamed` and `onMoved` on `AppState`.
- `movePath` does not call `nameProblem`. The code that takes a new name from the user must call it first. `renameFile`, `moveFile` and `createFolder` do this with `checkName`.
- `binPath` adds the ID to the name, so a name of about 253 characters or more passes the Windows limit of 255 and cannot go to the bin.
- If the app stops while a folder is copied from or to another drive, an incomplete copy can stay. The original is still complete.
- Two windows of the app at the same time would each save their own `bin.json`. Nothing prevents that.
- If `bin.json` is damaged, `nextId` comes from the files in the bin only, so an ID of an item that already left can be used again.
- If the user restores an item from the bin list and it comes back under another name, older actions in the history are not corrected, because `restoreFile` does not know the history.
- Undo knows a file only by its path. If another program puts a different file at that path, undo moves that one.
- An action that keeps failing on the disk stays on top, and the older groups cannot be undone before it.
- The history is written again after every action, so a group of many files costs O(n) for each file. Organizing 200 files took 1 second and 600 files 6.7 seconds. The window does it in the background.
- `findLoops` is slow when a loop uses a long chain of files: 200 files took 1 second and 400 files 4.5 seconds. Every file of the chain is stuck and needs two BFS runs.
