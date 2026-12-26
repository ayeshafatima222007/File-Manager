# Feature 5: moving, renaming, new folders, delete, and Undo for all of them.
#
# The history is a stack of groups. One group is one press of Undo, and the newest is on
# top, because the last thing done must be undone first.
#
# The safety rule: an action is saved in the history before the work on the disk starts.
# After a crash there can be an action that never happened, and undo sees that and skips it.
# The other way round, a file could be moved and nobody would know where it came from.
#
# The history keeps full paths, not tree nodes: a node is gone after a restart or a scan.

from core.hashMap import HashMap
from core.stack import Stack
from core.tree import TreeNode
from algorithms.fileNames import nameProblem
from algorithms.treeTraversal import findByPath
from features.explorer import isInside
from features.safeDelete import (addToTree, isWholeNumber, loadBin, makeMissingFolders, moveToBin,
                                 parentPath, restoreFile, saveBin)
from services import fileSystem
from services.fileSystem import (CopyStayedError, binPath, cleanPath, currentTime, freePath, isCaseChange,
                                 isRealFolder, makeFolder, movePath, partsInside, pathExists,
                                 removeEmptyFolder)
from services.storage import loadData, saveData

historyFile = "history.json"


# ---------------- the structures ----------------
class Action:
    def __init__(self, kind, oldPath, newPath, binId=0):
        self.kind = kind             # "move", "rename", "delete" or "createFolder"
        self.oldPath = oldPath       # full path before. Empty for a new folder
        self.newPath = newPath       # full path after. Empty for a delete
        self.binId = binId           # only for a delete, otherwise 0


class ActionGroup:
    def __init__(self, label, time, actions):
        self.label = label           # what the user sees
        self.time = time             # when it was started, as a number
        self.actions = actions       # oldest first


class History:
    def __init__(self, limit):
        if limit < 1:
            raise ValueError("limit must be at least 1")
        self.limit = limit
        self.groups = Stack()        # newest on top
        self.openGroup = None        # the group between startGroup and endGroup
        self.loaded = False          # True after loadHistory read the saved history

    def forgetOldest(self):
        # Keep only the newest groups, up to the limit. O(1) if nothing has to go, else O(n)
        if self.groups.size <= self.limit:
            return
        groups = self.groups.itemsTopFirst()
        self.groups.clear()
        i = self.limit - 1
        while i >= 0:                # oldest first, so the newest ends up on top again
            self.groups.push(groups[i])
            i -= 1


class UndoResult:
    def __init__(self, label):
        self.label = label
        self.undone = 0              # how many actions were really taken back
        self.problems = []           # list of (path, reason)


# ---------------- paths as text ----------------
def joinPath(folder, name):
    if folder.endswith("/"):         # a drive root is "C:/" already
        return folder + name
    return folder + "/" + name


def lastName(path):
    return path[path.rfind("/") + 1:]


def isSameOrInside(path, folder):
    return path == folder or fileSystem.isInside(path, folder)


def replaceStart(path, was, now):
    # path after the file or folder called was got the name now
    if path == "" or not isSameOrInside(path, was):
        return path
    return now + path[len(was):]


# ---------------- saving ----------------
def saveHistory(state):
    # Write the groups, oldest first, and never more than the limit. O(n) for n actions
    groups = state.history.groups.itemsTopFirst()
    records = []
    i = min(len(groups), state.history.limit) - 1
    while i >= 0:
        actions = []
        for action in groups[i].actions:
            record = HashMap()
            record.put("kind", action.kind)
            record.put("oldPath", action.oldPath)
            record.put("newPath", action.newPath)
            record.put("binId", action.binId)
            actions.append(record)
        record = HashMap()
        record.put("label", groups[i].label)
        record.put("time", groups[i].time)
        record.put("actions", actions)
        records.append(record)
        i -= 1
    data = HashMap()
    data.put("groups", records)
    saveData(historyFile, data)


# ---------------- loading ----------------
def loadHistory(state):
    # Read the saved history, once. Returns messages for the user. The window should call it
    # at the start and show them. Every public function calls it too, so an empty history is
    # never saved over the real one. O(n) for n actions
    history = state.history
    if history.loaded:
        return []
    messages = []
    data, problem = loadData(historyFile)    # can raise. The history is still untouched
    if problem != "":
        messages.append(problem)
    records = []
    if data is not None:
        if isinstance(data, HashMap) and isinstance(data.get("groups"), list):
            records = data.get("groups")
        else:
            messages.append("The saved history has a wrong form and could not be used.")
    for record in records:
        group = groupFromRecord(record)
        if group is None:
            messages.append("A damaged entry in the history was skipped. It cannot be undone.")
        else:
            history.groups.push(group)
    history.forgetOldest()
    history.loaded = True
    if len(messages) > 0:
        try:
            saveHistory(state)
        except OSError as error:
            # not dangerous: the next start skips the same entries again
            messages.append("The repaired history could not be saved: " + str(error))
    return messages


def groupFromRecord(record):
    # The ActionGroup of a saved record, or None if anything in it is missing or wrong
    if not isinstance(record, HashMap):
        return None
    label = record.get("label")
    time = record.get("time")
    records = record.get("actions")
    if not isinstance(label, str) or isinstance(time, bool) or not isinstance(time, (int, float)):
        return None
    if not isinstance(records, list) or len(records) == 0:
        return None
    actions = []
    for item in records:
        if not isinstance(item, HashMap):
            return None
        action = Action(item.get("kind"), item.get("oldPath"), item.get("newPath"), item.get("binId"))
        if not isGoodAction(action):
            return None              # half a group would leave the files half undone
        actions.append(action)
    return ActionGroup(label, time, actions)


def isGoodAction(action):
    # True if every field has the right form for its kind
    if not isWholeNumber(action.binId):
        return False
    if action.kind == "move" or action.kind == "rename":
        return isFullPath(action.oldPath) and isFullPath(action.newPath) and action.binId == 0
    if action.kind == "delete":
        return isFullPath(action.oldPath) and action.newPath == "" and action.binId > 0
    if action.kind == "createFolder":
        return action.oldPath == "" and isFullPath(action.newPath) and action.binId == 0
    return False


def isFullPath(path):
    return isinstance(path, str) and path != "" and "\0" not in path and cleanPath(path) == path


# ---------------- recording ----------------
def recordAction(state, action):
    # Put an action in the open group, or in a new group of its own, and save. O(n) to save
    loadHistory(state)
    if not isGoodAction(action):
        raise ValueError("this action is not complete, so it could not be undone")
    putAction(state, action)
    state.history.forgetOldest()


def putAction(state, action):
    # recordAction without forgetting the oldest group: if the work fails, that one must
    # still be there. The code that did the work calls forgetOldest afterwards
    history = state.history
    group = history.openGroup
    if group is None:
        group = ActionGroup(describeAction(action), currentTime(), [])
    group.actions.append(action)
    if len(group.actions) == 1:
        history.groups.push(group)           # so an empty group never becomes an entry
    try:
        saveHistory(state)
    except BaseException:                    # also when the program is stopped
        dropLastAction(history)
        raise


def dropLastAction(history):
    group = history.groups.peek()
    group.actions.pop()
    if len(group.actions) == 0:
        history.groups.pop()


def takeBack(state):
    # The work failed and nothing changed, so the newest action leaves the history again
    dropLastAction(state.history)
    try:
        saveHistory(state)
    except OSError:
        pass                                 # an action that never happened: undo skips it


def startGroup(state, label):
    # Everything until endGroup becomes one entry, so one Undo takes it all back
    loadHistory(state)
    if state.history.openGroup is not None:
        raise ValueError("another group of actions is still open")
    state.history.openGroup = ActionGroup(label, currentTime(), [])


def endGroup(state):
    loadHistory(state)
    if state.history.openGroup is None:
        raise ValueError("no group of actions is open")
    state.history.openGroup = None           # its actions are saved already


# ---------------- checks ----------------
def checkNode(state, node):
    root = state.explorer.root
    if not isInside(node, root):
        raise ValueError("this item is not in the folder that is open now")
    if node is root:
        raise ValueError("the scanned folder itself cannot be changed")


def checkFolder(state, folder):
    if not isInside(folder, state.explorer.root):
        raise ValueError("the target is not in the folder that is open now")
    if not folder.isFolder:
        raise ValueError(folder.name + " is not a folder")


def checkName(name):
    problem = nameProblem(name)
    if problem != "":
        raise ValueError(problem)


def checkNotOurs(path):
    # Moving a folder that holds appData would take the bin and the history away from the app
    if len(partsInside(fileSystem.appDataFolder, path)) > 0:
        raise ValueError(lastName(path) + " holds the data of this app, so it cannot be moved")


# ---------------- the actions ----------------
def renameFile(state, node, newName):
    # Give a file or a folder a new name. O(1) on the disk, O(n) to save and update the sizes
    loadHistory(state)
    checkName(newName)
    checkNode(state, node)
    if newName == node.name:
        raise ValueError("this is already the name")
    oldPath = node.path()
    checkNotOurs(oldPath)
    newPath = joinPath(node.parent.path(), newName)
    # on Windows a.txt and A.txt are one name, so a file can be in its own way
    if pathExists(newPath) and not isCaseChange(oldPath, newPath):
        raise ValueError(newName + " already exists in this folder")
    doMove(state, Action("rename", oldPath, newPath), node, node.parent)


def moveFile(state, node, folder, keepBoth=False, newName=None):
    # Move a file or a folder into another folder of the tree. If the name is taken there,
    # keepBoth gives it a free one. With newName it gets exactly this name in the new folder.
    # Same speed as renameFile. Another drive: O(bytes)
    loadHistory(state)
    if newName is not None:
        if keepBoth:
            raise ValueError("keepBoth and newName cannot be used together")
        checkName(newName)
    checkNode(state, node)
    checkFolder(state, folder)
    if folder is node.parent:
        raise ValueError(node.name + " is already in this folder")
    if isInside(folder, node):
        raise ValueError("a folder cannot be moved into itself")
    oldPath = node.path()
    checkNotOurs(oldPath)
    name = node.name if newName is None else newName
    newPath = joinPath(folder.path(), name)
    if pathExists(newPath):
        if not keepBoth:
            raise ValueError(name + " already exists in " + folder.path())
        newPath = freePath(newPath, node.isFolder)
    doMove(state, Action("move", oldPath, newPath), node, folder)


def doMove(state, action, node, folder):
    # 1. the history
    putAction(state, action)
    # 2. the disk
    try:
        movePath(action.oldPath, action.newPath)
    except CopyStayedError:
        # the new place has the only complete copy, so the action stays in the history
        state.history.forgetOldest()
        showAgain(state, action.newPath)
        showAgain(state, action.oldPath)
        raise
    except Exception:
        takeBack(state)
        raise
    # 3. the tree and the indexes
    state.history.forgetOldest()
    placeNode(state, node, folder, lastName(action.newPath))


def createFolder(state, folder, name):
    # Make a new folder inside folder. Returns its node
    loadHistory(state)
    checkName(name)
    checkFolder(state, folder)
    path = joinPath(folder.path(), name)
    if pathExists(path):
        raise ValueError(name + " already exists in this folder")
    putAction(state, Action("createFolder", "", path))
    try:
        if not makeFolder(path):             # another program was faster, so it is not ours
            raise ValueError(name + " already exists in this folder")
    except Exception:
        takeBack(state)
        raise
    state.history.forgetOldest()
    node = TreeNode(name, isFolder=True, modified=currentTime())
    removeOldNode(state, folder, name)
    folder.addChild(node)
    state.onAdded(node)
    return node


def removeNewFolder(state, node):
    # Take back the createFolder that was just done, because nothing could be put in the folder.
    # True if it is gone from the disk, the tree and the history. False if it had to stay
    loadHistory(state)
    if state.history.groups.isEmpty():
        return False
    actions = state.history.groups.peek().actions
    action = actions[len(actions) - 1]
    path = node.path()
    if action.kind != "createFolder" or action.newPath != path:
        return False                         # something was done after it
    try:
        if pathExists(path) and not removeEmptyFolder(path):
            return False                     # another program put something in it
    except OSError:
        return False
    node.parent.removeChild(node)
    state.onRemoved(node)
    takeBack(state)
    return True


def deleteFile(state, node):
    # Move a file or a folder to the bin, so that Undo can bring it back. Returns its BinItem.
    # The window and the other features must use this one, not moveToBin
    loadHistory(state)
    loadBin(state)                           # nextId is right only after loading
    checkNode(state, node)
    binId = state.bin.nextId
    putAction(state, Action("delete", node.path(), "", binId))
    try:
        item = moveToBin(state, node)
    except Exception:
        # A folder from another drive can be in the bin after an error. Then the action stays
        if not state.bin.contains(binId):
            takeBack(state)
        raise
    state.history.forgetOldest()
    return item


# ---------------- the tree ----------------
def placeNode(state, node, folder, name):
    # Show a move or a rename that is done on the disk. The same node is kept, so its entry
    # in the recent files stays
    oldParent = node.parent
    oldName = node.name
    if oldParent is not folder:
        oldParent.removeChild(node)
    if folder.findChild(name) is not node:
        removeOldNode(state, folder, name)
    node.name = name
    if oldParent is not folder:
        folder.addChild(node)
        state.onMoved(node, oldParent)
    if name != oldName:
        state.onRenamed(node, oldName)


def removeOldNode(state, folder, name):
    # The name was free on the disk. A node that still has it belongs to a file that another
    # program removed, and there must never be two nodes with one name
    child = folder.findChild(name)
    if child is not None:
        folder.removeChild(child)
        state.onRemoved(child)


def showAgain(state, path):
    # Read path from the disk again, after an error that left a part of it there
    try:
        if pathExists(path):
            addToTree(state, path)
    except OSError:
        pass                                 # the first error is the one the user must see


def nodeAt(state, path):
    # The node at this path, or None if it is not in the tree. O(depth * k)
    root = state.explorer.root
    if root is None:
        return None
    node = findByPath(root, path)
    if node is not None:
        return node
    # the same place can be spelled in another way: capital letters, or a link to the folder
    parts = partsInside(path, root.name)
    if len(parts) == 0:
        return None
    node = root
    for part in parts:
        node = node.findChild(part)
        if node is None:
            return None
    return node


def showMovedBack(state, node, source, target):
    # Update the tree after undo moved source to target. node is what the tree had at source,
    # or None if source is not in the folder that is open now
    root = state.explorer.root
    if root is None:
        return
    if isSameOrInside(root.name, source):
        root.name = replaceStart(root.name, source, target)      # the open folder itself moved
        return
    parent = None
    if node is not None:
        folderPath = parentPath(target)
        parent = nodeAt(state, folderPath)
        if parent is None:
            addToTree(state, folderPath)     # a folder we made again
            parent = nodeAt(state, folderPath)
    if parent is not None:
        placeNode(state, node, parent, lastName(target))
        return
    if node is not None:                     # it left the folder that is open
        node.parent.removeChild(node)
        state.onRemoved(node)
    addToTree(state, target)


# ---------------- undo ----------------
def undo(state):
    # Take back the newest group, its last action first. Returns an UndoResult.
    # An action that is done, or can never be done, leaves the group. An action that failed
    # on the disk stays, so the user can press Undo again.
    # O(a * n) for a actions in the group, because the history is saved after each one
    loadHistory(state)
    history = state.history
    if history.openGroup is not None:
        raise ValueError("a group of actions is still open")
    if history.groups.isEmpty():
        raise ValueError("there is nothing to undo")
    group = history.groups.peek()
    result = UndoResult(group.label)
    waiting = []                             # actions that stay
    saveProblem = ""
    i = len(group.actions) - 1
    while i >= 0:
        action = group.actions[i]
        path = action.newPath if action.newPath != "" else action.oldPath
        reason = waitsFor(action, waiting)
        if reason == "":
            try:
                if undoAction(state, action, olderActions(history, i), result):
                    result.undone += 1
            except OSError as error:
                reason = str(error)
            except ValueError as error:      # trying again would not help
                result.problems.append((path, str(error)))
        if reason != "":
            waiting.append(action)
            result.problems.append((path, reason))
        else:
            group.actions.pop(i)
            if len(group.actions) == 0:
                history.groups.pop()
            try:
                saveHistory(state)
                saveProblem = ""
            except OSError as error:
                saveProblem = str(error)     # not dangerous: undo skips what is done already
        i -= 1
    if saveProblem != "":
        result.problems.append((historyFile, "the history could not be saved: " + saveProblem))
    return result


def waitsFor(action, waiting):
    # An older action on the same file must wait for the newer one, or the order is broken.
    # Returns the reason, or "" if it can go on
    for other in waiting:
        for a in [action.oldPath, action.newPath]:
            for b in [other.oldPath, other.newPath]:
                if a != "" and b != "" and (isSameOrInside(a, b) or isSameOrInside(b, a)):
                    return "it must wait until this is undone: " + describeAction(other)
    return ""


def olderActions(history, index):
    # Every action before this one of the newest group, newest first. O(n)
    result = []
    first = True
    for group in history.groups.itemsTopFirst():
        i = index - 1 if first else len(group.actions) - 1
        first = False
        while i >= 0:
            result.append(group.actions[i])
            i -= 1
    return result


def undoAction(state, action, older, result):
    # True if it was taken back, False if there was nothing to take back.
    # OSError means: nothing changed, and it can be tried again
    if action.kind == "delete":
        return undoDelete(state, action, older, result)
    if action.kind == "createFolder":
        return undoCreateFolder(state, action, result)
    return undoMove(state, action, older, result)


def undoMove(state, action, older, result):
    source = action.newPath
    if not pathExists(source):
        if not pathExists(action.oldPath):
            result.problems.append((source, "it is not there any more, and not in its old place"))
        return False                         # it never moved, or it is back already
    target = action.oldPath
    if pathExists(target) and isCaseChange(source, target):
        # both names are the same file, so look how it is spelled on the disk
        parts = partsInside(source, parentPath(source))
        if parts[len(parts) - 1] != lastName(source):
            return False
    else:
        target = freePath(target, isRealFolder(source))
    node = nodeAt(state, source)
    created = []                             # folders we had to make again, top one first
    changes = []
    try:
        makeMissingFolders(parentPath(target), created)
        changes = renameInPast(state, older, action.oldPath, target)
        movePath(source, target)
    except CopyStayedError as error:
        # the complete copy is back, and only a part of the other one is left
        showAgain(state, target)
        showAgain(state, source)
        result.problems.append((source, str(error)))
        return True
    except (OSError, ValueError):
        putPathsBack(state, changes)
        i = len(created) - 1
        while i >= 0:                        # deepest first
            removeEmptyFolder(created[i])
            i -= 1
        raise
    try:
        showMovedBack(state, node, source, target)
    except OSError as error:
        result.problems.append((target, "it is back, but the folder must be scanned again: " + str(error)))
    reportNewName(action, target, result)
    return True


def undoDelete(state, action, older, result):
    loadBin(state)
    item = itemOf(state, action)
    if item is None or not pathExists(binPath(item.binId, item.name)):
        if pathExists(action.oldPath):
            reason = "it is not in the bin any more. It was already restored, or deleted forever"
        else:
            reason = "it is not in the bin any more. It was deleted forever, or restored and moved"
        result.problems.append((action.oldPath, reason))
        return False
    if item.originalPath == "":
        item.originalPath = action.oldPath   # the bin list was damaged, but we still know it
    target = freePath(action.oldPath, item.isFolder)         # the name restoreFile will choose
    changes = renameInPast(state, older, action.oldPath, target)
    try:
        restoreFile(state, item.binId)
    except CopyStayedError as error:
        result.problems.append((action.oldPath, str(error)))
        return True
    except (OSError, ValueError):
        if state.bin.contains(item.binId):
            putPathsBack(state, changes)
            raise
        # the file is back and only bin.json was not saved. loadBin repairs that
    reportNewName(action, target, result)
    return True


def undoCreateFolder(state, action, result):
    path = action.newPath
    if not pathExists(path):
        return False
    node = nodeAt(state, path)
    if node is not None and node is state.explorer.root:
        raise OSError("this folder is open now. Open another one and try again")
    if not removeEmptyFolder(path):
        result.problems.append((path, "it is not an empty folder, so it was left"))
        return False
    if node is not None:
        node.parent.removeChild(node)
        state.onRemoved(node)
    return True


def itemOf(state, action):
    # The bin item of a delete, or None. The ID alone is not enough: after a damaged bin list
    # an ID can be used again for another file
    item = state.bin.get(action.binId)
    if item is None or item.name != lastName(action.oldPath):
        return None
    if item.originalPath != "" and item.originalPath != action.oldPath:
        return None
    return item


def reportNewName(action, target, result):
    if target != action.oldPath:
        result.problems.append((action.oldPath, "this name is taken now, so it came back as " + target))


# ---------------- a file that comes back under another name ----------------
def renameInPast(state, older, was, now):
    # Something will come back as now, but the older actions call it was. Correct them, or a
    # later undo would move the other file that has the name was. Done and saved BEFORE the
    # file moves, so a crash cannot leave the wrong name in the history.
    # Goes back in time, newest first. When a folder around it was moved, its own path was
    # different before that, so was and now change too. It stops at the action that gave the
    # file this name: before that, the name belonged to another file.
    # Returns the old values for putPathsBack. O(n) for n actions
    changes = []
    if was == now:
        return changes
    try:
        for action in older:
            oldPath = action.oldPath
            newPath = action.newPath
            item = None
            finished = newPath == was or newPath == now or oldPath == was
            changedOld = oldPath
            if not finished and newPath != "" and oldPath != "" and isSameOrInside(was, newPath):
                was = oldPath + was[len(newPath):]           # it moved along inside this folder
                now = oldPath + now[len(newPath):]
                continue
            changedNew = replaceStart(newPath, was, now)
            if not finished:
                changedOld = replaceStart(oldPath, was, now)
            if changedOld != oldPath or changedNew != newPath:
                if action.kind == "delete":
                    loadBin(state)
                    item = itemOf(state, action)             # it must come back to the new place too
                originalPath = "" if item is None else item.originalPath
                changes.append((action, oldPath, newPath, item, originalPath))
                action.oldPath = changedOld
                action.newPath = changedNew
                if item is not None and originalPath != "":
                    item.originalPath = changedOld
            if finished:
                break
        savePaths(state, changes)
    except OSError:
        putPathsBack(state, changes)
        raise
    return changes


def putPathsBack(state, changes):
    # The file did not come back after all, so the older actions were right
    for action, oldPath, newPath, item, originalPath in changes:
        action.oldPath = oldPath
        action.newPath = newPath
        if item is not None:
            item.originalPath = originalPath
    try:
        savePaths(state, changes)
    except OSError:
        pass                                 # the next save writes them


def savePaths(state, changes):
    if len(changes) == 0:
        return
    for action, oldPath, newPath, item, originalPath in changes:
        if item is not None:
            saveBin(state)
            break
    saveHistory(state)


# ---------------- showing ----------------
def canUndo(state):
    # For the Undo button
    loadHistory(state)
    return state.history.openGroup is None and not state.history.groups.isEmpty()


def viewHistory(state):
    # The groups, newest first. O(n)
    loadHistory(state)
    return state.history.groups.itemsTopFirst()


def describeAction(action):
    if action.kind == "delete":
        return "Delete " + lastName(action.oldPath)
    if action.kind == "createFolder":
        return "New folder " + lastName(action.newPath)
    if action.kind == "rename":
        return "Rename " + lastName(action.oldPath) + " to " + lastName(action.newPath)
    return "Move " + lastName(action.oldPath) + " to " + parentPath(action.newPath)


def formatHistory(state):
    # Lines of text for the window: one per group, newest first
    lines = []
    for group in viewHistory(state):
        count = len(group.actions)
        lines.append(group.label + "   " + str(count) + (" action" if count == 1 else " actions"))
    if len(lines) == 0:
        lines.append("Nothing to undo.")
    return lines
