# Feature 5: Safe delete, the bin.
# A deleted file is moved to appData/bin and can be put back. Space on the disk is freed
# only when an item is deleted forever: emptyBin or removeOldest.
#
# The bin is built like the LRU cache, from two structures:
#   a doubly linked list keeps the ORDER, oldest at the head and newest at the tail
#   a hash map finds any item by its ID, so we never walk the list to look for one
#
# The safety rule: at any moment a file is in its own place, or in the bin with a record,
# or deleted because the user confirmed it. So the record is saved before the file moves
# in, and removed only after the file moved out. loadBin repairs what a crash left.

from core.hashMap import HashMap
from core.heap import Heap
from core.linkedList import DoublyLinkedList
from algorithms.treeTraversal import calculateFolderSize
from features.explorer import formatSize, isInside
from services.fileSystem import (binPath, cleanPath, currentTime, deleteForever, freePath, listBin,
                                 makeFolder, movePath, partsInside, pathExists, readNode,
                                 removeEmptyFolder)
from services.storage import loadData, saveData

binFile = "bin.json"


# ---------------- the structures ----------------
class BinItem:
    def __init__(self, binId, name, originalPath, isFolder, size, deletedAt):
        self.binId = binId                   # whole number, never used twice
        self.name = name
        self.originalPath = originalPath     # empty if we do not know it
        self.isFolder = isFolder
        self.size = size                     # bytes
        self.deletedAt = deletedAt           # time as a number


class Bin:
    def __init__(self, limit):
        if limit < 1:
            raise ValueError("limit must be at least 1")
        self.limit = limit
        self.order = DoublyLinkedList()      # oldest first
        self.nodes = HashMap()               # ID -> its node in the list
        self.size = 0                        # how many items
        self.totalSize = 0                   # bytes of all items together
        self.nextId = 1                      # the ID for the next deleted item
        self.loaded = False                  # True after loadBin read the saved bin

    # ---------------- changing the bin ----------------
    def add(self, item):
        # Put item in as the newest. The limit is not checked here, because loading keeps
        # every item. O(1)
        if self.nodes.contains(item.binId):
            raise ValueError("ID " + str(item.binId) + " is already in the bin")
        self.nodes.put(item.binId, self.order.addBack(item))
        self.size += 1
        self.totalSize += item.size
        self.reserveId(item.binId)

    def remove(self, binId):
        # Take an item out, also from the middle, and return it. None if it is missing. O(1)
        node = self.nodes.get(binId)
        if node is None:
            return None
        self.order.removeNode(node)          # the map gave us the node, so no searching
        self.nodes.remove(binId)
        self.size -= 1
        self.totalSize -= node.value.size
        return node.value

    def reserveId(self, binId):
        # Make sure binId is never given to a new item. O(1)
        if binId >= self.nextId:
            self.nextId = binId + 1

    # ---------------- reading ----------------
    def get(self, binId):
        # The item with this ID, or None. O(1)
        node = self.nodes.get(binId)
        if node is None:
            return None
        return node.value

    def contains(self, binId):
        return self.nodes.contains(binId)

    def oldest(self):
        # The item that was deleted first, or None. O(1)
        if self.order.head is None:
            return None
        return self.order.head.value

    def getAll(self):
        # All items, newest first. O(n)
        result = []
        node = self.order.tail
        while node is not None:
            result.append(node.value)
            node = node.prev
        return result

    def isFull(self):
        return self.size >= self.limit

    def isEmpty(self):
        return self.size == 0


# ---------------- saving ----------------
def saveBin(state):
    # Write nextId and all items, oldest first. O(n)
    records = []
    for item in state.bin.order.toList():
        record = HashMap()
        record.put("binId", item.binId)
        record.put("name", item.name)
        record.put("originalPath", item.originalPath)
        record.put("isFolder", item.isFolder)
        record.put("size", item.size)
        record.put("deletedAt", item.deletedAt)
        records.append(record)
    data = HashMap()
    data.put("nextId", state.bin.nextId)
    data.put("items", records)
    saveData(binFile, data)


# ---------------- loading ----------------
def loadBin(state):
    # Read the saved bin, once, and repair what a crash left behind.
    # Returns messages for the user. The window should call it at the start and show them.
    # Every function below calls it too, so an empty bin is never saved over the real one.
    # O(n) for n items, plus reading the size of files that have no record
    if state.bin.loaded:
        return []
    messages = []
    fileNames = listBin()                    # these two can raise. The bin is still untouched
    data, problem = loadData(binFile)
    if problem != "":
        messages.append(problem)
    filesLeft = HashMap()                    # files in the bin that have no record yet
    for fileName in fileNames:
        filesLeft.put(fileName, True)
    changed = False
    if data is not None:
        changed = addRecords(state.bin, data, filesLeft, messages)
    if addFilesWithoutRecord(state.bin, fileNames, filesLeft, messages):
        changed = True
    state.bin.loaded = True
    if changed:
        try:
            saveBin(state)
        except OSError as error:
            # not dangerous: the next start makes the same repairs again
            messages.append("The repaired bin list could not be saved: " + str(error))
    return messages


def addRecords(theBin, data, filesLeft, messages):
    # Put the good records in the bin. Returns True if something was wrong or missing
    if not isinstance(data, HashMap) or not isinstance(data.get("items"), list):
        messages.append("The saved bin list has a wrong form and could not be used.")
        records = []
        changed = True
    else:
        records = data.get("items")
        changed = False
    if isinstance(data, HashMap) and isWholeNumber(data.get("nextId")):
        theBin.reserveId(data.get("nextId") - 1)
    else:
        changed = True                       # worked out again from the IDs we find
    for record in records:
        if isinstance(record, HashMap) and isWholeNumber(record.get("binId")):
            theBin.reserveId(record.get("binId"))        # also if the record is dropped below
        item = itemFromRecord(record)
        if item is None or theBin.contains(item.binId):
            messages.append("A damaged record in the bin list was skipped.")
            changed = True
        elif filesLeft.remove(fileNameOf(item)):
            theBin.add(item)
        else:
            changed = True                   # its file never came, or was already put back
    return changed


def addFilesWithoutRecord(theBin, fileNames, filesLeft, messages):
    # Make items again from files that have no record. Returns True if one was added.
    # They become the newest, so they are the last to be deleted forever. A heap gives the
    # lowest ID first, so they keep their own order. O(n log n)
    waiting = Heap(lambda a, b: a.binId < b.binId)
    for fileName in fileNames:
        if not filesLeft.contains(fileName):
            continue
        binId, name = splitFileName(fileName)
        if binId is not None:
            theBin.reserveId(binId)
        item = BinItem(binId, name, "", False, 0, currentTime())
        if binId is None or name == "" or fileNameOf(item) != fileName:
            messages.append(fileName + " in the bin folder does not belong to the bin. It was left there.")
        else:
            waiting.push(item)
    added = False
    while not waiting.isEmpty():
        item = waiting.pop()
        fileName = fileNameOf(item)
        if theBin.contains(item.binId):
            messages.append(fileName + " has the same ID as another item in the bin. It was left there.")
            continue
        try:
            node, skipped = readNode(binPath(item.binId, item.name))
        except OSError as error:
            messages.append(fileName + " in the bin could not be read, so it was left there: " + str(error))
            continue
        item.isFolder = node.isFolder
        item.size = calculateFolderSize(node)
        theBin.add(item)
        added = True
        messages.append(item.name + " was found in the bin without a record. "
                        "It is in the list again, but its original place is not known.")
    return added


def fileNameOf(item):
    # The name binPath gives to the item inside the bin folder
    return str(item.binId) + "_" + item.name


def splitFileName(fileName):
    # "7_a_b.txt" -> (7, "a_b.txt"). (None, "") if it does not start with a number and _
    cut = fileName.find("_")
    if cut < 1:
        return None, ""
    for letter in fileName[:cut]:
        if letter not in "0123456789":
            return None, ""
    return int(fileName[:cut]), fileName[cut + 1:]


def isWholeNumber(value):
    # True and False count as numbers in Python, so they are refused first
    return not isinstance(value, bool) and isinstance(value, int) and value >= 0


def itemFromRecord(record):
    # The BinItem of a saved record, or None if a field is missing or wrong
    if not isinstance(record, HashMap):
        return None
    binId = record.get("binId")
    name = record.get("name")
    originalPath = record.get("originalPath")
    isFolder = record.get("isFolder")
    size = record.get("size")
    deletedAt = record.get("deletedAt")
    if not isWholeNumber(binId) or not isWholeNumber(size) or not isinstance(isFolder, bool):
        return None
    if isinstance(deletedAt, bool) or not isinstance(deletedAt, (int, float)):
        return None
    if not isinstance(name, str) or name == "" or "/" in name or "\\" in name:
        return None
    if not isinstance(originalPath, str):
        return None
    if originalPath != "" and cleanPath(originalPath) != originalPath:
        return None                          # not a full path, so we would restore to a wrong place
    return BinItem(binId, name, originalPath, isFolder, size, deletedAt)


# ---------------- deleting ----------------
def moveToBin(state, node):
    # Delete a file or a folder safely. Returns its BinItem.
    # O(1) for the bin, O(n) to save its list. Another drive: also the bytes are copied
    loadBin(state)
    root = state.explorer.root
    if not isInside(node, root):
        raise ValueError("this item is not in the folder that is open now")
    if node is root:
        raise ValueError("the scanned folder itself cannot be deleted")
    if state.bin.isFull():
        raise ValueError("the bin is full (" + str(state.bin.size) + " items)")
    path = node.path()                       # now, because outside the tree it is only the name
    item = BinItem(state.bin.nextId, node.name, path, node.isFolder, node.size, currentTime())
    target = binPath(item.binId, item.name)

    # 1. the record, saved before the file moves
    state.bin.add(item)
    try:
        saveBin(state)
    except BaseException:                    # also when the program is stopped
        state.bin.remove(item.binId)
        raise
    # 2. the file
    try:
        movePath(path, target)
    except BaseException:
        # A copy can be in the bin after an error (a folder from another drive). It may be
        # the only complete one, so then the record must stay
        if not pathExists(target):
            state.bin.remove(item.binId)
            try:
                saveBin(state)
            except OSError:
                pass                         # a record without a file: loadBin drops it
        raise
    # 3. the tree and the indexes
    node.parent.removeChild(node)
    state.onRemoved(node)
    return item


def itemsToRemoveFor(state, count):
    # The oldest items that must leave before count new ones fit, oldest first. O(k) for k items
    loadBin(state)
    if count > state.bin.limit:
        raise ValueError("the bin holds only " + str(state.bin.limit) + " items")
    result = []
    if count <= 0:
        return result
    tooMany = state.bin.size + count - state.bin.limit
    node = state.bin.order.head
    while node is not None and len(result) < tooMany:
        result.append(node.value)
        node = node.next
    return result


# ---------------- restoring ----------------
def restoreFile(state, binId):
    # Put an item back in its original place. Returns the path where it is now.
    # O(1) for the bin, O(n) to save its list and to put the item in the tree
    loadBin(state)
    item = state.bin.get(binId)
    if item is None:
        raise ValueError("this item is not in the bin any more")
    source = binPath(item.binId, item.name)
    if item.originalPath == "":
        raise ValueError("the original place of " + item.name + " is not known. The file is here: " + source)
    if not pathExists(source):
        raise FileNotFoundError(source + " does not exist")       # before we create any folder

    # 1. the file
    created = []                             # folders we had to make again, top one first
    target = ""
    try:
        makeMissingFolders(parentPath(item.originalPath), created)
        target = freePath(item.originalPath, item.isFolder)
        movePath(source, target)
    except BaseException:
        i = len(created) - 1
        while i >= 0:                        # deepest first. A folder that is not empty stays
            removeEmptyFolder(created[i])
            i -= 1
        if target != "" and pathExists(target):
            # a folder from another drive: the copy is complete, but the bin still has a
            # part of it. The record stays for that part, and the tree shows the copy
            addToTree(state, target)
        raise
    # 2. the record. The file is out of the bin, so the record goes even if saving fails:
    #    loadBin drops the saved one, because its file is gone
    state.bin.remove(binId)
    try:
        saveBin(state)
    finally:
        # 3. the tree and the indexes, also after a failed save, because the file is back
        addToTree(state, target)
    return target


def parentPath(path):
    # The folder that holds path. The parent of a drive root is the root itself
    parent = path[:path.rfind("/")]
    if parent == "" or parent.endswith(":"):
        parent = parent + "/"
    return parent


def makeMissingFolders(path, created):
    # Create path with every missing folder above it. O(depth)
    # Each new one is added to created at once, so the caller can undo it after an error
    if pathExists(path):
        return
    parent = parentPath(path)
    if parent != path:                       # a missing drive stops here, and makeFolder raises
        makeMissingFolders(parent, created)
    if makeFolder(path):
        created.append(path)


def addToTree(state, path):
    # Show a restored item in the tree. Does nothing if it is outside the scanned folder.
    # Walks down from the root. The first name that is missing in the tree is read from the
    # disk with everything inside it, so a new folder brings the restored item with it
    folder = state.explorer.root
    if folder is None:
        return
    parts = partsInside(path, folder.name)
    for i in range(len(parts)):
        child = folder.findChild(parts[i])
        isLast = i == len(parts) - 1
        if child is not None and child.isFolder and not isLast:
            folder = child
            continue
        prefix = folder.path()
        if not prefix.endswith("/"):
            prefix = prefix + "/"
        node, skipped = readNode(prefix + parts[i])
        if child is not None:
            # an old node of a file that another program removed: replace it, never have two
            folder.removeChild(child)
            state.onRemoved(child)
        folder.addChild(node)
        state.onAdded(node)                  # one call, also for everything inside node
        for problem in skipped:
            if problem not in state.explorer.skipped:
                state.explorer.skipped.append(problem)
        return


# ---------------- deleting forever ----------------
def deleteItem(item):
    # Delete the file of an item. True if it was there.
    # If another program already removed it, there is nothing left to do
    path = binPath(item.binId, item.name)
    if not pathExists(path):
        return False
    deleteForever(path)
    return True


def removeOldest(state):
    # Delete the oldest item forever and return it. Only after the user confirmed
    loadBin(state)
    item = state.bin.oldest()
    if item is None:
        raise ValueError("the bin is empty")
    deleteItem(item)                         # if this raises, the record stays
    state.bin.remove(item.binId)
    saveBin(state)
    return item


def emptyBin(state):
    # Delete everything forever. Only after the user confirmed. O(n)
    # Returns (freedBytes, problems). problems is a list of (path, reason), and those items stay
    loadBin(state)
    freedBytes = 0
    problems = []
    if state.bin.isEmpty():
        return freedBytes, problems
    for item in state.bin.order.toList():
        try:
            if deleteItem(item):
                freedBytes += item.size
        except (OSError, ValueError) as error:
            problems.append((binPath(item.binId, item.name), str(error)))
            continue
        state.bin.remove(item.binId)
    saveBin(state)                           # a crash before this: loadBin drops the records
    return freedBytes, problems


# ---------------- showing ----------------
def getBinItems(state):
    # The items in the bin, newest first
    loadBin(state)
    return state.bin.getAll()


def formatBin(state):
    # Lines of text for the window: one per item, then the total
    lines = []
    for item in getBinItems(state):
        mark = "[folder] " if item.isFolder else ""
        place = item.originalPath if item.originalPath != "" else item.name + " (original place not known)"
        lines.append(mark + place + "   " + formatSize(item.size))
    lines.append(str(state.bin.size) + " of " + str(state.bin.limit) + " items, "
                 + formatSize(state.bin.totalSize) + ". This space is freed only when the bin is emptied.")
    return lines
