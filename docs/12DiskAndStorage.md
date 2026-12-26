# Disk operations and storage (`services/fileSystem.py`, `services/storage.py`)

## In one sentence
The only code that moves, deletes or saves real files, written so that a mistake or a crash never loses one.

## The app's own folder
```
File-Manager/
  appData/              not in Git, never shown in a scan
    bin/
      7_report.pdf      deleted files: <binId>_<name>
      8_report.pdf      same name, other ID, so no clash
    <data file>.json    saved data
```
`appDataFolder` is worked out from the place of `fileSystem.py`, so it does not matter where the app is started.
`scanFolder` leaves this folder out, and raises `ValueError` if the user chooses it.

## Disk operations (`fileSystem.py`)
| Function | Speed | What it does |
|---|---|---|
| `pathExists(path)` | O(1) | is this name taken? |
| `movePath(oldPath, newPath)` | O(1) same drive, O(bytes) other drive | move or rename a file or a folder |
| `makeFolder(path)` | O(1) | `True` if created, `False` if it was already a folder |
| `removeEmptyFolder(path)` | O(k) for k items inside | remove only if empty. Never deletes contents |
| `binPath(binId, name)` | O(1) | the place of a deleted item. Creates the bin folder if needed |
| `deleteForever(path)` | O(n) for n items inside | delete permanently, only inside the bin |

Nothing here overwrites a file. If the new name is taken, `movePath` raises `FileExistsError`.

### How `movePath` works
```
check: old exists? not into itself? parent of new exists? new name free?
  |
os.rename ---- worked ------------------------------> done
  |---- any error, such as a locked file -----------> raise, nothing changed
  |---- "different drives" (EXDEV)
          copy everything, then delete the original
            copy failed ----------------------------> remove the copy, raise
            original file cannot be deleted --------> remove the copy, raise
            original folder cannot be fully deleted -> KEEP the copy, raise
```
- For a folder we keep the copy, because part of the original may already be gone. The copy is then the only complete one.
- `a.txt` to `A.txt` works: Windows says the new name exists, but it is the same file.
- **Links are never followed.** A junction (a Windows folder shortcut) inside the folder stops a move to another drive, before anything changes.

## Storage (`storage.py`)
| Function | Speed | What it does |
|---|---|---|
| `saveData(fileName, data)` | O(n) | save HashMap, list, text, numbers, True, False and None, nested in any way |
| `loadData(fileName)` | O(n) | returns `(data, problem)`. JSON objects come back as `HashMap` |

### Safe saving
```
1. HashMap -> text, in memory      wrong data stops here, no file is open yet
2. write data.json.tmp             a crash here: data.json is still the old one
3. os.replace(tmp, data.json)      one step: the name points to the old file or to the new one
```

### Loading
| The file is | Result |
|---|---|
| good | `(data, "")` |
| missing | `(None, "")` |
| damaged | `(None, reason)`, and the file is kept as `data.json.broken`, then `.broken2`, and so on |
| locked by another program | the error is raised. The file is not damaged, so we must not go on without it |

## Things to know
- A `HashMap` does not keep an order, so neither does the saved object. Use a list when the order matters.
- `HashMap` keys must be text. JSON would turn the number key `1` into the text `"1"` without a warning.

## Viva questions
- *Why does only `services/` touch the disk?* The rest works on our own structures, so it can be tested without real files. Dangerous code is in one place, so the safety checks are too.
- *Why save to a temporary file first?* Writing straight into `data.json` empties it first. A crash at that moment loses both the old and the new data. With a temporary file, one of the two is always complete.
- *Why is the temporary file in the same folder?* The swap is a rename, and a rename only works on one drive.
- *Why is the ID in the bin file name?* Two deleted files can both be called `report.pdf`. The ID is different, so neither overwrites the other. The name is still there, so a person can read the folder.
- *Why is a rename fast but a move to another drive slow?* On one drive the data stays where it is and only the record of its name and folder changes: O(1), even for 10 GB. Another drive has its own records, so every byte must be copied: O(bytes).
- *Why does `deleteForever` work only in the bin?* It cannot be undone. With this check, a bug or a wrong path elsewhere raises an error and does not destroy the user's file.
- *How can `..` or a link not get around that check?* We compare the real path, after `..` and links are worked out. `bin/../a.txt` becomes `appData/a.txt`, which is not in the bin.
- *Why delete the contents before the folder?* The system only removes an empty folder. It is a post-order walk, like the one for folder sizes.
