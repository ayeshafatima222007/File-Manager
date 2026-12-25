# Feature 2: Smart search.
# Three searches, each using the structure that suits it:
#   by the start of a name   AVL tree      O(log n + k)
#   by file type             hash map      O(1) + k
#   contains (extra)         plain scan    O(n)
# Every search returns a list of tree nodes. Capital letters make no difference.

from algorithms.fileNames import extensionOf, normalizeExtension
from algorithms.treeTraversal import collectNodes
from features.explorer import formatSize


def searchByPrefix(state, prefix):
    # Files and folders whose name starts with prefix, in alphabetical order
    prefix = prefix.strip().lower()
    if prefix == "":
        return []                    # nothing typed yet, so show nothing
    return state.nameIndex.prefixSearch(prefix)


def searchByType(state, ext):
    # Every file with this extension. "pdf", ".pdf" and ".PDF" all work
    ext = normalizeExtension(ext)
    nodes = state.extMap.get(ext)
    result = []
    if nodes is not None:
        for node in nodes:
            result.append(node)
    return result


def filterByType(nodes, ext):
    # Keep only the files with this extension (the type filter next to the search box)
    ext = normalizeExtension(ext)
    if ext == "":
        return nodes
    result = []
    for node in nodes:
        if not node.isFolder and extensionOf(node.name) == ext:
            result.append(node)
    return result


def searchByPrefixAndType(state, prefix, ext):
    # Type "rep", then filter by ".pdf"
    return filterByType(searchByPrefix(state, prefix), ext)


def searchContains(state, text):
    # Names that contain text anywhere, like "final" in "report_final". O(n), so slower
    text = text.strip().lower()
    result = []
    root = state.explorer.root
    if text == "" or root is None:
        return result
    for node in collectNodes(root):
        if node is not root and text in node.name.lower():
            result.append(node)
    return result


def formatResults(nodes):
    # One line of text per result, for showing in the window
    lines = []
    for node in nodes:
        mark = "[folder] " if node.isFolder else ""
        lines.append(mark + node.path() + "   " + formatSize(node.size))
    return lines
