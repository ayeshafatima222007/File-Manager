# The numbers of the Overview page: which types of files and which subfolders use the space.
# One walk over the files of a folder, a hash map from type to files, and merge sort for
# "biggest first". This feature only reads the tree. It never opens a file.

from algorithms.mergeSort import mergeSort
from algorithms.treeTraversal import collectFiles
from core.hashMap import HashMap
from features.organizer import folderForType, makeRules

mostParts = 8                            # more blocks than this are too small to read


class TypeShare:
    # All files of one type, like "Videos"
    def __init__(self, kind):
        self.kind = kind                 # the folder name that auto-organize uses for it
        self.size = 0
        self.files = []


class Part:
    # One block: a subfolder, or several things together
    def __init__(self, node, name, size, kind, fileCount):
        self.node = node                 # None if it is not one subfolder
        self.name = name
        self.size = size
        self.kind = kind                 # the type that uses the most space in it
        self.fileCount = fileCount


class Overview:
    def __init__(self, folder):
        self.folder = folder
        self.size = folder.size
        self.fileCount = 0
        self.types = []                  # TypeShare, biggest first
        self.largest = None              # the biggest file, or None
        self.parts = []                  # Part, biggest first


def biggestFirst(item):
    return -item.size


def groupByType(files, rules):
    # TypeShare for every type that is there, biggest first. O(n) on average: there are only
    # a few types, so sorting them costs nothing
    groups = HashMap()
    for node in files:
        kind = folderForType(rules, node.name)
        if not groups.contains(kind):
            groups.put(kind, TypeShare(kind))
        group = groups.get(kind)
        group.size += node.size
        group.files.append(node)
    byName = mergeSort(groups.values(), lambda group: group.kind)      # equal sizes: by name
    return mergeSort(byName, biggestFirst)


def mainKind(files, rules):
    types = groupByType(files, rules)
    return types[0].kind if len(types) > 0 else ""


def makeOverview(folder):
    # Everything the page shows for this folder. O(n + c log c) for n files and c subfolders
    rules = makeRules()
    files = collectFiles(folder)
    result = Overview(folder)
    result.fileCount = len(files)
    result.types = groupByType(files, rules)
    for node in files:
        if result.largest is None or node.size > result.largest.size:
            result.largest = node
    result.parts = partsOf(folder, rules)
    return result


def partsOf(folder, rules):
    # The subfolders and the files that are directly in the folder. Empty ones have no block
    parts = []
    direct = []
    directSize = 0
    for child in folder.children:
        if not child.isFolder:
            direct.append(child)
            directSize += child.size
        elif child.size > 0:
            files = collectFiles(child)
            parts.append(Part(child, child.name, child.size, mainKind(files, rules), len(files)))
    if directSize > 0:
        parts.append(Part(None, "Files in this folder", directSize, mainKind(direct, rules), len(direct)))
    parts = mergeSort(parts, biggestFirst)
    if len(parts) <= mostParts:
        return parts
    shown = parts[:mostParts - 1]
    restSize = 0
    restCount = 0
    for part in parts[mostParts - 1:]:
        restSize += part.size
        restCount += part.fileCount
    shown.append(Part(None, str(len(parts) - len(shown)) + " smaller ones", restSize, "", restCount))
    return shown


def filesOfKind(folder, kind):
    # All files of one type in the folder and below it, biggest first. O(n + k log k)
    for group in groupByType(collectFiles(folder), makeRules()):
        if group.kind == kind:
            return mergeSort(group.files, biggestFirst)
    return []
