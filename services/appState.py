# App state: everything the features share, kept in step with the folder tree.
#
#   explorer   the folder tree with Back and Forward
#   nameIndex  AVL tree: lowercase name -> nodes (files and folders). For search by name
#   extMap     hash map: ".pdf" -> list of file nodes. For search by type
#   recent     LRU cache of recently opened files (Feature 4)
#   bin        deleted files (Feature 5). Empty until loadBin reads it from the disk
#   history    what Undo can take back (Feature 5). Empty until loadHistory reads it
#   links      which files use each other (Feature 7). Built only when it is needed
#
# Whenever a file or folder is added, removed, renamed or moved, the code that did it
# must call the matching on... method below, so the indexes never go out of date.

from core.avlTree import AVLTree
from core.hashMap import HashMap
from core.lruCache import LRUCache
from algorithms.fileNames import extensionOf
from algorithms.treeTraversal import collectNodes, findByPath
from features.dependencyCheck import Links
from features.explorer import Explorer
from features.fileActions import History
from features.safeDelete import Bin


class AppState:
    def __init__(self, recentLimit=10, binLimit=50, historyLimit=100):
        self.explorer = Explorer()
        self.nameIndex = AVLTree()
        self.extMap = HashMap()
        self.recent = LRUCache(recentLimit)
        self.bin = Bin(binLimit)                     # a new scan does not change it
        self.history = History(historyLimit)         # and neither this
        self.links = Links()

    # ---------------- loading ----------------
    def scan(self, path):
        # Scan a folder and build both indexes from it.
        # The recent panel is kept: its files are found again in the new tree by path.
        oldPaths = []
        for node in self.recent.getAll():
            oldPaths.append(node.path())             # newest first
        self.explorer.scanFolder(path)
        self.links.clear()                           # read every file again
        self.buildIndexes()
        self.restoreRecent(oldPaths)

    def rescan(self):
        # The Rescan button: read the same folder again and rebuild everything
        if self.explorer.root is not None:
            self.scan(self.explorer.root.name)

    def restoreRecent(self, oldPaths):
        # Put the panel back, oldest first so the newest ends up in front.
        # Files that no longer exist are dropped.
        self.recent.clear()
        root = self.explorer.root
        i = len(oldPaths) - 1
        while i >= 0:
            node = findByPath(root, oldPaths[i])
            if node is not None and not node.isFolder:
                self.recent.access(id(node), node)
            i -= 1

    def buildIndexes(self):
        # Start the indexes again from the current tree. O(n log n)
        self.nameIndex = AVLTree()
        self.extMap = HashMap()
        root = self.explorer.root
        if root is None:
            return
        for node in collectNodes(root):
            if node is not root:
                self.indexNode(node)

    # ---------------- keeping in step ----------------
    def onAdded(self, node):
        # Call after node (and anything inside it) was added to the tree
        self.links.isReady = False                   # built again when somebody asks
        for n in collectNodes(node):
            self.indexNode(n)
        self.explorer.refreshSizes()

    def onRemoved(self, node):
        # Call after node (and anything inside it) was taken out of the tree
        self.links.isReady = False
        for n in collectNodes(node):
            self.unindexNode(n, n.name)
            self.recent.remove(id(n))                # a deleted file leaves the panel
        self.explorer.forgetFolder(node)             # Back and Forward must not open it
        self.explorer.refreshSizes()

    def onRenamed(self, node, oldName):
        # Call after node.name was changed from oldName to its new name
        self.links.isReady = False
        self.unindexNode(node, oldName)
        self.indexNode(node)
        self.explorer.refreshSizes()

    def onMoved(self, node, oldParent):
        # Names do not change when a file moves, so the indexes stay right.
        # Only the folder sizes and the links change.
        self.links.isReady = False
        self.explorer.refreshSizes()

    # ---------------- inside work ----------------
    def indexNode(self, node):
        self.nameIndex.insert(node.name.lower(), node)
        if not node.isFolder:
            ext = extensionOf(node.name)
            if not self.extMap.contains(ext):
                self.extMap.put(ext, [])
            self.extMap.get(ext).append(node)

    def unindexNode(self, node, name):
        # name is the name the node was indexed under (the old name when renaming)
        self.nameIndex.remove(name.lower(), node)
        if not node.isFolder:
            ext = extensionOf(name)
            nodes = self.extMap.get(ext)
            if nodes is None:
                return
            for i in range(len(nodes)):
                if nodes[i] is node:
                    nodes.pop(i)
                    break
            if len(nodes) == 0:
                self.extMap.remove(ext)
