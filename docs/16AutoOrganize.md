# Feature 6: Auto-organize (`features/organizer.py`)

## In one sentence
The files of one folder are put into subfolders, by type or by month: first a preview that changes nothing, then exactly what the preview showed, and one Undo takes it all back.

The sort comparison is in the same file. See `15Sorting.md`.

| Function | What it does | Speed |
|---|---|---|
| `makeRules()` | hash map: extension -> folder name | O(r) for r extensions |
| `folderForType(rules, name)` | the folder for a file name, or `Other` | O(1) on average |
| `folderForDate(node)` | the month, like `2026-12`, or `Unknown date` | O(1) |
| `previewOrganize(state, folder, mode)` | the plan. `mode` is `"type"` or `"date"` | O(n log n) |
| `formatPreview(preview)` | the plan as lines of text | O(n) |
| `organizeByType(state, preview)` / `organizeByDate(state, preview)` | do the plan | n moves, and each one saves the history |

## What is organized
- Only the files directly inside the chosen folder. The new folders are made inside it too.
- Names that start with a dot, `desktop.ini` and `Thumbs.db` stay, because programs and Windows look for them in their place. The preview lists them under **Left out**.
- A name that our name check does not allow stays as well. The move would be refused, so the preview must not promise it.

## From the files to the plan
```
files by name:      a.jpg   b.txt   c.jpg   d.txt            merge sort by lowercase name
folder from rules:  Images  Documents  Images  Documents     hash map, O(1) for each file
by folder name:     b.txt   d.txt | a.jpg   c.jpg            merge sort again. It is stable
                    Documents     | Images                   so inside each folder: still by name
```
By date it is one radix sort by `int(node.modified)`, oldest first. Files of the same second stay in the order of their names.

## How a name clash is solved
For each target folder there is one hash map with the names that are taken, in lowercase. It starts with the names that are on the disk. Each planned name is added too.
```
Documents holds: report.pdf              taken: report.pdf
report (1).pdf  ->  free                 taken: report.pdf, report (1).pdf
report.pdf      ->  taken, (1) is taken, (2) is free  ->  report (2).pdf
```
- Lowercase, because for Windows `A.txt` and `a.txt` are the same name.
- **The folder exists with other capital letters** (`IMAGES`): it is used.
- **A file is called `Images`:** the new folder gets a free name, `Images (1)`.

## Doing it
1. Make the preview again and compare it with the one the user saw. Any difference: stop, nothing has moved.
2. `startGroup`.
3. For each file: `createFolder` if its folder is still missing, then `moveFile` with the exact planned name.
4. `endGroup` in a `finally`, so the group is closed also after an error.

**A locked file** is reported in `problems`, and the others go on. If its folder was created just for it, the folder is removed again at once, from the disk, the tree and the history. The next file that needs it creates it again. So a type where every file is locked leaves no empty folder, and if nothing at all could be moved, there is no history entry.

## Viva questions
- *Why a hash map for the rules?* One lookup is O(1) on average, for any number of extensions. With a list we would compare the extension with every rule, for every file. A new rule is one more entry, not one more `if`.
- *Why merge sort for the type and radix sort for the date?* Names are texts, and merge sort works with any key, is stable and is always O(n log n). A date is a whole number of seconds, so radix sort can use its digits: O(d * n), without comparing.
- *How is the stable sort used?* We sort by name first and by folder second. Files with the same folder have equal keys, and a stable sort keeps their order, so they stay sorted by name. With a sort that is not stable, the second sort could mix the names again.
- *How is the preview sure to match what happens?* The preview already holds the final folder and the final name of every file, and the work uses these names and chooses nothing itself. Just before the start the preview is made again, and any difference stops everything. If a name is taken in the last moment, `moveFile` refuses, and the file is reported. It never overwrites and never takes another name.
- *Why does the check also compare the names on the disk?* The tree is from the last scan. Another program can add, remove or rename a file after it, and only the disk knows that.
- *Why is the whole run one undo group?* For the user it is one action. One press of Undo brings all files back and removes the new folders. It runs backwards, so a folder is empty when its turn comes. It also works after a restart, because every move is saved before it is done.
- *Why are subfolders left alone?* Files in a subfolder often belong together. A web page needs its pictures and its `.css` in their place, and moving them out would break the project.
- *Why remember the planned names, and not only look at the disk?* Two files of the same run can want the same name. The first one is not on the disk yet when the second one is planned.
- *Why is a folder created just before its first file?* If something fails early, there are no empty folders that nobody needs.
