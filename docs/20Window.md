# The main window (PyQt6)

Start it from the project folder: `python main.py`.

## How it is built
- `ui/mainWindow.py`: `MainWindow`, the toolbar, the sidebar with the pages, the recent panel at the side, and the worker thread.
- `ui/explorerPage.py`: Feature 1 (folder table) and Feature 2 (search box and type filter).
- `ui/spacePage.py`: Feature 3 (biggest files and duplicates).
- `ui/display.py`: turns a node into text for the "Kind" and "Modified" columns, and gives each kind of file its colour (the kinds come from the organizer's rules).
- `ui/theme.py`: the colours (light and dark, following the computer's setting) and the Qt style sheet.
- `ui/widgets.py`: `makeCard`, `StatCard`, `ShortLabel` (one line, long text gets dots and a tooltip), `SelectionBar` and the bar that shows a file's share of the space.
- `ui/confirmDialog.py`: `ConfirmDialog`, the question before a delete. `askUser` opens it.
- `ui/deleteFlow.py`: `startDelete` and `makeRoom`, used by both pages. See `21DeleteScreens.md`.

The window is thin. It shows data and calls the functions in `features/`. It does no searching, sorting, hashing or disk work itself.

## One shared state
`window.state` is the only `AppState`. No page makes its own.

## Why slow work runs in a worker thread
A scan or a duplicate search can take seconds. In the main thread the window would freeze and Windows would call it "not responding". So `runInBackground` runs the work in a `QThread`.

Rules:
- One job at a time, because `AppState` has no lock. The toolbar, all pages and the recent panel are disabled while a job runs.
- The work function must never touch a widget. Only the main thread may.
- The result comes back through a signal, and `whenDone(result)` runs in the main thread.
- An error in the work is shown with `showError`, and the window is usable again. `whenDone` is not called. `refresh()` runs before the error is shown, because the job may have changed some files before it failed.
- Closing the window waits for the running job.

## What to call (for pages)
| Name | What it does |
|---|---|
| `window.state` | the shared `AppState` |
| `window.addPage(title, page)` | adds an entry to the sidebar. A page is a `QWidget` made with `Page(window)`; it may have `refresh()` |
| `window.refresh()` | call after anything changed. Updates the buttons, the recent panel and every page |
| `window.selectedNode()` | the node selected on the explorer page, or `None` |
| `window.runInBackground(text, work, whenDone)` | slow work, see above. Returns `False` if a job is already running |
| `window.showError(text)` | an error box |
| `window.showLines(title, lines)` | a scrollable box of text lines |
| `window.askUser(title, message, items, warnings, yesText)` | the question before a delete. `True` only for the yes button. `items` is a list of `(name, folder, sizeText)`, `warnings` a list of lines. Cancel is the default |
| `window.undoLast()` | takes back the newest action in the background, and shows its problems |
| `startDelete(window, node)` | in `ui/deleteFlow.py`: checks the links, asks, makes room and deletes |
| `makeRoom(window, count, whenReady)` | in `ui/deleteFlow.py`: calls `whenReady()` when `count` new items fit in the bin. Asks before it deletes the oldest ones forever |
| `window.openNode(node)` | opens a file with the system program and puts it in the recent panel |
| `window.startUp()` | `main.py` calls it once: `loadBin` and `loadHistory`, shows their messages, and calls `refresh()` so that Undo knows the last session |

`spacePage.selectedNode()` gives the selected node of the biggest-files table or the duplicates list. Only one of the two lists has a selection at a time.

Both pages have a row called `extraLayout`: under the table on the explorer page, under the lists on the space page. Now it holds the `selectionBar`. More buttons can be added with `extraLayout.addWidget(button)`.

`SelectionBar` shows what is selected, for example `helper.py selected`, with the size, and has the red button `bar.button`. `bar.showNode(node)` fills it. With `None` it says "Select a file or folder", and the button is disabled.

`refresh()` clears the selection, so `selectedNode()` gives `None` until the user selects something again. Without this, another file would be selected in the same row after a delete.

`refresh()` also runs before `startUp()`. So it asks for the history only if `state.history.loaded` is `True`. Loading it there would lose the messages for the user.

## Adding a page
```python
# ui/binPage.py
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

class BinPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.label = QLabel("")
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)

    def refresh(self):
        # fill everything again from window.state
        self.label.setText(str(self.window.state.bin.size) + " items in the bin")
```
Then in `MainWindow.__init__`: `self.addPage("Bin", BinPage(self))`.

Do not keep nodes from an earlier scan. `refresh()` must fill every table again.

## The look
The style follows LionOrganizer (the reference project): a warm light background with one strong accent, rounded cards, a yellow "can be freed" box, and one fixed colour for each kind of file. Pages should use `makeCard()`, `StatCard` and the object names in `ui/theme.py` (`pageTitle`, `cardTitle`, `muted`, `quiet` for a quiet button, `danger` for the red button, `dangerQuiet` for a red text with a thin red border) so they match. Colours are in `window.colors`. `danger` is the red, and `dangerSoft` the soft red behind warnings and the selection bar.

## Which button calls what
| Button | Calls |
|---|---|
| Choose folder | `QFileDialog`, then `state.scan(path)` in the background |
| Rescan | `state.rescan()` in the background (not `explorer.rescan()`, which leaves the search indexes old) |
| Undo | `undo(state)` in the background; enabled when `canUndo(state)`. The tooltip shows the label of the first group of `viewHistory(state)` |
| Move to bin | `startDelete(window, page.selectedNode())` |
| Back, Forward | `explorer.goBack()`, `explorer.goForward()`; disabled when `canGoBack` or `canGoForward` is `False` |
| double click a folder | `explorer.openFolder(name)` |
| double click a file | `openFile(state, node, fileSystem.openInSystem)` |
| search box | `searchByPrefix`; with a type: `searchByPrefixAndType`; type only: `searchByType` |
| recent panel | `getRecentFiles(state)`; double click opens the file again |
| biggest files | `findLargestFiles(state, k)` |
| Find duplicates | `findDuplicates(state)` in the background, then `showRecoverableSpace` |

## Known limits
- A folder in the search results opens only if it is inside the folder being shown. Opening one from another place needs a "go to folder" function in `Explorer`, which does not exist.
- The type filter is a text box, not a list.
- After an Undo the list of duplicates is empty until the next search, because a copy can be back that the old search does not know.
