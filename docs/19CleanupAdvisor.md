# Feature 8: Cleanup Advisor (`features/cleanupAdvisor.py`)

## In one sentence
The user says how much space is needed. Every file gets a score, a max-heap gives the best file first, and a greedy loop takes files until there is enough, but never the last copy and never a file that another one needs.

Suggesting only reads. Files move only in `acceptSuggestions`, only to the bin, and one Undo brings them all back.

## The score
| Points | For | At most |
|---|---|---|
| 50 | an extra copy: the file is in a duplicate group | 50 |
| 1 | every full 10 MB | 30 |
| 1 | every full month unchanged (30 days) | 20 |

The numbers are our choice and stand at the top of the file.
```
movie_copy.mp4    a copy: 50    40 MB: 4    8 months: 8      score 62
old_setup.exe     no copy: 0    35 MB: 3    20 months: 20    score 23
```
Equal scores: the larger file first, then the longer path, then the path by alphabet. So `movie_copy.mp4` goes and `movie.mp4` stays, and the answer is always the same.

**Never on the heap:** empty files (they free nothing), files with score 0 (no reason to show), system files, hidden files, and everything in a hidden folder such as `.git`.

## The greedy loop on the demo files, target 140 MB
All files are on the heap. Take the top, decide, repeat:

| Top of the heap | Score | Decision | Total |
|---|---|---|---|
| movie_copy.mp4 | 62 | take it, 1 of its 2 copies is left | 40 MB |
| movie.mp4 | 62 | skip, one copy must stay | 40 MB |
| IMG_0042_copy.jpg | 56 | take it | 42 MB |
| holiday.jpg | 56 | skip, one copy must stay | 42 MB |
| old_setup.exe | 23 | take it | 77 MB |
| big_archive.zip | 20 | take it | 137 MB |
| intro.mp4 | 14 | skip, index.html needs it | 137 MB |
| file_23.zip and other small files | 11 and less | take them, but skip helper.py and other needed files | 139.5 MB |

The heap is empty, so the target is not reached, and the user is told so. For a target of 100 MB the loop stops after big_archive.zip, because 137 MB is enough.

The loop also stops at the limit of the bin (50), because more files cannot be moved there at once.

## Accepting
1. Check everything first: the choice, the tree, the free places in the bin, and that no file that stays uses a chosen one. Any problem: `ValueError`, and nothing has moved.
2. `startGroup`, then the files in the order of the plan, so a page leaves before the video it uses.
3. Just before each file moves: is it unchanged on the disk, is another copy still there, and did all files that use it leave? If not, it is reported and the others go on.
4. `endGroup` in a `finally`.

## The functions
n = files, s = suggested files, k = files that use one file, c = copies in a group.

| Function | What it does | Time |
|---|---|---|
| `scoreFile(state, node, isCopy, now)` | score and reasons | O(1) |
| `goesFirst(a, b)` | the rule of the max-heap | O(1), O(length) for equal scores |
| `pushFiles` | score all files and push them | O(n log n) |
| `reasonToStay` | last copy, or needed by another file | O(k log k) |
| `suggestCleanup(state, targetSize)` | the plan | O(n log n), plus reading files for copies and links |
| `showReasons(plan)` | the plan as lines of text. The page does not use it: it shows tables | O(s + skipped files) |
| `acceptSuggestions(state, plan, chosen)` | move the chosen files to the bin | s moves, and each one saves the bin and the history |

## Limits
- A skipped file does not come back, even if the file that needs it is suggested later. Asking again after the cleanup finds it.
- A file is compared by size and date before it moves, not by reading it again.
- A file that another program deleted stays in the tree until the next scan, so until then it still counts as a user.

## Viva questions
- *What does greedy mean?* At each step take what looks best now, and never change that decision later.
- *Why does it not always give the best list?* For 60 MB, one file of 60 MB would be enough. If two older files of 35 MB have a higher score, greedy takes both and frees 70 MB. The best list would need many combinations to be tried, so the user reviews ours.
- *Why a heap and not sorting everything?* Building the heap by pushing is O(n log n) at worst, but each file we take costs only O(log n), and we usually stop after a few. Sorting is O(n log n) too, and orders also the files that we never look at. Sorting again after every pick would be much slower.
- *Why does one copy always stay?* The copies are extra only while one is left. Each group counts how many are not suggested yet, and at 1 the file is skipped. Before the move we look on the disk again.
- *Why is a needed file skipped?* Without intro.mp4, index.html would show nothing. If all files that use it were suggested before it, nothing breaks, so it can go too.
- *Why ask the graph for all users before the first move?* Every delete makes the graph out of date. Asking after each one would build it again for every file.
- *Why is the space not free at once?* The files are only moved to our bin on the same computer, so Undo works. The space is free when the bin is emptied.
- *What happens when the target cannot be reached?* The heap gets empty. The user sees what was found, that it is not enough, and why files were skipped. The rules are never broken to reach the target.
- *Why must the user scan again when a file is gone from the tree?* The plan holds nodes of the tree. If they are not in it any more, the plan was made for another situation.
