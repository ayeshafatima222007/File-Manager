# The demo (about 2 minutes) and the viva

The names and numbers here are checked by `tests/testDemo.py`, which plays the same steps.

## Before the demo
1. Close the app.
2. Run `python tools/makeSampleFolder.py` again. The files and their ages are then fresh.
3. Run `python main.py`. If there are old items in the bin, open **Bin and history** and press **Empty bin**. Otherwise one Undo too many could bring an old copy back.
4. Choose the theme with the button at the top right.
5. Press **Choose folder**, choose `demo_folder`, and wait for the numbers on the Overview page. Then open the **Explorer** page.

## The steps
| Step | Click | You see | Say | Proves |
|---|---|---|---|---|
| 1 | Double click Projects, then School. Back, Back, Forward, Back | the folders, then the start folder again | "Each folder is a node of our tree, and Back and Forward are two stacks." | tree, stacks |
| 2 | Type `rep` in the search box, then `pdf` in the type box. Clear both | 4 files: report.pdf, report_2024.pdf, report_final.pdf, reprint_notes.txt. With pdf only the 3 reports | "The AVL tree finds all names that start with rep without looking at every file." | AVL tree, hash map |
| 3 | Space and duplicates, **Find duplicates** | big_archive.zip is the biggest, 60.0 MB. Two pairs: movie.mp4 and movie_copy.mp4, holiday.jpg and IMG_0042_copy.jpg. 42.0 MB can be freed | "A renamed copy is found because we compare the content, not the name." | min-heap, hash map |
| 4 | Explorer, open code, select helper.py, **Move to bin**, read, **Cancel** | app.py, main.py and notes.md use it, and index.html needs it through notes.md | "Dijkstra follows the arrows backwards and shows the worst damage first: code before notes." | graph, Dijkstra with a min-heap |
| 4b, if there is time | Links, **Find links**, select helper.py | Loop 1: loop_a.py, loop_b.py. Three boxes on the left of helper.py | "The two loop files use each other, so there is no safe order for them." | Kahn, BFS |
| 5 | Cleanup Advisor, 100 MB, **Get suggestions** | 4 files, 137.0 MB: movie_copy.mp4 (score 62), IMG_0042_copy.jpg (56), old_setup.exe (23), big_archive.zip (20). movie.mp4 and holiday.jpg are kept: one copy must stay | "The max-heap gives the best file first, and we stop when it is enough." | max-heap, greedy |
| 6 | **Move 4 files to the bin**, yes, then Bin and history | 4 items, 137.0 MB | "The space is not free yet: the files are only in our bin, so we can bring them back." | linked list, hash map |
| 7 | **Undo**, once | the bin is empty, and all 4 files are back | "The whole cleanup is one entry on the stack, so one Undo is enough." | stack |
| 8 | Explorer, open Downloads, then mixed. Organize, **Show preview**, **Organize 26 files**, yes. Then Sort comparison, **Compare** | 26 files in 5 folders: Archives, Documents, Images, Music, Other. Then six sorts, all with the order "same" | "Merge sort orders the files by type, and here you see all six sorts on the same numbers." | hash map, merge sort, radix sort and the others |

After step 4 the folder code is open. Press **Back** once before step 8.

**The graph in step 5:** for 100 MB the only reason under "Kept on purpose" is "one copy must stay". To show the graph too, ask for 140 MB: then intro.mp4 is kept because index.html needs it. Only 139.5 MB are found, so the page says that the target was not reached.

## If something goes wrong
- **The times of the sorts are different.** They are different on every computer and in every run. The column ORDER must say "same". On random numbers the three O(n^2) sorts are far slower.
- **The order on the Links page is different from the notes.** Several orders are right. A numbered file always stands after all files that use it.
- **The wrong button was pressed.** Press Undo. It takes back the last action. Only Empty bin cannot be undone: then close the app and make `demo_folder` again.
- **Undo was pressed too often.** Undo also knows older actions. Look at the history on Bin and history, or make `demo_folder` again.
- **The numbers are different.** `demo_folder` is old or was changed. Make it again, then choose the folder again.
- **"Press Find links again" or an empty preview.** This is right: something changed, so the old result was dropped. Press the button again.

## Viva questions: the first half
1. **Why did you not use Python's `dict`?** We wanted to show how a hash map works inside. Ours uses chaining, and it doubles its buckets when the load goes above 0.75.
2. **What happens when two keys land in the same bucket?** That is a collision. Each bucket holds a small list, so both keys stay, and a lookup is still O(1) on average.
3. **Why an AVL tree for the names?** A scan usually gives names in alphabetical order, and that turns a plain search tree into a chain with O(n) search. The AVL tree rotates to stay balanced, so it is always O(log n).
4. **Why a min-heap for the biggest files?** The smallest of the k files we keep is on top, and it is the next one to throw out. That costs O(n log k), without sorting everything.
5. **How do you find duplicates without comparing all pairs?** We group the files by size in a hash map, then by the SHA-256 of the first 64 KB, then by the SHA-256 of the whole file. Each step looks only at files that are still equal.
6. **Why does the recent list need two structures?** The linked list keeps the order, and the hash map finds an entry at once. Together every operation is O(1), except showing the whole list.

## Viva questions: the second half
7. **Why does the bin use a linked list and a hash map, and not a queue?** A queue removes only from the front. The user can restore any item, so the map gives its list node and the list removes it from the middle in O(1).
8. **Why can Undo take back 26 moves at once?** All actions of one run are one group, and the group is one item on the stack. Undo runs the group backwards, so the new folders are empty before they are removed.
9. **Why merge sort and radix sort?** Merge sort is O(n log n) for every list, is stable and works with names. Radix sort is for whole numbers such as dates: O(d * n), without comparing.
10. **Why a graph and not a tree?** In a tree each item has one parent. A file can be used by many files, and two files can use each other.
11. **Where do you use Dijkstra, and why not BFS?** In the warning before a delete. Every link has a cost: Python 1, web page 2, note 5. Dijkstra finds the lowest total cost to each file, so the worst damage is first. BFS only counts steps and would treat a broken program like a dead link in a note. O((V + E) log V) with our min-heap.
12. **How do you find a loop?** Kahn's algorithm stops while files are left. From each of those we run BFS in both directions, along "uses" and along "used by": the files in both results are in the loop. Kahn alone is not enough, because a file that a loop needs is left too. We do not use Tarjan's algorithm: it is faster at worst, but we did not study it.
13. **Does the Advisor always find the best list?** No. Greedy takes the best score each time and never goes back. It is fast and easy to explain, and the user checks the list.
