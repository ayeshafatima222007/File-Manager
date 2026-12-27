# The page of the Cleanup Advisor (`ui/advisorPage.py`)

## In one sentence
The user types how many MB are needed, looks at the suggested files and their reasons, takes away ticks, and the files that are still ticked go to the bin as one group that one Undo brings back.

The backend is `features/cleanupAdvisor.py`. See `19CleanupAdvisor.md`.

## From the number to the bin
| Step | Where it runs | What happens |
|---|---|---|
| 1. Get suggestions | worker thread | `suggestCleanup(state, targetSize)`. 1 MB is 1024 * 1024 bytes. Nothing changes on the disk |
| 2. review | main thread | one row for each suggestion, all ticked. The big number is the size of the ticked files and follows every tick |
| 3. Move 4 files to the bin: check | worker thread | `checkChosen`, `checkUsers`, and `hasOtherCopy` for every ticked copy. If a file that stays needs a ticked one, or a ticked file is the last copy now, it stops with a message, and nothing else happens |
| 4. question | main thread | `askUser` shows every ticked file. Cancel is the default |
| 5. make room | main thread, then a worker | `makeRoom`: only if the bin has not enough free places. It asks a second time before old items are deleted forever |
| 6. move | worker thread | `acceptSuggestions`: checks everything again and moves the files, as one group in the history |
| 7. show | main thread | the plan is dropped, `refresh()`, the status bar, and `showLines` for files that could not be moved |

## Which data structure does what
| Part | Structure | Why |
|---|---|---|
| the best file | max-heap | the highest score is always on top. Taking it costs O(log n) |
| the copies | hash map | content -> files, and file -> its group. The group counts how many copies are left |
| needed files | graph | an arrow a to b means "a uses b". The "used by" list says who needs a file |
| the bin | doubly linked list | the oldest item is at the head, so a full bin finds it in O(1) |
| the one Undo | stack | all moves of one cleanup are one group on top |

The page itself has only one list, `ticks`: `True` or `False` for every suggestion, in the order of the plan. The order never changes, so the number of the row is enough.

## The greedy loop on demo_folder for 100 MB
| Top of the heap | Score | Decision | Total |
|---|---|---|---|
| movie_copy.mp4 | 62 | take it | 40 MB |
| movie.mp4 | 62 | skip, one copy must stay | 40 MB |
| IMG_0042_copy.jpg | 56 | take it | 42 MB |
| holiday.jpg | 56 | skip, one copy must stay | 42 MB |
| old_setup.exe | 23 | take it | 77 MB |
| big_archive.zip | 20 | take it | 137 MB, enough, so stop |

The page shows 137.0 MB, 4 files, and the two skipped ones under "Kept on purpose". For 140 MB the heap gets empty at 139.5 MB, so the page says that the target was not reached. Then intro.mp4 is under "Kept on purpose" too, because index.html needs it. That is the graph at work.

## Why the check comes before making room
`makeRoom` deletes the oldest items of a full bin forever. `acceptSuggestions` can refuse the whole cleanup, for example if page.html was unticked, but the video that it uses was not. If this came out only in step 6, the old items would be gone for a cleanup that never happens. The same is true if the user deleted the other copy after the plan was made: the ticked file is then the last copy and must stay. So everything that can refuse comes first, and what cannot be undone comes as late as possible.

## When the plan is kept
`refresh()` runs after every change, but also after a job that failed and after the theme button. The user may have looked at 40 files, so the ticks must not get lost there.

- **Kept:** every suggested file is still in the open tree (`isInside`) and has the same path. The table is filled again, because the colours can be new, and the ticks come from `ticks`.
- **Dropped:** after a new scan (it makes new nodes), after the cleanup, and after a suggested file was renamed, moved or deleted. The page says "Press Get suggestions again."
- A plan **without** suggestions is dropped at every `refresh()`. There are no ticks to lose, and after an Undo "Nothing to suggest" could be wrong.

**Why not on the Organize page?** Its preview must be complete: every name in the folder counts, because it fixes the new names. One new file makes it wrong, and `organizeByType` then refuses all of it. A cleanup plan is a list of single files. If something else changes, the other suggestions are still right, and `acceptSuggestions` checks each file again just before it moves.

**Signals:** setting a tick in the code sends `itemChanged`, just like a click. `fillTable` calls `blockSignals(True)` first. Without it, half-filled rows would overwrite `ticks`.

## The functions
s = suggested files, n = files.

| Function | What it does | Time |
|---|---|---|
| `getSuggestions(targetSize)` | asks the backend in the background. Bytes, not MB | O(n log n), plus reading files |
| `planFits()` | can the plan stay? | O(s * depth) |
| `showPlan()` | fills both tables, the notes and the numbers | O(s + skipped files) |
| `showTicked()` | the big number, the count and the buttons | O(s) |
| `chosen()` | the ticked suggestions, in the order of the plan | O(s) |
| `moveClicked()`, `checked()`, `askToMove()`, `moveNow()`, `moved()` | check, ask, make room, move, show | |

`TickDelegate` in `ui/widgets.py` draws the white tick. The style sheet can only draw the box: for a tick it would need a picture file.

## Known limits
- The check in step 3 looks on the disk only for the other copies, not for the ticked files themselves. If another program changed a ticked file after the plan and the bin was full, old items can be deleted forever for a file that is then reported as a problem.
- `hasOtherCopy` looks at one file at a time. If two of three copies are ticked and the third one was deleted after the plan, each ticked copy still sees the other one, so the check says yes. `acceptSuggestions` then keeps the last copy, but with a full bin room was made for one file too many.
- "Kept on purpose" shows what was true when the plan was made. If the copy that should stay is deleted later, the plan stays, but the last copy is not moved.
- Unticking a file does not look for another one instead. Ask again for that.

## Viva questions
- *Why does greedy not always give the best list?* It takes the best score each time and never goes back. Example for 60 MB: two files of 35 MB that are 10 months old have 3 + 10 = 13 points each, and one new file of 60 MB has 6 points. Greedy takes both old files, 70 MB. The one file of 60 MB would have been exactly enough. To be sure of the best list we would have to try very many combinations, so the user reviews ours.
- *What happens if the user unticks page.html, but not the video that it uses?* `checkUsers` asks the graph who needs the video. page.html would stay, so the backend raises `ValueError`. The window shows it, and the plan, the ticks and the bin are as before.
- *Why is the check done twice, before the question and in `acceptSuggestions`?* The first one protects the bin from being emptied for nothing. The second one is needed because time passes while the user reads the question.
- *Why does one Undo bring back all files?* `startGroup` and `endGroup` make one entry on the history stack. Undo takes the top entry and runs its moves backwards.
- *Why is no space free after the cleanup?* The files were only moved to our bin on the same computer. That is why Undo works. The space is free when the bin is emptied.
