import os
import pytest

from algorithms.treeTraversal import collectFiles, countNodes
from features.explorer import Explorer, formatSize
from services import fileSystem
from services.fileSystem import scanFolder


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
