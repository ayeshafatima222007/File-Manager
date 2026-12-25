# Feature 3: Space and duplicates (`features/spaceDuplicates.py`, `services/fileHash.py`)

## In one sentence
Show which files fill the disk, and which files are exact copies of each other, so you know what is worth cleaning. This feature only reads. It never changes anything.

## Part 1: the biggest files (min-heap)
`findLargestFiles(state, k)` returns the k biggest files, biggest first.

Keep a **min-heap of size k**. Its top is the smallest of the k biggest so far, which is the next one to throw out.
```
sizes 5, 9, 2, 7, 1   k = 3
 5, 9, 2   heap has room        heap = {2, 5, 9}   top = 2
 7         7 > 2, replace top   heap = {5, 7, 9}
 1         1 < 5, ignore        heap = {5, 7, 9}
 answer: 9, 7, 5
```
Cost **O(n log k)**. We never sort all n files. After the loop the heap is popped smallest first, so the answer list is filled from the back to get biggest first.

## Part 2: exact copies (hash map + fingerprints)
Two files with different content never have the same fingerprint, and a fingerprint is cheap to compare. But reading every file is slow, so we reduce the work in three steps. Each step only looks at files that survived the one before.

```
all files
   |  step 1: group by SIZE (hash map)             no file is read
   v           files with a lonely size are dropped
same-size groups
   |  step 2: hash the first 64 KB (SHA-256)        reads at most 64 KB per file
   v           files with a lonely fingerprint are dropped
same-start groups
   |  step 3: hash the WHOLE file (SHA-256)         only for big files that still match
   v
duplicate groups
```
- **Step 1.** Files of different sizes cannot be identical. A hash map groups files by size. Empty files are skipped, because they are all "identical" and worthless to remove.
- **Step 2.** Two big files that differ usually differ near the start, so 64 KB is enough to tell most of them apart.
- **Step 3.** Needed only if the start matches. Files are read in 1 MB chunks, so a huge file never fills memory.
- **Shortcut.** If the whole file is 64 KB or less, the partial hash already covered all of it, so step 3 is skipped.

Total work is about O(n) for the grouping, plus the bytes we really read.

Same fingerprint means same content, even if the names are completely different. That is how a renamed copy is caught.

## What it returns
`findDuplicates(state)` returns `(groups, unreadable)`:
- `groups` is a list of `DuplicateGroup` (each has `size` and `files`), the group wasting the most space first. That ordering uses a max-heap.
- `unreadable` lists paths we could not open (locked or no permission). They are reported, not hidden, and the search continues.
- `group.wastedSpace()` is `size * (copies - 1)`: what you would free by keeping one.
- `showRecoverableSpace(groups)` adds that up over all groups.

`displaySpaceReport(state, k, groups)` gives text lines for the window: the biggest files, then the groups, then "You can recover ...".

## Where the code lives and why
- **`services/fileHash.py`** opens files and uses `hashlib`. Only `services/` may do that, so the rest of the project never touches the disk.
- **`features/spaceDuplicates.py`** is pure logic using our `HashMap` and `Heap`.
- `findDuplicates` takes the hash functions as arguments, so the tests can count how often they are called and prove the shortcuts work.

## Notes
- The feature does not decide which copy to keep. The Advisor (Feature 8) will always keep at least one.
- File paths come from `node.path()`, which is the real path on disk.
- Hard links and shortcuts are not treated specially.
- Files can change between the scan and the hashing. Rescan before trusting a delete.

## Viva questions
- *Why group by size first?* Different sizes cannot be identical, and it needs no file reads.
- *Why hash only the start first?* Most different files already differ in their first 64 KB. We read the full file only when we must.
- *Is the fingerprint always right?* SHA-256 makes an accidental match practically impossible. Same fingerprint is treated as the same content.
- *Why a min-heap for the biggest files?* The smallest of the k we keep is the next to throw out, and the min-heap has it on top.
- *Why O(n log k) and not O(n log n)?* The heap never holds more than k items.
- *How is your hash map different from SHA-256?* Our hash map picks a bucket from a key. SHA-256 makes a long fingerprint of file content. We wrote the first and took the second from `hashlib`.
- *Which files are never reported?* Empty files, and files with a different size or different content.
