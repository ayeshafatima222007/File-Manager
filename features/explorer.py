# Feature 1: Folder explorer.
# Scans a folder into a tree, shows one folder at a time, and has Back and Forward
# buttons that work like a web browser (two stacks).

from core.stack import Stack
from algorithms.treeTraversal import calculateFolderSize
from services.fileSystem import scanFolder


def formatSize(size):
    # Bytes as a short readable text, like "1.5 KB"
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    i = 0
    while value >= 1024 and i < len(units) - 1:
        value = value / 1024
        i += 1
    if i == 0:
        return str(int(value)) + " B"
    return str(round(value, 1)) + " " + units[i]


def isInside(node, folder):
    # True if node is folder itself or somewhere below it. Walks up the parents. O(depth)
    while node is not None:
        if node is folder:
            return True
        node = node.parent
    return False


class Explorer:
    def __init__(self):
        self.root = None             # the top of the tree (the folder the user chose)
        self.current = None          # the folder being shown
        self.back = Stack()          # folders we came from
        self.forward = Stack()       # folders we went back from
        self.skipped = []            # things the scan could not read

    # ---------------- scanning ----------------
    def scanFolder(self, path):
        # Read the folder, fill the tree and work out every folder size
        root, skipped = scanFolder(path)
        calculateFolderSize(root)
        self.root = root
        self.current = root
        self.skipped = skipped
        self.back.clear()
        self.forward.clear()

    def rescan(self):
        # Read the same folder again, for the Rescan button
        if self.root is None:
            return
        self.scanFolder(self.root.name)

    def refreshSizes(self):
        # Call after files are moved or deleted, so folder sizes are right again
        if self.root is not None:
            calculateFolderSize(self.root)

    # ---------------- moving around ----------------
    def openFolder(self, name):
        # Go into a folder inside the current one. Returns False if there is none
        if self.current is None:
            return False
        child = self.current.findChild(name)
        if child is None or not child.isFolder:
            return False
        self.back.push(self.current)
        self.forward.clear()         # a new path makes the old forward path meaningless
        self.current = child
        return True

    def goTo(self, folder):
        # Open any folder of the tree, not only one inside the current one. Back returns.
        # False if it is not a folder of this tree, or already open. O(depth)
        if folder is self.current or not folder.isFolder or not isInside(folder, self.root):
            return False
        self.back.push(self.current)
        self.forward.clear()
        self.current = folder
        return True

    def goBack(self):
        if self.back.isEmpty():
            return False
        self.forward.push(self.current)
        self.current = self.back.pop()
        return True

    def goForward(self):
        if self.forward.isEmpty():
            return False
        self.back.push(self.current)
        self.current = self.forward.pop()
        return True

    def canGoBack(self):
        return not self.back.isEmpty()

    def canGoForward(self):
        return not self.forward.isEmpty()

    # ---------------- after a delete ----------------
    def forgetFolder(self, removed):
        # Call after removed was taken out of the tree, so Back and Forward never open it.
        # O(h * depth) for h folders in the history
        if not removed.isFolder:
            return                   # files are never in the history
        self.back = self.stackWithout(self.back, removed)
        self.forward = self.stackWithout(self.forward, removed)
        if isInside(self.current, removed):
            if self.back.isEmpty():
                self.current = self.root
            else:
                self.current = self.back.pop()
        # If the top is the folder already shown, a click would seem to do nothing
        for stack in [self.back, self.forward]:
            if not stack.isEmpty() and stack.peek() is self.current:
                stack.pop()

    def stackWithout(self, stack, removed):
        # New stack in the same order, without removed and everything inside it,
        # and without the same folder twice in a row
        result = Stack()
        folders = stack.itemsTopFirst()
        i = len(folders) - 1
        while i >= 0:                # from the bottom up, so the order stays the same
            folder = folders[i]
            repeated = not result.isEmpty() and result.peek() is folder
            if not repeated and not isInside(folder, removed):
                result.push(folder)
            i -= 1
        return result

    # ---------------- showing ----------------
    def displayTree(self):
        # Lines of text describing the current folder, folders first as they were scanned
        if self.current is None:
            return []
        lines = [self.current.path() + "   " + formatSize(self.current.size)]
        for child in self.current.children:
            mark = "[folder] " if child.isFolder else "         "
            lines.append("  " + mark + child.name + "   " + formatSize(child.size))
        return lines
