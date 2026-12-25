import os
import pytest

from algorithms.treeTraversal import findByPath
from features.recentFiles import openFile, getRecentFiles, evictLeastRecent, removeFromRecent
from features.search import searchByPrefix
from services.appState import AppState


def makeFile(folder, name, size=1):
    with open(os.path.join(str(folder), name), "wb") as f:
        f.write(b"x" * size)


@pytest.fixture
def state(tmp_path):
    for name in ["a.txt", "b.txt", "c.txt", "d.txt"]:
        makeFile(tmp_path, name, 5)
    sub = tmp_path / "sub"
    sub.mkdir()
    makeFile(sub, "a.txt", 7)                         # same name as the one in the root
    makeFile(sub, "e.txt", 9)
    s = AppState(recentLimit=3)
    s.scan(str(tmp_path))
    return s


def node(state, *names):
    n = state.explorer.root
    for name in names:
        n = n.findChild(name)
    return n


def recentNames(state):
    return [n.name for n in getRecentFiles(state)]


# ---------------- the LRU behaviour through the feature ----------------
def testOpeningFilesPutsNewestFirst(state):
    for name in ["a.txt", "b.txt", "c.txt"]:
        openFile(state, node(state, name))
    assert recentNames(state) == ["c.txt", "b.txt", "a.txt"]


def testOpeningAgainMovesToFront(state):
    for name in ["a.txt", "b.txt", "c.txt"]:
        openFile(state, node(state, name))
    openFile(state, node(state, "a.txt"))
    assert recentNames(state) == ["a.txt", "c.txt", "b.txt"]


def testTheLimitIsRespected(state):
    for name in ["a.txt", "b.txt", "c.txt", "d.txt"]:
        openFile(state, node(state, name))
    assert recentNames(state) == ["d.txt", "c.txt", "b.txt"]       # a.txt dropped
    assert state.recent.size == 3


def testDroppedFileIsStillOnTheDisk(state):
    for name in ["a.txt", "b.txt", "c.txt", "d.txt"]:
        openFile(state, node(state, name))
    assert os.path.exists(node(state, "a.txt").path())
    assert node(state, "a.txt") is not None


def testSameNameInTwoFoldersAreTwoEntries(state):
    openFile(state, node(state, "a.txt"))
    openFile(state, node(state, "sub", "a.txt"))
    shown = getRecentFiles(state)
    assert len(shown) == 2
    assert shown[0].parent.name == "sub"


def testFoldersAreNotAdded(state):
    called = []
    assert openFile(state, node(state, "sub"), opener=called.append) is False
    assert getRecentFiles(state) == []
    assert called == []


# ---------------- really opening the file ----------------
def testOpenerIsCalledWithTheRealPath(state):
    called = []
    openFile(state, node(state, "b.txt"), opener=called.append)
    assert called == [node(state, "b.txt").path()]
    assert os.path.exists(called[0])


def testFileIsNotAddedIfOpeningFails(state):
    def broken(path):
        raise OSError("no program for this file")

    with pytest.raises(OSError):
        openFile(state, node(state, "a.txt"), opener=broken)
    assert getRecentFiles(state) == []


# ---------------- evicting and removing ----------------
def testEvictLeastRecent(state):
    openFile(state, node(state, "a.txt"))
    openFile(state, node(state, "b.txt"))
    assert evictLeastRecent(state).name == "a.txt"
    assert recentNames(state) == ["b.txt"]
    evictLeastRecent(state)
    assert evictLeastRecent(state) is None


def testRemoveFromRecent(state):
    openFile(state, node(state, "a.txt"))
    assert removeFromRecent(state, node(state, "a.txt")) is True
    assert removeFromRecent(state, node(state, "a.txt")) is False
    assert getRecentFiles(state) == []


# ---------------- staying right after changes ----------------
def testDeletedFileLeavesThePanel(state):
    victim = node(state, "b.txt")
    openFile(state, node(state, "a.txt"))
    openFile(state, victim)
    state.explorer.root.removeChild(victim)
    state.onRemoved(victim)
    assert recentNames(state) == ["a.txt"]


def testDeletedFolderRemovesItsFilesFromThePanel(state):
    openFile(state, node(state, "a.txt"))
    openFile(state, node(state, "sub", "e.txt"))
    folder = node(state, "sub")
    state.explorer.root.removeChild(folder)
    state.onRemoved(folder)
    assert recentNames(state) == ["a.txt"]


def testRenamedFileKeepsItsPlaceAndShowsTheNewName(state):
    openFile(state, node(state, "a.txt"))
    renamed = node(state, "b.txt")
    openFile(state, renamed)
    old = renamed.name
    renamed.name = "renamed.txt"
    state.onRenamed(renamed, old)
    assert recentNames(state) == ["renamed.txt", "a.txt"]


def testMovedFileKeepsItsPlaceAndShowsTheNewPath(state):
    moved = node(state, "c.txt")
    openFile(state, moved)
    openFile(state, node(state, "a.txt"))
    oldParent = moved.parent
    oldParent.removeChild(moved)
    node(state, "sub").addChild(moved)
    state.onMoved(moved, oldParent)
    assert recentNames(state) == ["a.txt", "c.txt"]
    assert getRecentFiles(state)[1].path().endswith("/sub/c.txt")


def testRescanKeepsThePanelInTheSameOrder(state, tmp_path):
    for name in ["a.txt", "b.txt", "c.txt"]:
        openFile(state, node(state, name))
    state.rescan()
    assert recentNames(state) == ["c.txt", "b.txt", "a.txt"]
    # the entries are the NEW nodes of the new tree
    assert getRecentFiles(state)[0] is node(state, "c.txt")


def testRescanDropsFilesThatNoLongerExist(state, tmp_path):
    for name in ["a.txt", "b.txt", "c.txt"]:
        openFile(state, node(state, name))
    os.remove(os.path.join(str(tmp_path), "b.txt"))
    state.rescan()
    assert recentNames(state) == ["c.txt", "a.txt"]


def testSearchStillWorksAfterRescan(state):
    state.rescan()
    assert len(searchByPrefix(state, "a.txt")) == 2


def testFindByPath(state):
    root = state.explorer.root
    assert findByPath(root, root.name) is root
    assert findByPath(root, root.name + "/sub/e.txt").name == "e.txt"
    assert findByPath(root, root.name + "/sub/missing") is None
    assert findByPath(root, "C:/somewhere/else") is None
