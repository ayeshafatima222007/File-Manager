# Rename, move and new folder from the window: ask for the name or the folder, check the
# links, ask again if other files need the item, then do it. Each slow step is a job.
# The functions that run in a job never touch a widget.

from features.explorer import formatSize
from features.fileActions import checkNode, createFolder, moveFile, renameFile
from ui.deleteFlow import checkLinks, warningLines


def startRename(window, node):
    # What the button "Rename" does
    if node is None:
        window.showError("Select a file or folder first.")
        return
    checkNode(window.state, node)                    # the scanned folder itself cannot be changed
    newName = window.askName("Rename " + node.name, node.name, node.isFolder, "Rename")
    if newName is None:
        return
    askIfNeeded(window, node, "Rename", lambda: renameNow(window, node, newName))


def startMove(window, node):
    # What the button "Move" does
    if node is None:
        window.showError("Select a file or folder first.")
        return
    checkNode(window.state, node)
    folder = window.askFolder("Move " + node.name, node)
    if folder is None:
        return
    askIfNeeded(window, node, "Move", lambda: moveNow(window, node, folder))


def startNewFolder(window, folder):
    # What the button "New folder" does. folder is the one that is open now
    if folder is None:
        window.showError("Choose a folder first.")
        return
    name = window.askName("New folder in " + folder.name, "", True, "Create")
    if name is None:
        return

    def created(node):
        window.refresh()
        window.statusBar().showMessage("New folder: " + node.path(), 5000)

    window.runInBackground("Making the folder " + name + " ...",
                           lambda: createFolder(window.state, folder, name), created)


def askIfNeeded(window, node, verb, whenReady):
    # Call whenReady() at once if no other file needs node, or else only after a yes
    def checked(isNeeded, lines):
        if isNeeded:
            message = "Their links still show the old place and are not corrected. Undo takes this back."
            items = [(node.name, node.parent.path(), formatSize(node.size))]
            warnings = warningLines(node, isNeeded, lines)
            if not window.askUser(verb + " " + node.name, message, items, warnings, verb + " anyway"):
                return
        whenReady()

    checkLinks(window, node, checked)


def renameNow(window, node, newName):
    oldName = node.name

    def renamed(result):
        window.refresh()
        window.statusBar().showMessage(oldName + " is now " + node.name + ". Undo takes it back.", 5000)

    window.runInBackground("Renaming " + oldName + " ...",
                           lambda: renameFile(window.state, node, newName), renamed)


def moveNow(window, node, folder):
    # keepBoth: a name that is taken gives a free one, so nothing is ever overwritten
    def moved(result):
        window.refresh()
        window.statusBar().showMessage("Moved to " + node.path(), 10000)

    window.runInBackground("Moving " + node.name + " ...",
                           lambda: moveFile(window.state, node, folder, keepBoth=True), moved)
