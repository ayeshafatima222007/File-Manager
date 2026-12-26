# Feature 5: Undo and history (`features/fileActions.py`)

## In one sentence
Every move, rename, new folder and delete is written down before it happens, so Undo can take it back, also after a restart or a crash.

## A stack of groups
```
        top ->  [ Organize:  new folder PDF | move a.pdf | move b.pdf ]     one press of Undo
                [ Rename notes.txt to n.txt ]                               one press of Undo
     bottom ->  [ Delete old.zip ]                                          one press of Undo
```
- An **Action** is one change: `kind`, `oldPath`, `newPath`, `binId` (only for a delete).
- An **ActionGroup** is one press of Undo. A single action is a group of one.
- The **History** is our `Stack` of groups. Above 100 groups the oldest is forgotten: it can no longer be undone, but no file changes.

| Function | What it does | Speed |
|---|---|---|
| `renameFile(state, node, newName)` | new name for a file or a folder | O(1) on the disk |
| `moveFile(state, node, folder, keepBoth, newName)` | move into another folder, with `newName` under exactly this name | O(1), other drive O(bytes) |
| `createFolder(state, folder, name)` | make a folder | O(1) on the disk |
| `removeNewFolder(state, node)` | take back the `createFolder` that was just done | O(1) on the disk |
| `deleteFile(state, node)` | move to the bin, with an entry in the history | O(1) on the disk |
| `startGroup(state, label)` / `endGroup(state)` | everything in between is one entry | O(1) |
| `undo(state)` | take back the newest group | O(a * n) for a actions in the group |
| `viewHistory(state)` / `formatHistory(state)` | the groups, newest first | O(n) |

Each change also saves the history and adds up the folder sizes again. Both are O(n).

## An action, and a crash after each step
| Step | A crash right after it | What `undo` does |
|---|---|---|
| 1. save the action in `history.json` | the file is still in its old place | nothing is at the new place, so it skips the action |
| 2. change the disk | the file is in its new place, and the action is known | moves it back |
| 3. update the tree and the indexes | the same | the same. The tree is read again by the scan |

A delete has the steps of the bin inside step 2 (see `13SafeDelete.md`).

## Undo of each kind
| Action | Undo |
|---|---|
| move, rename | move it back from `newPath` to `oldPath` |
| delete | `restoreFile`, after checking that the item in the bin is really the same one |
| new folder | remove it, but only if it is empty |

- **Old folder gone:** it is created again.
- **Old name taken:** the file comes back as `report (1).pdf`, and the result says so.
- **File locked:** the action stays in the history, and the user can press Undo again. Older actions on the same file wait too, so the order stays right.
- **One problem never stops the rest.** `undo` returns `label`, `undone` and `problems`.

### When a file comes back under another name
```
1. move   docs/a.txt -> a.txt         2. rename a.txt -> b.txt        another program makes a new a.txt
undo 2:   b.txt comes back as "a (1).txt", and action 1 is corrected:  docs/a.txt -> "a (1).txt"
undo 1:   moves "a (1).txt" to docs. Without the correction it would move the wrong a.txt
```
The correction is saved before the file moves, for the same reason as the action itself.

## Where is the queue in Feature 5?
The bin works as a queue when it is full: the oldest item leaves first (first in, first out), with `removeOldest`. It is not built with our `Queue` class. It is a linked list with a hash map, because we must also remove from the middle, when the user restores any item. A queue only removes from the front. So the bin is first in, first out, and Undo is last in, first out.

## Viva questions
- *Why a stack?* Undo takes back the last thing first: last in, first out. `push` and `pop` are O(1).
- *Why is a group one entry?* For the user, "organize this folder" is one action, even if it moves 200 files. One press of Undo should take all of it back.
- *Why does undo run in reverse order?* Later actions build on earlier ones. If we make the folder `PDF` and then move a file into it, the file must come out first. Only then is the folder empty and can be removed.
- *Why save paths and not nodes?* A node is an object in memory. After a restart or a new scan the old nodes are gone, but a path still means the same place on the disk.
- *Why is the action saved before the work?* After a crash, an action that never happened is harmless, because undo sees that the file is still in its old place. The other way round, a file would have moved and nobody would know from where.
- *What if the file has left the bin forever?* Undo says so and drops that action. The rest of the group still comes back, and nothing crashes.
- *Why check the name and the old path of the bin item, and not only the ID?* If the bin list was damaged, an ID can be used again. Then the ID alone could restore a different file.
- *Why does a renamed file stay in the recent files after undo?* The same node is moved back, and the recent files use the node. A deleted file leaves the panel, and it gets a new node when it comes back.
