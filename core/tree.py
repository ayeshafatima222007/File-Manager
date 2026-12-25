# Tree: a family tree. A folder is a parent and the things inside it are its children.
# Each node is one file or one folder. The root is the folder the user chose.


class TreeNode:
    def __init__(self, name, isFolder=False, size=0, modified=0):
        self.name = name             # file or folder name (the root keeps the full path)
        self.isFolder = isFolder
        self.size = size             # bytes. For a folder it is filled in by calculateFolderSize
        self.modified = modified     # last modified time as a number
        self.parent = None           # the folder this node is inside (None for the root)
        self.children = []           # what is inside (only folders have children)

    # ---------------- changing the tree ----------------
    def addChild(self, node):
        # Put node inside this folder. O(1)
        if not self.isFolder:
            raise ValueError("a file cannot have children")
        node.parent = self
        self.children.append(node)

    def removeChild(self, node):
        # Take node out of this folder. Returns True if it was there. O(k) for k children
        for i in range(len(self.children)):
            if self.children[i] is node:
                self.children.pop(i)
                node.parent = None
                return True
        return False

    # ---------------- reading ----------------
    def findChild(self, name):
        # The child with this exact name, or None. O(k) for k children
        for child in self.children:
            if child.name == name:
                return child
        return None

    def path(self):
        # Full path from the root down to this node, joined with "/". O(depth)
        parts = []
        node = self
        while node is not None:
            parts.append(node.name)
            node = node.parent
        # parts goes from this node up to the root, so read it backwards
        result = ""
        i = len(parts) - 1
        while i >= 0:
            result = result + parts[i]
            if i > 0 and not result.endswith("/"):     # a drive root is "C:/" already
                result = result + "/"
            i -= 1
        return result

    def isRoot(self):
        return self.parent is None
