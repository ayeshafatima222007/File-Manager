# Feature 7: Dependency check.
# Finds which files link to each other, and warns before a file is deleted that others need.
#
# The links are kept in our graph: an arrow from a to b means "a uses b".
# The graph is built only when somebody asks for it. The hooks of AppState only say that it
# is out of date, so moving 600 files does not build it 600 times.
#
# This feature only reads. It never changes a file, and it never runs the code of one.

from algorithms.fileNames import extensionOf
from algorithms.graphAlgorithms import deleteOrder, dijkstra, findLoops
from algorithms.linkFinder import cleanTarget, markdownLinks, pythonImports, webLinks
from algorithms.mergeSort import mergeSort
from algorithms.treeTraversal import collectFiles
from core.graph import Graph
from core.hashMap import HashMap
from features.explorer import isInside
from services.fileSystem import readText

# More names than this do not fit in one line of the preview
mostNames = 3

# How bad it is when a link breaks, by the type of the file that has the link. Lower is worse
codeCost = 1                             # a program may stop working
pageCost = 2                             # a web page loses a picture or a link
noteCost = 5                             # only a link in a note is dead


class ReadFile:
    # What we remember of a file that was read
    def __init__(self, node, extension, targets):
        self.node = node
        self.extension = extension
        self.targets = targets           # as they are written in the file


class Links:
    # AppState holds one of these as state.links
    def __init__(self):
        self.clear()

    def clear(self):
        # Forget everything, also the files that were read. For a new scan
        self.alreadyRead = HashMap()     # id(node) -> ReadFile
        self.startAgain()

    def startAgain(self):
        # An empty graph. What was read from the files is kept
        self.graph = Graph()             # the nodes are full paths
        self.isReady = False
        self.rootPath = ""               # the open folder when the graph was built
        self.problems = []               # list of (path, reason) for files we could not read
        self.nodeOf = HashMap()          # path -> tree node, for every file
        self.nodeOfLower = HashMap()     # the same with the path in lowercase


class AffectedFile:
    # A file that breaks
    def __init__(self, node, cost, steps, through):
        self.node = node
        self.cost = cost                 # the lowest cost of a way to it. Lower is worse
        self.steps = steps               # 1 means it uses the deleted file directly
        self.through = through           # the node of the file before it on the way


class FileLinks:
    # The direct links of one file
    def __init__(self, node, uses, usedBy):
        self.node = node
        self.uses = uses
        self.usedBy = usedBy


# ---------------- building the graph ----------------
def buildGraph(state):
    # Read the files and build the graph. A file that was read before is not read again.
    # O(n log n + c + E) on average for n files with c characters to read and E links
    links = state.links
    links.startAgain()
    root = state.explorer.root
    if root is not None:
        links.rootPath = root.name
        # by path, so the order in which the disk lists the files does not change any answer
        files = mergeSort(collectFiles(root), pathOf)
        for node in files:               # all files must be known before we look for targets
            path = node.path()
            links.nodeOf.put(path, node)
            if not links.nodeOfLower.contains(path.lower()):
                links.nodeOfLower.put(path.lower(), node)
        for node in files:
            try:
                targets = targetsIn(links, node)
            except (OSError, ValueError) as error:
                links.problems.append((node.path(), str(error)))
                continue                 # the others go on
            addLinks(links, node, targets)
    links.isReady = True


def makeReady(state):
    # Build the graph only if something changed. O(1) if it is ready.
    # Undo can move the open folder itself. Then all paths are different, and no hook tells us
    root = state.explorer.root
    rootPath = root.name if root is not None else ""
    if not state.links.isReady or state.links.rootPath != rootPath:
        buildGraph(state)


def targetsIn(links, node):
    # The targets written in this file. It is read only if we do not remember it
    extension = extensionOf(node.name)
    if extension == ".py":
        findTargets = pythonImports
    elif extension == ".html" or extension == ".htm":
        findTargets = webLinks
    elif extension == ".md":
        findTargets = markdownLinks
    else:
        return []                        # a photo has no links, so it is never opened
    known = links.alreadyRead.get(id(node))
    # "is" makes sure that it is the same node: Python can use the id of a deleted object again
    if known is not None and known.node is node and known.extension == extension:
        return known.targets
    targets = findTargets(readText(node.path()))
    links.alreadyRead.put(id(node), ReadFile(node, extension, targets))
    return targets


def addLinks(links, node, targets):
    # Add an edge for every target that is a file in the scanned folder
    isPython = extensionOf(node.name) == ".py"
    for target in targets:
        path = target + ".py" if isPython else cleanTarget(target)
        found = findTarget(links, node, path)
        if found is not None and found is not node:
            links.graph.addEdge(node.path(), found.path())


def findTarget(links, node, relativePath):
    # The file that relativePath means, seen from the folder of node, or None.
    # O(length of the path)
    if relativePath == "":
        return None
    parts = node.path().split("/")
    parts.pop()                          # the name of the file itself, so its folder is left
    for part in relativePath.split("/"):
        if part == "..":
            if len(parts) > 1:           # there is nothing above the drive
                parts.pop()
        elif part != "" and part != ".":
            parts.append(part)
    path = "/".join(parts)
    # the exact name is better, but for Windows Helper.py and helper.py are the same
    exact = links.nodeOf.get(path)
    if exact is not None:
        return exact
    return links.nodeOfLower.get(path.lower())


# ---------------- small helpers ----------------
def checkNode(state, node):
    if not isInside(node, state.explorer.root):
        raise ValueError("this file is not in the folder that is open now")


def nodesOf(state, paths):
    # The tree nodes for these paths, in the same order
    nodes = []
    for path in paths:
        nodes.append(state.links.nodeOf.get(path))
    return nodes


def pathOf(node):
    return node.path()


def nameKey(node):
    # Sort by name. The path decides between two files with the same name
    return node.name.lower(), node.path()


def affectedNameKey(affected):
    return nameKey(affected.node)


def costOfAffected(affected):
    return affected.cost


def costOfLink(node):
    # The cost of a link that is written in this file. Only these types can have links
    extension = extensionOf(node.name)
    if extension == ".py":
        return codeCost
    if extension == ".md":
        return noteCost
    return pageCost


def firstNameKey(nodes):
    return nameKey(nodes[0])


# ---------------- the questions ----------------
def extractLinks(state, node):
    # The files that this file links to, in the order of the text. O(k) for k links
    checkNode(state, node)
    makeReady(state)
    path = node.path()
    if not state.links.graph.hasNode(path):
        return []
    return nodesOf(state, state.links.graph.uses(path))


def findAffectedFiles(state, node):
    # What breaks if this file or folder is deleted: Dijkstra on "used by".
    # Returns AffectedFile objects, the worst (lowest cost) first, then by name.
    # O((V + E) log V) for Dijkstra, O(d log d) to sort the d deleted files, and O(a log a) to sort
    # the a files it finds
    checkNode(state, node)
    makeReady(state)
    graph = state.links.graph
    deleted = []                         # a file gives itself, a folder all files inside it
    for f in mergeSort(collectFiles(node), pathOf):      # the same order on every computer
        if graph.hasNode(f.path()):
            deleted.append(f.path())

    # One search for all deleted files: it starts at a point that is not a file, and from there
    # one step that costs nothing leads to each deleted file. So the real number of steps is
    # one less
    start = ""

    def nextOf(path):
        if path == start:
            return deleted
        return graph.usedBy(path)

    def costOf(path, user):
        if path == start:
            return 0
        return costOfLink(state.links.nodeOf.get(user))

    result = []
    for way in dijkstra(start, nextOf, costOf):
        if way.steps > 1:                # step 1 are the deleted files themselves
            result.append(AffectedFile(state.links.nodeOf.get(way.node), way.cost, way.steps - 1,
                                       state.links.nodeOf.get(way.cameFrom)))
    # the second sort is stable, so files with equal costs stay sorted by name
    return mergeSort(mergeSort(result, affectedNameKey), costOfAffected)


def findCycles(state):
    # The loops, each a list of nodes, by name. The time is that of findLoops:
    # O(V + E) without a loop, O(S * (V + E)) at worst for S stuck files
    makeReady(state)
    cycles = []
    for loop in findLoops(state.links.graph):
        cycles.append(mergeSort(nodesOf(state, loop), nameKey))
    return mergeSort(cycles, firstNameKey)


def safeDeleteOrder(state):
    # (order, stuck): first the files that nothing uses. stuck are the files that are in a
    # loop or used by one. O(V + E)
    makeReady(state)
    order, stuck = deleteOrder(state.links.graph)
    return nodesOf(state, order), nodesOf(state, stuck)


def showLinks(state, node):
    # The direct links in both directions, by name. O(k log k) for k links
    checkNode(state, node)
    makeReady(state)
    graph = state.links.graph
    path = node.path()
    if not graph.hasNode(path):
        return FileLinks(node, [], [])
    uses = mergeSort(nodesOf(state, graph.uses(path)), nameKey)
    usedBy = mergeSort(nodesOf(state, graph.usedBy(path)), nameKey)
    return FileLinks(node, uses, usedBy)


# ---------------- showing ----------------
def shownNames(state, nodes):
    # Hash map: path -> the text to show. Normally that is the name. If two different files
    # have the same name, it also shows the folders, from the open folder down. O(k)
    firstWithName = HashMap()
    isTwice = HashMap()
    for node in nodes:
        name = node.name.lower()
        if not firstWithName.contains(name):
            firstWithName.put(name, node)
        elif firstWithName.get(name) is not node:
            isTwice.put(name, True)
    rootPath = state.explorer.root.name
    # "C:/data/files" -> start at "files". A drive root such as "C:/" is shown completely
    start = 0 if rootPath.endswith("/") else rootPath.rfind("/") + 1
    shown = HashMap()
    for node in nodes:
        path = node.path()
        shown.put(path, path[start:] if isTwice.contains(node.name.lower()) else node.name)
    return shown


def joinNames(shown, nodes):
    names = []
    for node in nodes:
        names.append(shown.get(node.path()))
    return ", ".join(names)


def addProblemLine(state, lines):
    # Say it honestly if a file could not be read, because it may have a link we do not know
    count = len(state.links.problems)
    if count > 0:
        files = "1 file" if count == 1 else str(count) + " files"
        lines.append(files + " could not be read, so this check may not be complete.")


def usedByText(state, node):
    # Short text for the preview of auto-organize, or an empty text. O(k log k) for k users
    users = showLinks(state, node).usedBy
    if len(users) == 0:
        return ""
    shown = shownNames(state, [node] + users)
    text = "used by " + joinNames(shown, users[:mostNames])
    if len(users) > mostNames:
        text += " and " + str(len(users) - mostNames) + " more"
    return text


def formatWarning(state, node):
    # Lines for the warning dialog. Empty if nothing breaks and every file could be read.
    # Same time as findAffectedFiles
    affectedFiles = findAffectedFiles(state, node)
    nodes = [node]
    for affected in affectedFiles:
        nodes.append(affected.node)
        nodes.append(affected.through)
    shown = shownNames(state, nodes)
    lines = []
    for affected in affectedFiles:       # the worst ones come first
        name = shown.get(affected.node.path())
        through = shown.get(affected.through.path())
        if affected.steps > 1:
            lines.append(name + " needs it through " + through)
        elif node.isFolder:
            lines.append(name + " uses " + through + " inside it")
        else:
            lines.append(name + " uses it")
    addProblemLine(state, lines)
    return lines


def formatLinks(state, node):
    # Lines with the direct links of one file
    links = showLinks(state, node)
    shown = shownNames(state, [node] + links.uses + links.usedBy)
    lines = [shown.get(node.path())]
    if len(links.uses) > 0:
        lines.append("    uses " + joinNames(shown, links.uses))
    if len(links.usedBy) > 0:
        lines.append("    used by " + joinNames(shown, links.usedBy))
    if len(lines) == 1:
        lines.append("    no links")
    addProblemLine(state, lines)
    return lines


def formatCycles(state):
    # One line for each loop
    lines = []
    for loop in findCycles(state):
        lines.append("Loop of " + str(len(loop)) + " files: " + joinNames(shownNames(state, loop), loop))
    if len(lines) == 0:
        lines.append("No loops found.")
    addProblemLine(state, lines)
    return lines
