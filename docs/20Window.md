# The main window (PyQt6)

Start it from the project folder: `python main.py`.

## How it is built
- `ui/mainWindow.py`: `MainWindow`, the toolbar, the tabs with the pages, the status bar with the total size, and the worker thread.
- `ui/sidePanel.py`: the left side. `PageStrip` has one picture button for each page, and `FolderTree` shows all folders with their sizes. Below it are the recent files.
- `ui/overviewPage.py`: the first page: space used, space that can be freed, types of files, and subfolders. See "The Overview page" below.
- `ui/spaceCharts.py`: its drawings: `PetalChart`, `FolderBlocks` and `TickStrip`.
- `ui/explorerPage.py`: Feature 1 (folder table) and Feature 2 (search box and type filter).
- `ui/spacePage.py`: Feature 3 (biggest files and duplicates).
- `ui/advisorPage.py`: Feature 8, the suggestions of the Cleanup Advisor and moving the ticked files to the bin. See `24AdvisorPage.md`.
- `ui/linksPage.py`: Feature 7, the table of all files with links in a safe order for deleting, and the loops. `ui/linksPicture.py` draws one file with its direct links. See `25LinksPage.md`.
- `ui/organizePage.py`: Feature 6, the preview of auto-organize and doing it. See `23OrganizeAndSortPages.md`.
- `ui/sortPage.py`: Feature 6, the comparison of the six sorts. See `23OrganizeAndSortPages.md`.
- `ui/binPage.py`: Feature 5, the bin with Restore and Empty bin, and the history. See `22BinAndChanges.md`.
- `ui/display.py`: turns a node into text for the "Kind" and "Modified" columns, a time into text (`timeText`), a bin item into its original folder (`placeText`), a folder into its short path below the open one (`shortFolder`), and gives each kind of file its colour (the kinds come from the organizer's rules).
- `ui/theme.py`: the colours (light and dark) and the Qt style sheet.
- `ui/widgets.py`: `makeCard`, `StatCard`, `ShortLabel` (one line, long text gets dots and a tooltip), `SelectionBar`, the bar that shows a file's share of the space, `makeTable`, `fillRow`, `makeTableCard`, `markRow` with `MarkDelegate` (a coloured row), `TickDelegate` (draws the tick in a tick box), and `makeChoices` (buttons of which one is chosen).
- `ui/confirmDialog.py`: `ConfirmDialog`, the question before a delete, before a rename or a move that breaks links, before organizing, or before a cleanup. `askUser` opens it.
- `ui/deleteFlow.py`: `startDelete` and `makeRoom`, used by the explorer page and the space page (the Advisor page uses `makeRoom` too), and `checkLinks`, which rename and move use too. See `21DeleteScreens.md`.
- `ui/changeFlow.py`: `startRename`, `startMove` and `startNewFolder`. See `22BinAndChanges.md`.
- `ui/changeDialogs.py`: `NameDialog` and `FolderDialog`. `askName` and `askFolder` open them.

The window is thin. It shows data and calls the functions in `features/`. It does no searching, sorting, hashing or disk work itself.

## One shared state
`window.state` is the only `AppState`. No page makes its own.

## Why slow work runs in a worker thread
A scan or a duplicate search can take seconds. In the main thread the window would freeze and Windows would call it "not responding". So `runInBackground` runs the work in a `QThread`.

Rules:
- One job at a time, because `AppState` has no lock. The toolbar, the left side, all pages and the recent panel are disabled while a job runs.
- The work function must never touch a widget. Only the main thread may.
- The result comes back through a signal, and `whenDone(result)` runs in the main thread.
- An error in the work is shown with `showError`, and the window is usable again. `whenDone` is not called. `refresh()` runs before the error is shown, because the job may have changed some files before it failed.
- Closing the window waits for the running job.

## What to call (for pages)
| Name | What it does |
|---|---|
| `window.state` | the shared `AppState` |
| `window.addPage(title, page)` | adds a tab and a picture button. Its picture is in `pictures` in `ui/sidePanel.py`; without one the button shows the first letter. A page is a `QWidget` made with `Page(window)`; it may have `refresh()` |
| `window.refresh()` | call after anything changed. Updates the buttons, the recent panel and every page |
| `window.showPage(page)` | brings a page to the front |
| `window.goToFolder(node)` | opens any folder of the tree. Opens the Explorer if the present page does not show the open folder |
| `explorerPage.showKind(kind)` | lists all files of one type, like "Videos", below the open folder. An empty text ends it |
| `window.selectedNode()` | the node selected on the explorer page, or `None` |
| `window.runInBackground(text, work, whenDone)` | slow work, see above. Returns `False` if a job is already running |
| `window.showError(text)` | an error box |
| `window.showLines(title, lines)` | a scrollable box of text lines |
| `window.askUser(title, message, items, warnings, yesText, isDanger=True)` | the question before a delete, a rename, a move, organizing or a cleanup. With `isDanger=False` the yes button is not red. `True` only for the yes button. `items` is a list of `(name, folder, sizeText)`, `warnings` a list of lines. Cancel is the default |
| `window.askName(title, oldName, isFolder, yesText)` | the name dialog. The new name, or `None` after Cancel. `oldName` is empty for a new folder |
| `window.askFolder(title, node)` | the folder dialog. The tree node of the chosen folder, or `None` after Cancel |
| `window.applyTheme(isDark)` | changes the whole window at once and calls `refresh()`. It does not save the choice |
| `window.undoLast()` | takes back the newest action in the background, and shows its problems |
| `startDelete(window, node)` | in `ui/deleteFlow.py`: checks the links, asks, makes room and deletes |
| `checkLinks(window, node, whenChecked)` | in `ui/deleteFlow.py`: finds in the background which files need `node`, then calls `whenChecked(isNeeded, lines)` |
| `startRename(window, node)`, `startMove(window, node)`, `startNewFolder(window, folder)` | in `ui/changeFlow.py`: ask, check the links, ask again if needed, and do it |
| `makeRoom(window, count, whenReady)` | in `ui/deleteFlow.py`: calls `whenReady()` when `count` new items fit in the bin. Asks before it deletes the oldest ones forever |
| `window.openNode(node)` | opens a file with the system program and puts it in the recent panel |
| `window.startUp()` | `main.py` calls it once: the saved theme, `loadBin` and `loadHistory`, shows their messages, and calls `refresh()` so that Undo knows the last session |

`spacePage.selectedNode()` gives the selected node of the biggest-files table or the duplicates list. Only one of the two lists has a selection at a time.

`binPage.selectedItem()` gives the selected `BinItem`, or `None`.

`advisorPage.getSuggestions(targetSize)` asks for suggestions, with the target in bytes. `advisorPage.plan` is the shown `CleanupPlan`, or `None`, and `advisorPage.ticks` has `True` or `False` for each suggestion.

`linksPage.result` is the shown `LinksResult`, or `None`, and `linksPage.selected` the node of the selected row, or `None`. `linksPage.selectFile(node)` does what a click in the picture does.

The explorer page and the space page have a row called `extraLayout`: under the table on the explorer page, under the lists on the space page. It holds the `selectionBar`, and on the explorer page also New folder, Rename and Move. More buttons can be added with `extraLayout.addWidget(button)`.

`SelectionBar` shows what is selected, for example `helper.py selected`, with the size, and has the red button `bar.button`. `bar.showNode(node)` fills it. With `None` it says "Select a file or folder", and the button is disabled.

`refresh()` clears the selection, so `selectedNode()` gives `None` until the user selects something again. Without this, another file would be selected in the same row after a delete.

`refresh()` also runs before `startUp()`. So it asks for the history only if `state.history.loaded` is `True`, and for the bin only if `state.bin.loaded` is `True`. Loading them there would lose the messages for the user.

## Adding a page
```python
# ui/myPage.py
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

class MyPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.label = QLabel("")
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)

    def refresh(self):
        # fill everything again from window.state
        self.label.setText(str(self.window.state.nameIndex.size) + " files and folders")
```
Then in `MainWindow.__init__`: `self.addPage("My page", MyPage(self))`.

Do not keep nodes from an earlier scan. `refresh()` must fill every table again. A page that keeps nodes between two calls of `refresh()` must check there if they are still in the tree, like `planFits` of the Advisor page and `resultFits` of the Links page do.

## The Overview page
`makeOverview(folder)` in `features/spaceOverview.py` gives all numbers, for the open folder:
- **Types:** one walk over the files. A hash map goes from the type to its files, and merge sort puts the biggest type first. O(n) for n files, because there are only a few types.
- **Subfolders:** the size is already in every folder node. Merge sort puts the biggest first: O(c log c) for c subfolders. After 7 rows, the rest is one row called "smaller ones".
- **Petals:** every type has the same angle, and the area of the petal shows the size. Very small types still get a thin petal, so they can be clicked.
- **Blocks:** `FolderBlocks.divide` cuts the area again and again along its longer side, by recursion. The area of a block is the size of the folder. A folder below 1% would only be a line or a dot, so it has no block. The table beside the blocks has every row, also the small ones.
- **Can be freed:** the duplicates of the whole scanned folder, as the page Space and duplicates knows them. Before a search it shows "?".

A click on a petal or a table row lists the files of that type on the Explorer page. A click on a block or on its table row opens the folder.

`FolderTree` fills the inside of a folder only when it is opened. The line under a folder is its part of the scanned folder.

With 20,000 files the whole window is filled again in about 0.12 seconds.

## The look
The layout follows LionOrganizer (the reference project). The colours are our own: a soft violet background with a violet accent, rounded cards, a lime "can be freed" box, and one fixed colour for each kind of file. Pages should use `makeCard()`, `StatCard` and the object names in `ui/theme.py` (`pageTitle`, `cardTitle`, `muted`, `quiet` for a quiet button, `danger` for the red button, `dangerQuiet` for a red text with a thin red border, `choice` for a button that can stay pressed) so they match. Colours are in `window.colors`. Do not keep this object: the theme button makes a new one. Read `window.colors` each time, like `ShareBarDelegate` does. `danger` is the red, `dangerSoft` the soft red behind warnings and the selection bar, and `dangerText` the text on the red button (dark in the dark theme, because white is hard to read there).

The tables on the explorer page and all tables from `makeTable` have a smallest width, so all columns fit in the smallest window (about 1100 pixels wide).

## Which button calls what
| Button | Calls |
|---|---|
| Choose folder | `QFileDialog`, then `state.scan(path)` in the background |
| Rescan | `state.rescan()` in the background (not `explorer.rescan()`, which leaves the search indexes old) |
| Undo | `undo(state)` in the background; enabled when `canUndo(state)`. The tooltip shows the label of the first group of `viewHistory(state)` |
| Dark theme / Light theme | `applyTheme`, then `saveData("settings.json", ...)` in the background. The text says what a click does |
| New folder | `startNewFolder(window, explorer.current)`; disabled without an open folder and during a search |
| Rename, Move | `startRename` and `startMove` with the selected node; disabled if nothing is selected |
| Restore | `restoreFile(state, binId)` in the background |
| Empty bin | `askUser`, then `emptyBin(state)` in the background |
| Undo last action | `undoLast()`, the same as Undo in the toolbar |
| Show preview | `previewOrganize(state, explorer.current, mode)` in the background |
| Organize | `askUser`, then `organizeByType` or `organizeByDate` in the background |
| Get suggestions | `suggestCleanup(state, targetSize)` in the background |
| Tick all, Untick all | only the ticks and the numbers on the page |
| Move 4 files to the bin | `checkChosen`, `checkUsers` and `hasOtherCopy` in the background, `askUser`, `makeRoom`, then `acceptSuggestions` in the background |
| Find links | `safeDeleteOrder`, `findCycles` and `showLinks` for every file with a link, in the background |
| a row or a box on the Links page | `shownNames` and `formatWarning` for this file. The graph is ready, so no file is read |
| Compare | `makeNumbers` and `compareSortPerformance` in the background. No folder has to be open |
| Move to bin | `startDelete(window, page.selectedNode())` |
| a folder in the tree or a block | `window.goToFolder(node)`, which calls `explorer.goTo(folder)` |
| a petal or a type in the table | `explorerPage.showKind(kind)`, which calls `filesOfKind` |
| Back, Forward | `explorer.goBack()`, `explorer.goForward()`; disabled when `canGoBack` or `canGoForward` is `False` |
| double click a folder | `explorer.openFolder(name)` |
| double click a file | `openFile(state, node, fileSystem.openInSystem)` |
| search box | `searchByPrefix`; with a type: `searchByPrefixAndType`; type only: `searchByType` |
| recent panel | `getRecentFiles(state)`; double click opens the file again |
| biggest files | `findLargestFiles(state, k)` |
| Find duplicates | `findDuplicates(state)` in the background, then `showRecoverableSpace` |

## Known limits
- The plan of the Advisor stays after `refresh()`, but not after a new scan, after the cleanup, or after a change of a suggested file.
- The links stay after `refresh()`, but not after any change of the files or after a new scan. With 1,500 linked files each `refresh()` takes about 1 second for this page.
- The preview of auto-organize is gone after every `refresh()`, also after a click on the theme button or after a file was opened. The user presses Show preview again.
- A folder in the search results opens only if it is inside the folder being shown. The tree at the left opens every folder.
- The type filter is a text box, not a list.
- After an Undo the list of duplicates is empty until the next search, because a copy can be back that the old search does not know.
