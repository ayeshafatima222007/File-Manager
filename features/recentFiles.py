# Feature 4: Recent files.
# A small side panel for returning quickly to files opened in the app.
# It is an LRU cache: the newest file is first, and when the panel is full the oldest
# entry drops off. Only the entry disappears. The file itself is never touched.
#
# Entries are keyed by id(node), a number that stays the same when the file is renamed
# or moved, so the panel keeps its entry and shows the new name.


def openFile(state, node, opener=None):
    # Open a file and put it at the front of the panel.
    # opener is a function that really opens the path (the window passes one in).
    # Returns False for folders, because the panel is for files.
    if node.isFolder:
        return False
    if opener is not None:
        opener(node.path())          # if opening fails, the file is not added
    state.recent.access(id(node), node)
    return True


def getRecentFiles(state):
    # The files in the panel, newest first
    return state.recent.getAll()


def evictLeastRecent(state):
    # Drop the oldest entry. Returns its node, or None if the panel is empty
    if state.recent.isEmpty():
        return None
    oldest = state.recent.getAll()
    last = oldest[len(oldest) - 1]
    state.recent.evictLeastRecent()
    return last


def removeFromRecent(state, node):
    # Take one file out of the panel. Returns True if it was there
    return state.recent.remove(id(node))
