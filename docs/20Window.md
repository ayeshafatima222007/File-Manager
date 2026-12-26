# The main window (PyQt6)

Start it from the project folder: `python main.py`.

## How it is built
- `ui/mainWindow.py`: `MainWindow`, the toolbar, the tabs, the recent panel at the side, and the worker thread.
- `ui/explorerPage.py`: Feature 1 (folder table) and Feature 2 (search box and type filter).
- `ui/spacePage.py`: Feature 3 (biggest files and duplicates).
- `ui/display.py`: turns a node into the text of the "Type" and "Modified" columns.

The window is thin. It shows data and calls the functions in `features/`. It does no searching, sorting, hashing or disk work itself.

## One shared state
`window.state` is the only `AppState`. No page makes its own.

## Why slow work runs in a worker thread
A scan or a duplicate search can take seconds. In the main thread the window would freeze and Windows would call it "not responding". So `runInBackground` runs the work in a `QThread`.

Rules:
- One job at a time, because `AppState` has no lock. The toolbar, all pages and the recent panel are disabled while a job runs.
- The work function must never touch a widget. Only the main thread may.
- The result comes back through a signal, and `whenDone(result)` runs in the main thread.
- An error in the work is shown with `showError`, and the window is usable again. `whenDone` is not called.
- Closing the window waits for the running job.

## What to call (for pages)
| Name | What it does |
|---|---|
| `window.state` | the shared `AppState` |
| `window.addPage(title, page)` | adds a tab. A page is a `QWidget` made with `Page(window)`; it may have `refresh()` |
| `window.refresh()` | call after anything changed. Updates the buttons, the recent panel and every page |
| `window.selectedNode()` | the node selected on the explorer page, or `None` |
| `window.runInBackground(text, work, whenDone)` | slow work, see above. Returns `False` if a job is already running |
| `window.showError(text)` | an error box |
| `window.showLines(title, lines)` | a scrollable box of text lines |
| `window.openNode(node)` | opens a file with the system program and puts it in the recent panel |
| `window.startUp()` | `main.py` calls it once: `loadBin` and `loadHistory`, and shows their messages |

`spacePage.selectedNode()` gives the selected node of the biggest-files table or the duplicates list. `spacePage.extraLayout` is an empty row under the lists, for a Remove button.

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

## Which button calls what
| Button | Calls |
|---|---|
| Choose folder | `QFileDialog`, then `state.scan(path)` in the background |
| Rescan | `state.rescan()` in the background (not `explorer.rescan()`, which leaves the search indexes old) |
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
