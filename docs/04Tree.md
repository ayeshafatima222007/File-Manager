# Tree and tree traversal (`core/tree.py`, `algorithms/treeTraversal.py`)

## In one sentence
A family tree: a folder is a parent, the things inside it are its children, and each file or folder is one node.

## The picture
```
root (15 MB)
├── docs (5 MB)
│   └── a.pdf (5 MB)
└── b.txt (10 MB)
```

Each `TreeNode` has:
| Field | Meaning |
|---|---|
| `name` | file or folder name. The root keeps the full path, such as `C:/DSA/sample` |
| `isFolder` | True for folders |
| `size` | bytes. A file knows its own. A folder's is worked out |
| `modified` | last modified time |
| `parent` | the folder it is in (`None` for the root) |
| `children` | a list of what is inside (empty for files) |

Every node points up to its parent and down to its children, so we can move in both directions.

## The methods
| Method | Speed | What it does |
|---|---|---|
| `addChild(node)` | O(1) | puts node in this folder and sets its parent. A file cannot have children |
| `removeChild(node)` | O(k) | takes node out. k is the number of children in this folder |
| `findChild(name)` | O(k) | the child with that exact name, or `None` |
| `path()` | O(depth) | walks up through the parents and joins the names with `/` |

`removeChild` compares with `is` (the same object), not by name, because two files in a folder can have the same name.

## Traversal: visiting every node
A **traversal** is a rule for the order in which we visit every node.

### Post-order: children first, then the parent (folder sizes)
A folder's size is unknown until all its children's sizes are known, so we finish the children first.
```
calculateFolderSize(root):
    for each child: add calculateFolderSize(child)
    root.size = the total
```
Order for the tree above: `a.pdf`, `docs`, `b.txt`, `root`. So `docs = 5`, then `root = 5 + 10 = 15`.

### Pre-order: the parent first, then the children (listing files)
`collectFiles` visits a folder, then goes into each child. It keeps only the files.

Both visit every node once, so both are **O(n)**.

## Notes
- **Recursion depth:** Python stops at about 1000 nested calls. Real folders are rarely that deep. The deep-tree test uses 300 levels.
- **Recompute after changes:** after a delete or move we call `calculateFolderSize(root)` again so the sizes stay right. That is O(n). Later we may update only the path up to the root.
- `size` for a folder is a result, not an input. Never trust it before `calculateFolderSize` has run.

## Where we use it
- **Feature 1:** the whole folder explorer, folder sizes, and open-folder navigation.
- **Features 3, 4, 5, 6:** every file is a node, found by `collectFiles` or by walking the tree.
- **`path()`** gives the real location of a file when we need to open, move or delete it.

## Viva questions
- *Why a tree for folders?* A folder has one parent and many children, which is exactly the shape of a tree.
- *Why post-order for sizes?* A parent's size needs its children's sizes first.
- *Why is a tree not enough for the dependency check?* A file can be used by many files, and files can use each other in a loop. A tree item has only one parent.
- *Cost of the traversal?* O(n): each node is visited once.
- *Why does `removeChild` use `is`?* Two files can share a name, and we must remove the exact one.
