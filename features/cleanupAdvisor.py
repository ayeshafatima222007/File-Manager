# Feature 8: Cleanup Advisor.
# The user says how much space is needed, and the Advisor suggests files that can go.
#
# Every file gets a score. A max-heap always has the best file on top. The greedy loop takes
# the top again and again until there is enough space. It never takes the last copy of a file,
# and never a file that another file still needs.
#
# Suggesting only reads. Only acceptSuggestions moves files, and only to the bin.

from core.hashMap import HashMap
from core.heap import Heap
from features.dependencyCheck import joinNames, makeReady, mostNames, showLinks, shownNames
from features.explorer import formatSize, isInside
from features.fileActions import deleteFile, endGroup, startGroup
from features.organizer import countText, mustStay
from features.safeDelete import isWholeNumber, itemsToRemoveFor, parentPath
from features.spaceDuplicates import findDuplicates
from services.fileSystem import currentTime, readNode

# The points. These numbers are our choice and can be adjusted
copyPoints = 50                          # for an extra copy
bytesForPoint = 10 * 1024 * 1024         # 1 point for every full 10 MB
mostSizePoints = 30
secondsForPoint = 30 * 24 * 60 * 60      # 1 point for every full month. A month is 30 days
mostAgePoints = 20


class FileScore:
    def __init__(self, score, reasons):
        self.score = score
        self.reasons = reasons           # short texts, only for what gave points


class CopyGroup:
    # Files with the same content
    def __init__(self, files):
        self.files = files
        self.left = len(files)           # how many are not suggested yet


class Suggestion:
    def __init__(self, node, group, fileScore):
        self.node = node
        self.path = node.path()          # kept, because a node in the bin has no path any more
        self.size = node.size            # the size and the date that it was judged by
        self.modified = node.modified
        self.group = group               # its CopyGroup, or None if there is no copy
        self.score = fileScore.score
        self.reasons = fileScore.reasons


class CleanupPlan:
    def __init__(self, targetSize):
        self.targetSize = targetSize     # bytes the user wants
        self.suggestions = []            # Suggestion, best first
        self.total = 0                   # bytes of all suggestions together
        self.isReached = False
        self.skipped = []                # list of (node, reason)
        self.notes = []                  # lines for the user


class CleanupResult:
    def __init__(self):
        self.moved = 0
        self.movedSize = 0               # bytes
        self.problems = []               # list of (path, reason)


# ---------------- the score ----------------
def scoreFile(state, node, isCopy, now):
    # How good it is to remove this file, with the reasons. O(1)
    score = 0
    reasons = []
    if isCopy:
        score += copyPoints
        reasons.append("extra copy")
    sizePoints = min(node.size // bytesForPoint, mostSizePoints)
    if sizePoints > 0:
        score += sizePoints
        reasons.append(formatSize(node.size))
    months = int((now - node.modified) // secondsForPoint)
    if months > 0:                       # a date in the future gives a number below 0
        score += min(months, mostAgePoints)
        reasons.append("not changed for " + str(months) + (" month" if months == 1 else " months"))
    return FileScore(score, reasons)


def goesFirst(a, b):
    # The rule for the max-heap: True if a must be suggested before b.
    # Two files never have the same path, so the answer is always the same
    if a.score != b.score:
        return a.score > b.score
    if a.size != b.size:
        return a.size > b.size
    if len(a.path) != len(b.path):
        return len(a.path) > len(b.path)     # movie_copy.mp4 before movie.mp4
    return a.path < b.path


# ---------------- the suggestions ----------------
def suggestCleanup(state, targetSize):
    # Greedy: take the best file until the target is reached. Returns a CleanupPlan and
    # changes nothing. O(n log n) for n files, plus reading files for the copies and the links
    if not isWholeNumber(targetSize) or targetSize == 0:
        raise ValueError("the target must be a whole number of bytes above 0")
    if state.explorer.root is None:
        raise ValueError("no folder is open")
    plan = CleanupPlan(targetSize)
    groups, unreadable = findDuplicates(state)
    makeReady(state)                         # the graph of the links
    addReadNotes(state, plan, unreadable)

    heap = Heap(goesFirst)
    pushFiles(state, state.explorer.root, mapOfGroups(groups), currentTime(), heap)
    suggested = HashMap()                    # id(node) -> True
    while plan.total < targetSize and not heap.isEmpty():
        if len(plan.suggestions) == state.bin.limit:
            plan.notes.append("The bin holds only " + str(state.bin.limit)
                              + " items, so the list stops here.")
            break
        best = heap.pop()
        reason = reasonToStay(state, best, suggested)
        if reason != "":
            plan.skipped.append((best.node, reason))     # it does not come back later
            continue
        plan.suggestions.append(best)
        plan.total += best.size
        suggested.put(id(best.node), True)
        if best.group is not None:
            best.group.left -= 1
    plan.isReached = plan.total >= targetSize
    return plan


def mapOfGroups(groups):
    # Hash map: id(node) -> the CopyGroup it belongs to. O(c) for c copies
    groupOf = HashMap()
    for group in groups:
        copies = CopyGroup(group.files)
        for node in group.files:
            groupOf.put(id(node), copies)
    return groupOf


def pushFiles(state, folder, groupOf, now, heap):
    # Pre-order: score every file below folder and push it. O(n log n) for n files.
    # Left out: hidden folders, hidden files, system files, empty files and score 0
    for node in folder.children:
        if node.isFolder:
            if not node.name.startswith("."):
                pushFiles(state, node, groupOf, now, heap)
        elif node.size > 0 and not mustStay(node.name):
            group = groupOf.get(id(node))
            fileScore = scoreFile(state, node, group is not None, now)
            if fileScore.score > 0:
                heap.push(Suggestion(node, group, fileScore))


def reasonToStay(state, suggestion, suggested):
    # Why this file cannot be suggested, or an empty text. O(k log k) for k users
    if suggestion.group is not None and suggestion.group.left == 1:
        return "one copy must stay"
    users = usersWithout(showLinks(state, suggestion.node).usedBy, suggested)
    if len(users) > 0:
        return needText(state, suggestion.node, users)
    return ""


def usersWithout(users, gone):
    # The users that are not in the hash map gone. O(k)
    result = []
    for user in users:
        if not gone.contains(id(user)):
            result.append(user)
    return result


def needText(state, node, users):
    # "index.html needs it", or "a.md, b.md, c.md and 2 more need it"
    text = joinNames(shownNames(state, [node] + users), users[:mostNames])
    if len(users) > mostNames:
        text += " and " + str(len(users) - mostNames) + " more"
    return text + (" needs it" if len(users) == 1 else " need it")


def addReadNotes(state, plan, unreadable):
    # Say it honestly if we do not know everything
    paths = HashMap()                        # a file can be in both lists, but counts once
    for path in unreadable:
        paths.put(path, True)
    for path, reason in state.links.problems:
        paths.put(path, True)
    if paths.size > 0:
        plan.notes.append(countText(paths.size) + " could not be read, so copies or links may be missing.")
    count = len(state.explorer.skipped)
    if count > 0:
        plan.notes.append("The scan left out " + str(count) + (" item" if count == 1 else " items")
                          + ", so copies or links may be missing.")


# ---------------- showing ----------------
def showReasons(plan):
    # Lines of text for the review screen. O(s) for s suggested and skipped files
    lines = []
    for suggestion in plan.suggestions:
        lines.append(suggestion.node.name + "   " + formatSize(suggestion.size)
                     + "   score " + str(suggestion.score))
        lines.append("    " + ", ".join(suggestion.reasons))
        lines.append("    in " + parentPath(suggestion.path))
    if len(plan.suggestions) == 0:
        lines.append("Nothing to suggest.")
    lines.append("Found " + formatSize(plan.total) + " in " + countText(len(plan.suggestions))
                 + ". You asked for " + formatSize(plan.targetSize) + ".")
    if not plan.isReached:
        lines.append("The target was not reached.")
    lines.append("The files go to the bin. The space is free only after the bin is emptied.")
    if len(plan.skipped) > 0:
        lines.append("Skipped   " + countText(len(plan.skipped)))
        for node, reason in plan.skipped:
            lines.append("    " + node.name + "   " + reason)
    for note in plan.notes:
        lines.append(note)
    return lines


# ---------------- doing it ----------------
def acceptSuggestions(state, plan, chosen):
    # Move the chosen suggestions to the bin, as one undo group. Returns a CleanupResult.
    # O(s) moves for s chosen files, and each one saves the bin and the history
    chosenNodes = checkChosen(state, plan, chosen)
    checkBin(state, len(chosen))
    usersOf = checkUsers(state, chosen, chosenNodes)
    result = CleanupResult()
    startGroup(state, "Clean up " + countText(len(chosen)))
    try:
        moveChosen(state, plan, chosenNodes, usersOf, result)
    finally:
        endGroup(state)
    return result


def checkChosen(state, plan, chosen):
    # Returns a hash map with id(node) of every chosen file. O(s * depth)
    if len(chosen) == 0:
        raise ValueError("no file is chosen")
    inPlan = HashMap()                       # id(suggestion) -> suggestion
    for suggestion in plan.suggestions:
        inPlan.put(id(suggestion), suggestion)
        if not isInside(suggestion.node, state.explorer.root):
            raise ValueError(suggestion.path + " is not in the open folder any more. "
                             "Scan again and ask for new suggestions")
    chosenNodes = HashMap()
    for suggestion in chosen:
        if not inPlan.contains(id(suggestion)):
            raise ValueError("a chosen file is not in the list of suggestions")
        if chosenNodes.contains(id(suggestion.node)):
            raise ValueError(suggestion.node.name + " is chosen twice")
        chosenNodes.put(id(suggestion.node), True)
    return chosenNodes


def checkBin(state, count):
    # The user decides what leaves the bin, so here we only say how many. O(count)
    tooMany = len(itemsToRemoveFor(state, count))
    if tooMany > 0:
        raise ValueError("the bin has not enough free places. " + str(tooMany)
                         + (" item" if tooMany == 1 else " items") + " must leave it first")


def checkUsers(state, chosen, chosenNodes):
    # Returns a hash map: id(node) -> the files that use it. Asked for all files before the
    # first one moves, because every delete makes the graph out of date
    usersOf = HashMap()
    for suggestion in chosen:
        node = suggestion.node
        users = showLinks(state, node).usedBy
        staying = usersWithout(users, chosenNodes)
        if len(staying) > 0:
            raise ValueError(node.name + " cannot go to the bin: " + needText(state, node, staying)
                             + ", but would stay")
        usersOf.put(id(node), users)
    return usersOf


def moveChosen(state, plan, chosenNodes, usersOf, result):
    # In the order of the plan, so a file that uses another one leaves first.
    # A file that cannot be moved is reported, and the others go on
    moved = HashMap()                        # id(node) -> True
    for suggestion in plan.suggestions:
        node = suggestion.node
        if not chosenNodes.contains(id(node)):
            continue
        path = node.path()
        reason = reasonNotToMove(state, suggestion, usersWithout(usersOf.get(id(node)), moved))
        if reason == "":
            try:
                deleteFile(state, node)
            except (OSError, ValueError) as error:
                reason = str(error)
        if reason != "":
            result.problems.append((path, reason))
            continue
        moved.put(id(node), True)
        result.moved += 1
        result.movedSize += suggestion.size


def reasonNotToMove(state, suggestion, usersLeft):
    # The last check, just before the file moves. An empty text if it can go
    node = suggestion.node
    reason = changeOnDisk(node.path(), suggestion.size, suggestion.modified)
    if reason != "":
        return reason
    if suggestion.group is not None and not hasOtherCopy(state, suggestion):
        return "no other copy of it is left unchanged"
    if len(usersLeft) > 0:
        return needText(state, node, usersLeft) + " and did not go to the bin"
    return ""


def changeOnDisk(path, size, modified):
    # What is different on the disk now, or an empty text
    try:
        now, skipped = readNode(path)
    except FileNotFoundError:
        return "it is not there any more"
    except OSError as error:
        return str(error)
    if now.isFolder or now.size != size or now.modified != modified:
        return "it was changed after the scan"
    return ""


def hasOtherCopy(state, suggestion):
    # True if another file of the group is still in its place, unchanged. O(c) for c copies
    for other in suggestion.group.files:
        # a file that went to the bin is not in the tree any more
        if other is not suggestion.node and isInside(other, state.explorer.root):
            if changeOnDisk(other.path(), other.size, other.modified) == "":
                return True
    return False
