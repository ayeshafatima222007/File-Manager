# Tree traversals: ways of visiting every node in a tree.
# Post-order (children first, then the parent) adds up folder sizes.
# Pre-order (parent first, then the children) lists all the files.
# Both visit each node once, so both are O(n).


def calculateFolderSize(node):
    # Post-order: work out every child first, then add them up for the parent
    if not node.isFolder:
        return node.size             # a file already knows its own size
    total = 0
    for child in node.children:
        total += calculateFolderSize(child)
    node.size = total                # the parent is finished last
    return total


def collectFiles(node):
    # Pre-order: every file under node, in the order they appear in the tree
    result = []
    addFiles(node, result)
    return result


def addFiles(node, result):
    if not node.isFolder:
        result.append(node)
        return
    for child in node.children:
        addFiles(child, result)


def collectNodes(node):
    # Pre-order: node itself, then everything under it (files and folders)
    result = []
    addNodes(node, result)
    return result


def addNodes(node, result):
    result.append(node)
    for child in node.children:
        addNodes(child, result)


def findByPath(root, path):
    # The node at this full path (like "C:/data/docs/a.pdf"), or None. O(depth * k)
    if path == root.name:
        return root
    prefix = root.name
    if not prefix.endswith("/"):
        prefix = prefix + "/"
    if not path.startswith(prefix):
        return None
    node = root
    for part in path[len(prefix):].split("/"):
        node = node.findChild(part)
        if node is None:
            return None
    return node


def countNodes(node):
    # How many files and folders are in the tree, including node itself
    total = 1
    for child in node.children:
        total += countNodes(child)
    return total
