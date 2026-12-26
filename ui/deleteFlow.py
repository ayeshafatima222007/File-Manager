# Deleting from the window: check the links, ask, make room in the bin, delete.
# Both pages use it. Each slow step is a job, and the next step starts when the job is done.
# The functions that run in a job (check, removeItems, deleteFile) never touch a widget.

from features.dependencyCheck import findAffectedFiles, formatWarning
from features.explorer import formatSize
from features.fileActions import checkNode, deleteFile
from features.safeDelete import itemsToRemoveFor, parentPath, removeOldest


def startDelete(window, node):
    # What the button "Move to bin" does
    if node is None:
        window.showError("Select a file or folder first.")
        return
    state = window.state

    def check():
        checkNode(state, node)                       # refuses the scanned folder before we ask
        isNeeded = len(findAffectedFiles(state, node)) > 0
        return isNeeded, formatWarning(state, node)

    def checked(result):
        isNeeded, lines = result
        if askToDelete(window, node, isNeeded, lines):
            makeRoom(window, 1, lambda: deleteNow(window, node))

    window.runInBackground("Checking which files need " + node.name + " ...", check, checked)


def askToDelete(window, node, isNeeded, lines):
    # isNeeded is False if the only line says that some files could not be read
    message = "It goes to the bin, and Undo brings it back. The space is free only after the bin is emptied."
    if node.isFolder:
        message = "The folder goes to the bin with everything in it, and Undo brings it back. " \
                  "The space is free only after the bin is emptied."
    warnings = list(lines)
    if isNeeded and node.isFolder:
        warnings.insert(0, "Other files need something in this folder and may stop working:")
    elif isNeeded:
        warnings.insert(0, "Other files need this one and may stop working:")
    yesText = "Move to bin" if len(warnings) == 0 else "Move to bin anyway"
    items = [(node.name, node.parent.path(), formatSize(node.size))]
    return window.askUser("Delete " + node.name, message, items, warnings, yesText)


def deleteNow(window, node):
    # Only after the user said yes
    def deleted(item):
        window.refresh()
        window.statusBar().showMessage(item.name + " is in the bin. Undo brings it back.", 5000)

    window.runInBackground("Moving " + node.name + " to the bin ...",
                           lambda: deleteFile(window.state, node), deleted)


def makeRoom(window, count, whenReady):
    # Call whenReady() when count new items fit in the bin. If it is full, the oldest items
    # must be deleted forever, so the user is asked first. After no, whenReady is not called
    state = window.state
    oldest = itemsToRemoveFor(state, count)
    if len(oldest) == 0:
        whenReady()
        return
    items = []
    for item in oldest:
        place = "place not known" if item.originalPath == "" else parentPath(item.originalPath)
        items.append((item.name, place, formatSize(item.size)))
    howMany = "1 item" if len(oldest) == 1 else str(len(oldest)) + " items"
    message = "The bin is full. To make room, the oldest items in it are deleted forever. " \
              "Undo cannot bring them back."
    if not window.askUser("Delete " + howMany + " forever", message, items, [], "Delete forever"):
        window.statusBar().showMessage("Nothing was deleted.", 5000)
        return

    def removeItems():
        for item in oldest:                          # the same number that the user saw
            removeOldest(state)

    def removed(result):
        window.refresh()
        whenReady()

    window.runInBackground("Deleting forever ...", removeItems, removed)
