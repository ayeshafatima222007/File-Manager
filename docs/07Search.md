# Feature 2: Smart search (`services/appState.py`, `features/search.py`)

## In one sentence
Find files and folders while typing, by the start of a name, by file type, or both, using the structure that suits each question.

## Three searches, three tools
| Search | Tool | Speed | Example |
|---|---|---|---|
| Start of a name | AVL tree | O(log n + k) | `rep` -> `report.pdf`, `Reports/`, `reprint_notes.txt` |
| File type | Hash map | O(1) + k | `.pdf` -> every PDF at once |
| Contains (extra) | Plain scan | O(n) | `final` -> `report_final.pdf` |

k is the number of results. The first two never look at files that do not match.

## The shared state (`AppState`)
Search needs indexes that are built once after the scan and then kept in step.

```
AppState
  explorer    the folder tree (Feature 1)
  nameIndex   AVL tree:  "report.pdf" -> [node]            (all names lowercase)
  extMap      hash map:  ".pdf" -> [node, node, ...]       (files only)
```
- `scan(path)` scans the folder and builds both indexes. O(n log n).
- Files **and** folders go in `nameIndex`. Only files go in `extMap`.
- A key can hold many nodes, because two folders can contain the same file name.
- A file with no extension goes under the key `""`. A name like `.gitignore` counts as no extension.

## Keeping the indexes right (the sync hooks)
Every time something changes in the tree, the code that changed it calls one hook. Feature 5 and later features must do this.

| Change | Call | What it does |
|---|---|---|
| node added | `onAdded(node)` | indexes the node and everything inside it |
| node removed | `onRemoved(node)` | removes it and everything inside it from both indexes |
| node renamed | `onRenamed(node, oldName)` | removes the old name, adds the new one. Change `node.name` first |
| node moved | `onMoved(node, oldParent)` | nothing to re-index, because names did not change |

All four also refresh folder sizes. If a hook is forgotten, search shows files that are gone or misses new ones. That is the main bug to avoid.

## How each search works
**By prefix.** Lowercase what the user typed, then `nameIndex.prefixSearch`. Names starting with the same letters sit side by side in sorted order, so the tree finds the first one and walks along. An empty box returns nothing.

**By type.** `"pdf"`, `".pdf"` and `".PDF"` all become `".pdf"`, then one hash map lookup returns the list.

**Prefix and type together.** Run the prefix search, then keep only files with that extension. This is the filter next to the search box.

**Contains.** Walk every node and test `text in name`. Slower, so it is an extra.

## Limits to know
- A prefix search finds names that **start** with your text. `final` does not find `report_final.pdf`. Use the contains search for that.
- No spelling-mistake search: it was cut because it was not in our course.
- The results are tree nodes. `node.path()` gives the full path.

## Viva questions
- *Why an AVL tree for names?* Names that share a start sit side by side in sorted order, so a prefix search is one block of the tree. It costs O(log n + k) and never reads the other names.
- *Why a hash map for type?* The question is an exact one: all files with this extension. A hash map answers in O(1).
- *What if two files have the same name?* Each key holds a list of nodes.
- *What keeps search correct after a delete?* Every change calls a hook that updates both indexes.
- *Why lowercase everything?* So capital letters make no difference.
- *Can it find the middle of a name?* Not with the prefix search. The contains search does, with an O(n) scan.
