# Feature 6: auto-organize and the sort comparison.
#
# Auto-organize puts the files of one folder into subfolders, by type or by month.
# First comes a preview, which changes nothing. After the user confirms, exactly that is done.
#
# The sort comparison runs all six sorts on the same list and shows the times.

from algorithms.fileNames import extensionOf, longestName, nameProblem
from algorithms.mergeSort import mergeSort
from algorithms.quickSort import quickSort
from algorithms.radixSort import radixSort
from algorithms.simpleSorts import bubbleSort, insertionSort, selectionSort
from core.hashMap import HashMap
from features.dependencyCheck import usedByText
from features.explorer import isInside
from features.fileActions import (createFolder, endGroup, joinPath, lastName, moveFile, removeNewFolder,
                                  startGroup)
from services.fileSystem import isRealFolder, monthOf, namesIn, pathExists, preciseTime

# With more numbers the O(n^2) sorts would freeze the window
mostNumbers = 5000

# Name, function and complexity. Merge sort is first: the others are checked against it
allSorts = [
    ("Merge sort", mergeSort, "O(n log n)"),
    ("Radix sort", radixSort, "O(d * n)"),
    ("Quick sort", quickSort, "O(n log n) average, O(n^2) worst"),
    ("Insertion sort", insertionSort, "O(n^2), O(n) if already sorted"),
    ("Bubble sort", bubbleSort, "O(n^2), O(n) if already sorted"),
    ("Selection sort", selectionSort, "O(n^2)"),
]

# The rules: folder name and the extensions that belong in it
typeRules = [
    ("Images", [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tif", ".tiff", ".ico", ".heic"]),
    ("Videos", [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".webm", ".flv", ".m4v", ".mpg", ".mpeg"]),
    ("Music", [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"]),
    ("Documents", [".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".xls", ".xlsx", ".ods", ".csv",
                   ".ppt", ".pptx", ".odp", ".epub"]),
    ("Archives", [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"]),
    ("Programs", [".exe", ".msi", ".apk", ".dmg", ".deb"]),
    ("Code", [".py", ".html", ".htm", ".css", ".js", ".ts", ".json", ".xml", ".java", ".c", ".cpp", ".h",
              ".cs", ".php", ".sql", ".ipynb", ".sh", ".bat"]),
]
otherFolder = "Other"
unknownDate = "Unknown date"

# Windows looks for these files in their place, so they are never moved. In lowercase
systemFiles = ["desktop.ini", "thumbs.db"]


class PlannedMove:
    def __init__(self, node, folderName, newName, isRenamed):
        self.node = node
        self.folderName = folderName     # the folder it goes to, inside the chosen folder
        self.newName = newName           # the name it gets there
        self.isRenamed = isRenamed       # True if its own name is taken there
        self.warning = ""                # which files use it, or an empty text


class OrganizePreview:
    def __init__(self, folder, mode):
        self.folder = folder             # the node of the chosen folder
        self.mode = mode                 # "type" or "date"
        self.moves = []                  # PlannedMove, in the order they will be done
        self.newFolders = []             # names that must be created
        self.leftOut = []                # names of files that stay where they are
        self.namesOnDisk = []            # what was in the folder, to notice a change later


class OrganizeResult:
    def __init__(self):
        self.moved = 0
        self.problems = []               # list of (path, reason)


class SortResult:
    def __init__(self, name, seconds, complexity, sameOrder):
        self.name = name
        self.seconds = seconds
        self.complexity = complexity     # text, like "O(n log n)"
        self.sameOrder = sameOrder       # True if the answer is the same as from merge sort


# ---------------- the rules ----------------
def makeRules():
    # Hash map: extension -> folder name. O(r) for r extensions
    rules = HashMap()
    for folderName, extensions in typeRules:
        for extension in extensions:
            rules.put(extension, folderName)
    return rules


def folderForType(rules, name):
    # O(1) on average
    return rules.get(extensionOf(name), otherFolder)


def folderForDate(node):
    month = monthOf(node.modified)
    return month if month != "" else unknownDate


# ---------------- the keys for the sorts ----------------
def sameName(name):
    return name


def lowerName(node):
    return node.name.lower()


def dateOf(node):
    return int(node.modified)            # radix sort needs whole numbers


def lowerFolder(move):
    return move.folderName.lower()


# ---------------- the preview ----------------
def previewOrganize(state, folder, mode):
    # What organizing would do. Changes nothing. mode is "type" or "date".
    # O(n log n) for n files, because of the sort by name. If the graph of the links is out of
    # date, it is built first, and that can read files
    if mode != "type" and mode != "date":
        raise ValueError("unknown way to organize: " + str(mode))
    if not isInside(folder, state.explorer.root):
        raise ValueError("this folder is not in the folder that is open now")
    if not folder.isFolder:
        raise ValueError(folder.name + " is not a folder")
    if not pathExists(folder.path()):
        raise ValueError(folder.path() + " does not exist any more")
    preview = OrganizePreview(folder, mode)
    preview.namesOnDisk = mergeSort(namesIn(folder.path()), sameName)
    onDisk = namesMap(preview.namesOnDisk)
    files = filesToMove(preview, onDisk)

    if mode == "date":
        for node in radixSort(files, dateOf):        # stable: files of one second stay by name
            preview.moves.append(PlannedMove(node, folderForDate(node), node.name, False))
    else:
        rules = makeRules()
        moves = []
        for node in files:
            moves.append(PlannedMove(node, folderForType(rules, node.name), node.name, False))
        preview.moves = mergeSort(moves, lowerFolder)        # stable: still by name inside a folder
    chooseNames(preview, onDisk)
    for move in preview.moves:
        move.warning = usedByText(state, move.node)          # here, because isSamePreview compares it
    return preview


def namesMap(names):
    # Hash map of the names that are taken. In lowercase, because for Windows A.txt and
    # a.txt are the same name
    taken = HashMap()
    for name in names:
        taken.put(name.lower(), True)
    return taken


def filesToMove(preview, onDisk):
    # The files directly inside the folder, by name. The ones that must stay go to leftOut
    files = []
    for child in preview.folder.children:
        # a file that another program removed after the scan is not there to be moved
        if not child.isFolder and onDisk.contains(child.name.lower()):
            files.append(child)
    result = []
    for node in mergeSort(files, lowerName):
        if mustStay(node.name):
            preview.leftOut.append(node.name)
        else:
            result.append(node)
    return result


def mustStay(name):
    # A name that is not allowed could not be moved, so the preview must not promise it
    return name.startswith(".") or name.lower() in systemFiles or nameProblem(name) != ""


def chooseNames(preview, onDisk):
    # Fill in the real folder name and the final file name of every move
    realNames = HashMap()                # wanted folder name -> the name we really use
    takenIn = HashMap()                  # wanted folder name -> hash map of its taken names
    for move in preview.moves:
        wanted = move.folderName
        if not realNames.contains(wanted):
            existing = findFolder(preview.folder, wanted)
            if existing is not None:
                realNames.put(wanted, existing.name)
                takenIn.put(wanted, namesMap(namesIn(existing.path())))
            else:
                name = freeName(onDisk, wanted, "")
                realNames.put(wanted, name)
                takenIn.put(wanted, HashMap())
                preview.newFolders.append(name)
        taken = takenIn.get(wanted)
        move.folderName = realNames.get(wanted)
        move.newName = freeName(taken, move.node.name, extensionOf(move.node.name))
        move.isRenamed = move.newName != move.node.name
        taken.put(move.newName.lower(), True)        # the next file cannot have it


def findFolder(folder, name):
    # The folder with this name, also with other capital letters, or None. O(k)
    found = folder.findChild(name)                   # the exact name is better
    if found is None:
        for child in folder.children:
            if child.isFolder and child.name.lower() == name.lower():
                found = child
                break
    if found is not None and found.isFolder and isRealFolder(found.path()):
        return found
    if isRealFolder(joinPath(folder.path(), name)):
        raise ValueError("the folder " + name + " is new on the disk. Scan again first")
    return None


def freeName(taken, name, extension):
    # name itself, or the first free one of report (1).pdf, report (2).pdf and so on.
    # Each check is O(1) on average
    if not taken.contains(name.lower()):
        return name
    start = name[:len(name) - len(extension)]
    extension = name[len(start):]                    # with its own capital letters
    number = 1
    while True:
        ending = " (" + str(number) + ")" + extension
        newName = start[:longestName - len(ending)] + ending     # never longer than allowed
        if not taken.contains(newName.lower()):
            return newName
        number += 1


def countText(count):
    return str(count) + (" file" if count == 1 else " files")


def formatPreview(preview):
    # Lines of text for the window, grouped by folder. O(n)
    isNew = namesMap(preview.newFolders)
    groups = HashMap()                   # folder name -> its moves
    order = []                           # the folder names, in the order of the moves
    for move in preview.moves:
        if not groups.contains(move.folderName):
            groups.put(move.folderName, [])
            order.append(move.folderName)
        groups.get(move.folderName).append(move)
    lines = []
    for name in order:
        moves = groups.get(name)
        lines.append(name + "   " + countText(len(moves))
                     + ("   new folder" if isNew.contains(name.lower()) else ""))
        for move in moves:
            line = "    " + move.node.name
            if move.isRenamed:
                line += " -> " + move.newName
            if move.warning != "":
                line += "   Warning: " + move.warning
            lines.append(line)
    if len(lines) == 0:
        lines.append("Nothing to organize.")
    if len(preview.leftOut) > 0:
        lines.append("Left out   " + countText(len(preview.leftOut)))
        for name in preview.leftOut:
            lines.append("    " + name)
    return lines


# ---------------- doing it ----------------
def organizeByType(state, preview):
    return organize(state, preview, "type")


def organizeByDate(state, preview):
    return organize(state, preview, "date")


def organize(state, preview, mode):
    # Do exactly what the preview shows, as one undo group. Returns an OrganizeResult.
    # O(n) moves, and each one saves the history
    if preview.mode != mode:
        raise ValueError("this preview is for organizing by " + preview.mode)
    checkUnchanged(state, preview)
    if len(preview.moves) == 0:
        raise ValueError("there is nothing to organize in this folder")
    result = OrganizeResult()
    path = preview.folder.path()
    name = lastName(path) if lastName(path) != "" else path          # "C:/" has no last name
    startGroup(state, "Organize " + name + " by " + mode)
    try:
        moveAll(state, preview, result)
    finally:
        endGroup(state)
    return result


def checkUnchanged(state, preview):
    # Make the preview again. Nothing has moved yet, so it is safe to stop here
    message = "the folder has changed. Scan it again and open the preview again"
    try:
        now = previewOrganize(state, preview.folder, preview.mode)
    except ValueError as error:
        raise ValueError(message + ": " + str(error)) from error
    if not isSamePreview(preview, now):
        raise ValueError(message)


def isSamePreview(a, b):
    if a.namesOnDisk != b.namesOnDisk or a.newFolders != b.newFolders or a.leftOut != b.leftOut:
        return False
    if len(a.moves) != len(b.moves):
        return False
    for i in range(len(a.moves)):
        x = a.moves[i]
        y = b.moves[i]
        if x.node is not y.node or x.folderName != y.folderName or x.newName != y.newName:
            return False
        if x.isRenamed != y.isRenamed or x.warning != y.warning:
            return False
    return True


def moveAll(state, preview, result):
    # A file that cannot be moved is reported, and the others go on
    folders = HashMap()                  # folder name -> its node, None while it must be created
    for name in preview.newFolders:
        folders.put(name, None)
    for move in preview.moves:
        name = move.folderName
        if not folders.contains(name):
            folders.put(name, preview.folder.findChild(name))
        path = move.node.path()
        isNew = folders.get(name) is None
        try:
            if isNew:
                folders.put(name, createFolder(state, preview.folder, name))
            moveFile(state, move.node, folders.get(name), newName=move.newName)
            result.moved += 1
        except (OSError, ValueError) as error:
            result.problems.append((path, str(error)))
            # Do not leave an empty folder. The next file that needs it creates it again.
            # Done at once, because now createFolder is still the newest action
            if isNew and folders.get(name) is not None and removeNewFolder(state, folders.get(name)):
                folders.put(name, None)


# ---------------- the numbers ----------------
def makeNumbers(count, order):
    # count whole numbers that look like file sizes, from 0 to about 33 million bytes.
    # order is "random", "sorted" or "reversed". The same call always gives the same list.
    # O(n) for random, O(n log n) for the others
    if order != "random" and order != "sorted" and order != "reversed":
        raise ValueError("unknown order: " + str(order))
    numbers = randomNumbers(count)
    if order == "random":
        return numbers
    numbers = mergeSort(numbers, sameNumber)
    if order == "sorted":
        return numbers
    backwards = []
    for i in range(len(numbers) - 1, -1, -1):
        backwards.append(numbers[i])
    return backwards


def randomNumbers(count):
    # Linear congruential generator: each value is worked out from the one before it.
    # The numbers look random, but they are the same every time
    numbers = []
    value = 1
    for i in range(count):
        value = (value * 1103515245 + 12345) % 2147483648    # 2147483648 is 2^31
        numbers.append(value // 64)      # the lowest bits repeat quickly, so we drop them
    return numbers


# ---------------- the comparison ----------------
def sameNumber(number):
    # The key for a list of plain numbers: the number itself
    return number


def secondsOf(result):
    return result.seconds


def compareSortPerformance(numbers):
    # Time all six sorts on the same list. Returns a list of SortResult, fastest first.
    # O(n^2), because of the simple sorts
    if len(numbers) > mostNumbers:
        raise ValueError("at most " + str(mostNumbers) + " numbers can be compared")
    results = []
    expected = None
    for name, sort, complexity in allSorts:
        start = preciseTime()
        answer = sort(numbers, sameNumber)
        seconds = preciseTime() - start
        if expected is None:
            expected = answer            # the answer of merge sort, which runs first
        results.append(SortResult(name, seconds, complexity, answer == expected))
    return mergeSort(results, secondsOf)


# ---------------- showing ----------------
def formatSortResults(results):
    # Lines of text for the window: one per sort, in the order of the list
    lines = []
    for result in results:
        time = format(result.seconds * 1000, ".2f") + " ms"
        order = "same order" if result.sameOrder else "DIFFERENT ORDER"
        lines.append(result.name + "   " + time + "   " + result.complexity + "   " + order)
    if len(lines) == 0:
        lines.append("Nothing to compare.")
    return lines
