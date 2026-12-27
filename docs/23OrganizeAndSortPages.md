# The pages for organizing and for the sorts (`ui/organizePage.py`, `ui/sortPage.py`)

## In one sentence
One page shows where every file of a folder would go and moves the files only after a yes, and the other page runs all six sorts on the same numbers and compares the times.

The backend of both is `features/organizer.py`. See `16AutoOrganize.md` and `15Sorting.md`.

## What each button calls
| Button | Steps |
|---|---|
| By type, By month | choose the mode, `"type"` or `"date"`. A preview of the other mode is dropped |
| Show preview | `previewOrganize(state, explorer.current, mode)` in the background, then the cards and the table |
| Show (files that stay) | `showLines` with `preview.leftOut` |
| Organize 26 files | `askUser`. Only after yes: `organizeByType` or `organizeByDate` in the background with the same preview, then `refresh()`, the status bar, and `showLines` for problems |
| Undo (toolbar) | `undo(state)`. The whole run is one group, so one press is enough |
| Compare | `makeNumbers(count, order)` and `compareSortPerformance(numbers)` in one background job |

## Which data structure and which sort does what
| Part | Structure or sort | Why |
|---|---|---|
| the folder for a file type | hash map | extension -> folder name, O(1) on average for each file |
| names that are taken | hash map | one for each target folder, so a free name is found without reading the disk again |
| the order by type | merge sort, twice | names are texts. First by name, then by folder. It is stable, so inside a folder the files stay sorted by name |
| the order by month | radix sort | a date is a whole number of seconds: O(d * n), without comparing |
| the warnings | graph | the "used by" lists tell which files need a file |
| the one Undo | stack | all moves and new folders are one group on top of the history |
| fastest sort first | merge sort | the results are sorted by their time |

The page does no sorting. The moves of one folder stand next to each other in `preview.moves`, so one loop makes the cards: O(n).

## From the preview to the moved files
1. **Preview:** the backend works out the folder and the final name of every file. Nothing changes on the disk.
2. **Look:** the user sees one card for each folder and one row for each file. A taken name and a file that others use are marked.
3. **Question:** Cancel is the default. The yes button is red only if there is a warning.
4. **Check:** the backend makes the preview again. Any difference stops everything, and nothing has moved.
5. **Move:** all moves are one group in the history.
6. **Refresh:** all pages show the new tree, and the old preview is dropped.

**Why a preview?** Many files move at once, and the user should see it before it happens. The preview already holds the final names, so the table shows exactly what will be done.

**Why does the backend check again?** Time passes between the preview and the yes. Another program can add, rename or delete a file. Then the plan is wrong, and a wrong plan must not run.

**Why is the preview dropped in every `refresh()`?** It keeps nodes of the tree. After a scan these nodes belong to an old tree, and after a delete, a move or an Undo the plan can be wrong. So `showPreview` must never call `window.refresh()`, or the preview would vanish at once.

## How to read the comparison
The bar is the time compared with the slowest sort, so the slowest one has a full bar. "Slower" is the time divided by the time of the fastest sort. If the clock gives 0 for the fastest one, it shows "-", because nobody can divide by zero.

| Order | What happens | Why |
|---|---|---|
| random | bubble, insertion and selection sort have long bars | they compare about n * n pairs. The other three need far less work |
| sorted | bubble and insertion sort can win | one pass is enough: O(n). Selection sort still looks at everything, O(n^2) |
| reversed | bubble and insertion sort do the most work | every item is on the wrong side, so it must pass all the others |

Real times in milliseconds, from **one run on one computer**. Another run gives other numbers.

| Sort | 2,000 random | 2,000 sorted | 2,000 reversed | 5,000 random | 5,000 sorted | 5,000 reversed |
|---|---|---|---|---|---|---|
| Radix | 3.18 | 2.87 | 5.73 | 9.36 | 6.91 | 6.93 |
| Merge | 7.97 | 3.84 | 4.74 | 12.68 | 10.57 | 10.43 |
| Quick | 12.89 | 3.81 | 8.49 | 15.28 | 10.23 | 10.17 |
| Insertion | 227.06 | 0.65 | 218.17 | 671.77 | 1.51 | 1362.66 |
| Selection | 90.07 | 124.42 | 94.92 | 586.00 | 567.57 | 751.71 |
| Bubble | 347.42 | 0.57 | 283.67 | 1461.45 | 1.42 | 2199.51 |

The times jump a little, because the computer does other work too. In this run insertion sort was even a bit slower on 2,000 random numbers than on reversed ones, although reversed is its worst case. So the line under the table explains the chosen order and not the measured times.

## Known limits
- Links are not corrected when files move. The page only warns, also if both files go to the same folder and the link would still work.
- A file that another program added after the last scan is not in the preview. Rescan first.

## Viva questions
- *What does the preview change on the disk?* Nothing. It only reads names, and for the warnings it reads the texts of code, web and Markdown files. That can take seconds, so it runs in the background.
- *What happens if a file is added after the preview?* The backend compares the names on the disk with the ones in the preview. They differ, so it raises `ValueError` before the first move. The window shows the message and drops the preview.
- *Why is one Undo enough for 26 files?* `startGroup` and `endGroup` put all actions in one group. The group is one item on the stack. Undo runs it backwards, so the files leave the new folders before the folders are removed.
- *Why can bubble sort be the fastest one on sorted numbers?* Its first pass makes no swap, so it stops: n - 1 comparisons, O(n). Merge sort always splits and merges everything, O(n log n).
- *From 2,000 to 5,000 numbers, how much slower should an O(n^2) sort be?* 2.5 times as many numbers give about 2.5 * 2.5 = 6.25 times the work. Selection sort on random numbers went from 90 to 586 ms, which is 6.5 times.
