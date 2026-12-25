# Feature 3: Space and duplicates.
#   Biggest files     a min-heap of size k            O(n log k)
#   Exact copies      hash map by size, then by hash  about O(n) plus the bytes read
# This feature only reads. It never changes anything on the disk.

from algorithms.treeTraversal import collectFiles
from core.hashMap import HashMap
from core.heap import Heap
from features.explorer import formatSize
from services.fileHash import partialHash, fullHash, PARTIAL_BYTES


class DuplicateGroup:
    def __init__(self, size, files):
        self.size = size             # size of each file in the group
        self.files = files           # the identical files (at least 2)

    def wastedSpace(self):
        # Space we could recover by keeping one copy
        return self.size * (len(self.files) - 1)


# ---------------- biggest files ----------------
def findLargestFiles(state, k):
    # The k biggest files, biggest first.
    # A min-heap of size k keeps the best k so far. Its top is the smallest of them,
    # so that is the one to throw out when a bigger file arrives.
    root = state.explorer.root
    if root is None or k <= 0:
        return []
    heap = Heap(lambda a, b: a.size < b.size)
    for node in collectFiles(root):
        if heap.size < k:
            heap.push(node)
        elif node.size > heap.peek().size:
            heap.replaceTop(node)
    # popping gives smallest first, so fill the answer from the back
    result = [None] * heap.size
    i = heap.size - 1
    while not heap.isEmpty():
        result[i] = heap.pop()
        i -= 1
    return result


# ---------------- duplicates ----------------
def addToGroup(groups, key, node):
    if not groups.contains(key):
        groups.put(key, [])
    groups.get(key).append(node)


def groupBySize(files):
    # Hash map: size -> list of files with that size. Files of different sizes cannot match
    groups = HashMap()
    for node in files:
        addToGroup(groups, node.size, node)
    return groups


def findDuplicates(state, partialHasher=partialHash, fullHasher=fullHash):
    # Returns (groups, unreadable).
    #   groups      list of DuplicateGroup, the group wasting the most space first
    #   unreadable  list of paths we could not read
    # Steps: group by size -> compare the first 64 KB -> compare the whole file.
    # Each step only runs on files that survived the one before it.
    root = state.explorer.root
    groups = []
    unreadable = []
    if root is None:
        return groups, unreadable
    bySize = groupBySize(collectFiles(root))
    for size in bySize.keys():
        sameSize = bySize.get(size)
        if size == 0 or len(sameSize) < 2:
            continue                 # empty files are not interesting; a lone size has no twin
        byStart = HashMap()
        for node in sameSize:
            try:
                addToGroup(byStart, partialHasher(node.path()), node)
            except OSError:
                unreadable.append(node.path())
        for start in byStart.keys():
            candidates = byStart.get(start)
            if len(candidates) < 2:
                continue
            if size <= PARTIAL_BYTES:
                # the whole file was inside the part we hashed, so this is already exact
                groups.append(DuplicateGroup(size, candidates))
                continue
            byWhole = HashMap()
            for node in candidates:
                try:
                    addToGroup(byWhole, fullHasher(node.path()), node)
                except OSError:
                    unreadable.append(node.path())
            for whole in byWhole.keys():
                twins = byWhole.get(whole)
                if len(twins) >= 2:
                    groups.append(DuplicateGroup(size, twins))
    return orderByWaste(groups), unreadable


def orderByWaste(groups):
    # Biggest waste first, using a max-heap
    heap = Heap(lambda a, b: a.wastedSpace() > b.wastedSpace())
    for group in groups:
        heap.push(group)
    result = []
    while not heap.isEmpty():
        result.append(heap.pop())
    return result


def showRecoverableSpace(groups):
    # Total bytes we would free by keeping one copy of every group
    total = 0
    for group in groups:
        total += group.wastedSpace()
    return total


# ---------------- showing ----------------
def displaySpaceReport(state, k, groups):
    # Lines of text: the biggest files, then the duplicate groups, then the total
    lines = ["Biggest files:"]
    for node in findLargestFiles(state, k):
        lines.append("  " + formatSize(node.size) + "   " + node.path())
    lines.append("")
    if len(groups) == 0:
        lines.append("No duplicate files found.")
    else:
        lines.append("Duplicate files:")
        for group in groups:
            lines.append("  " + str(len(group.files)) + " copies of " + formatSize(group.size)
                         + " (waste " + formatSize(group.wastedSpace()) + ")")
            for node in group.files:
                lines.append("      " + node.path())
        lines.append("")
        lines.append("You can recover " + formatSize(showRecoverableSpace(groups)))
    return lines
