import os
import pytest

from algorithms.treeTraversal import collectFiles, countNodes
from core.tree import TreeNode
from features.explorer import Explorer, formatSize
from services import fileSystem
from services.appState import AppState
from services.fileSystem import cleanPath, fillFolder, scanFolder


def makeFile(folder, name, size):
    path = os.path.join(str(folder), name)
    with open(path, "wb") as f:
        f.write(b"x" * size)
    return path


@pytest.fixture
def sample(tmp_path):
    # root
    #   a.txt (5)
    #   docs/
    #     b.pdf (10)
    #     deep/
    #       c.jpg (20)
    #   empty/
    makeFile(tmp_path, "a.txt", 5)
    docs = tmp_path / "docs"
    docs.mkdir()
    makeFile(docs, "b.pdf", 10)
    deep = docs / "deep"
    deep.mkdir()
    makeFile(deep, "c.jpg", 20)
    (tmp_path / "empty").mkdir()
    return tmp_path


# ---------------- scanning ----------------
def testScanSizesMatchDisk(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    assert e.root.size == 35
    assert e.root.findChild("docs").size == 30
    assert e.root.findChild("docs").findChild("deep").size == 20
    assert e.root.findChild("empty").size == 0
    assert e.skipped == []


def testScanCountsEveryNode(sample):
    root, skipped = scanFolder(str(sample))
    # root + a.txt + docs + b.pdf + deep + c.jpg + empty
    assert countNodes(root) == 7
    assert len(collectFiles(root)) == 3


def testRootNameIsFullPathWithForwardSlashes(sample):
    root, _ = scanFolder(str(sample))
    assert "\\" not in root.name
    assert root.findChild("a.txt").path() == root.name + "/a.txt"
    assert os.path.exists(root.findChild("docs").findChild("b.pdf").path())


def testScanMissingFolderRaises(tmp_path):
    with pytest.raises(NotADirectoryError):
        scanFolder(str(tmp_path / "nope"))


def testScanAFileRaises(sample):
    with pytest.raises(NotADirectoryError):
        scanFolder(os.path.join(str(sample), "a.txt"))


def testUnreadableFolderIsSkippedAndScanContinues(sample, monkeypatch):
    realScandir = os.scandir

    def fakeScandir(path):
        if str(path).endswith("/docs"):
            raise PermissionError("locked")
        return realScandir(path)

    monkeypatch.setattr(fileSystem.os, "scandir", fakeScandir)
    e = Explorer()
    e.scanFolder(str(sample))
    assert len(e.skipped) == 1
    assert e.skipped[0][0].endswith("/docs")
    assert e.root.findChild("a.txt") is not None      # the rest still scanned
    assert e.root.size == 5                           # docs is empty because it was skipped


def testSymbolicLinkIsNotFollowed(sample):
    target = sample / "docs"
    link = sample / "shortcut"
    try:
        os.symlink(str(target), str(link), target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("cannot create symbolic links here")
    e = Explorer()
    e.scanFolder(str(sample))
    assert e.root.findChild("shortcut") is None
    assert any(p.endswith("/shortcut") for p, _ in e.skipped)
    assert e.root.size == 35                          # not counted twice


def testRescanSeesNewFile(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    makeFile(sample, "new.bin", 100)
    e.rescan()
    assert e.root.size == 135
    assert e.root.findChild("new.bin") is not None


@pytest.mark.skipif(os.name != "nt", reason="drive letters exist only on Windows")
def testCleanPathKeepsTheSlashOfADriveRoot():
    assert cleanPath("C:\\") == "C:/"
    assert cleanPath("C:/") == "C:/"
    assert cleanPath("C:\\data\\") == "C:/data"


def testScanBelowARootEndingInSlashHasNoDoubleSlash(sample, monkeypatch):
    # A drive root ends in "/". A normal folder with "/" added stands in for it here
    realScandir = os.scandir
    opened = []

    def recordingScandir(path):
        opened.append(path)
        return realScandir(path)

    monkeypatch.setattr(fileSystem.os, "scandir", recordingScandir)
    base = cleanPath(str(sample))
    root = TreeNode(base + "/", isFolder=True)
    fillFolder(root, base + "/", [])
    assert base + "/docs" in opened
    assert base + "/docs/deep" in opened
    assert root.findChild("docs").findChild("b.pdf").path() == base + "/docs/b.pdf"


# ---------------- back and forward ----------------
def testOpenFolderAndBackForward(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    assert e.openFolder("docs")
    assert e.openFolder("deep")
    assert e.current.name == "deep"
    assert e.goBack() and e.current.name == "docs"
    assert e.goBack() and e.current is e.root
    assert e.goForward() and e.current.name == "docs"


def testBackAndForwardWhenNothingToGoTo(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    assert not e.goBack()
    assert not e.goForward()
    assert not e.canGoBack() and not e.canGoForward()


def testOpeningNewFolderClearsForward(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    e.openFolder("docs")
    e.goBack()
    assert e.canGoForward()
    e.openFolder("empty")
    assert not e.canGoForward()
    assert e.goBack() and e.current is e.root


def testOpenMissingFolderOrFileFails(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    assert not e.openFolder("nothing")
    assert not e.openFolder("a.txt")
    assert e.current is e.root
    assert e.back.isEmpty()


def testOpenBeforeScanFails():
    e = Explorer()
    assert not e.openFolder("x")
    assert not e.goBack()
    assert e.displayTree() == []


def testRescanResetsHistory(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    e.openFolder("docs")
    e.rescan()
    assert e.current is e.root
    assert not e.canGoBack()


def testRefreshSizesAfterRemovingANode(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    docs = e.root.findChild("docs")
    e.root.removeChild(docs)
    e.refreshSizes()
    assert e.root.size == 5


# ---------------- deleting folders in the history ----------------
@pytest.fixture
def state(sample):
    s = AppState()
    s.scan(str(sample))
    return s


def deleteNode(state, node):
    # What a delete does to the tree, followed by its hook
    node.parent.removeChild(node)
    state.onRemoved(node)


def jumpTo(e, folder):
    # Go straight to any folder, like a click on a search result would
    e.back.push(e.current)
    e.forward.clear()
    e.current = folder


def testDeletedFolderLeavesForward(state):
    e = state.explorer
    e.openFolder("docs")
    e.openFolder("deep")
    e.goBack()
    e.goBack()
    deleteNode(state, e.root.findChild("docs"))       # deep is inside it
    assert e.current is e.root
    assert not e.canGoForward()
    assert not e.goForward()


def testForwardKeepsFoldersThatStillExist(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    e.openFolder("docs")
    e.openFolder("deep")
    e.goBack()
    e.goBack()
    deleteNode(state, docs.findChild("deep"))
    assert e.goForward() and e.current is docs
    assert not e.canGoForward()


def testDeletedFolderLeavesBack(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    empty = e.root.findChild("empty")
    e.openFolder("docs")
    e.openFolder("deep")
    jumpTo(e, empty)                                  # back = root, docs, deep
    deleteNode(state, docs)
    assert e.current is empty
    assert e.back.itemsTopFirst() == [e.root]
    assert e.goBack() and e.current is e.root
    assert not e.canGoBack()


def testDeletingTheCurrentFolderGoesBack(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    e.openFolder("docs")
    e.openFolder("deep")
    deleteNode(state, e.current)
    assert e.current is docs
    assert e.back.itemsTopFirst() == [e.root]
    assert not e.canGoForward()


def testDeletingTheParentOfTheCurrentFolder(state):
    e = state.explorer
    e.openFolder("docs")
    e.openFolder("deep")
    deleteNode(state, e.root.findChild("docs"))
    assert e.current is e.root
    assert not e.canGoBack() and not e.canGoForward()


def testDeletingTheCurrentFolderWithEmptyBackGoesToRoot(state):
    e = state.explorer
    e.current = e.root.findChild("docs")
    deleteNode(state, e.current)
    assert e.current is e.root


def testNoRepeatsAreLeftAfterADelete(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    empty = e.root.findChild("empty")
    # back = root, empty, docs, empty and docs is shown
    jumpTo(e, empty)
    jumpTo(e, docs)
    jumpTo(e, empty)
    jumpTo(e, docs)
    deleteNode(state, docs)
    assert e.current is empty
    assert e.back.itemsTopFirst() == [e.root]
    assert e.goBack() and e.current is e.root


def testTopOfForwardIsNotTheCurrentFolder(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    empty = e.root.findChild("empty")
    jumpTo(e, docs)
    jumpTo(e, empty)
    e.goBack()                                        # docs is shown, forward = empty
    e.back.push(empty)
    deleteNode(state, docs)
    assert e.current is empty
    assert not e.canGoForward()


def testDeletingAFileDoesNotChangeTheHistory(state):
    e = state.explorer
    docs = e.root.findChild("docs")
    e.openFolder("docs")
    e.openFolder("deep")
    e.goBack()
    deep = docs.findChild("deep")
    deleteNode(state, docs.findChild("b.pdf"))
    assert e.current is docs
    assert e.back.itemsTopFirst() == [e.root]
    assert e.forward.itemsTopFirst() == [deep]


# ---------------- showing ----------------
def testDisplayTreeListsChildren(sample):
    e = Explorer()
    e.scanFolder(str(sample))
    lines = e.displayTree()
    assert len(lines) == 1 + 3                       # header + a.txt, docs, empty
    text = " ".join(lines)
    assert "a.txt" in text and "docs" in text and "[folder]" in text


def testFormatSize():
    assert formatSize(0) == "0 B"
    assert formatSize(500) == "500 B"
    assert formatSize(1024) == "1.0 KB"
    assert formatSize(1536) == "1.5 KB"
    assert formatSize(5 * 1024 * 1024) == "5.0 MB"
