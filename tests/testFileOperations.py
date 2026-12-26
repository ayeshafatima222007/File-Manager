import errno
import os
import stat
import subprocess
import sys
import time
import pytest

from services import fileSystem
from services.fileSystem import (binPath, cleanPath, currentTime, deleteForever, freePath, listBin, makeFolder,
                                 monthOf, movePath, namesIn, partsInside, pathExists, readNode, readText,
                                 removeEmptyFolder, scanFolder)

oldDate = 1_600_000_000              # a fixed date in 2020, in seconds
onWindows = os.name == "nt"


def makeFile(root, name, content=b"data"):
    path = os.path.join(str(root), *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)
    os.utime(path, (oldDate, oldDate))
    return cleanPath(path)


def readFile(path):
    with open(path, "rb") as f:
        return f.read()


def snapshot(root):
    # Every file and folder with its content, to see if anything changed
    result = []
    for folder, folderNames, fileNames in os.walk(str(root)):
        for name in folderNames:
            result.append((os.path.join(folder, name), None))
        for name in fileNames:
            path = os.path.join(folder, name)
            result.append((path, readFile(path)))
    return sorted(result, key=str)


def makeJunction(link, target):
    if not onWindows:
        pytest.skip("junctions exist only on Windows")
    subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(str(link)), os.path.normpath(str(target))], check=True, capture_output=True)


@pytest.fixture(autouse=True)
def appData(tmp_path, monkeypatch):
    # No test here may ever reach the real appData
    folder = cleanPath(str(tmp_path / "appData"))
    monkeypatch.setattr(fileSystem, "appDataFolder", folder)
    return folder


@pytest.fixture
def base(tmp_path):
    folder = tmp_path / "files"
    folder.mkdir()
    return cleanPath(str(folder))


@pytest.fixture
def otherDrive(monkeypatch):
    # Every rename fails the way it does between two drives
    def fakeRename(old, new):
        raise OSError(errno.EXDEV, "different drives")
    monkeypatch.setattr(fileSystem.os, "rename", fakeRename)


def refuseToDelete(monkeypatch, name):
    # Deleting this file fails, as if another program had it open
    realRemove = os.remove

    def fakeRemove(path):
        if cleanPath(path) == name:
            raise PermissionError(errno.EACCES, "in use")
        realRemove(path)
    monkeypatch.setattr(fileSystem.os, "remove", fakeRemove)


# ---------------- the app's own folder ----------------
def testAppDataFolderIsInTheProjectRoot(tmp_path):
    # A new Python started in another folder, so the current directory cannot matter
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = "import sys; sys.path.insert(0, sys.argv[1]); from services import fileSystem; "
    code += "print(ascii(fileSystem.appDataFolder))"
    result = subprocess.run([sys.executable, "-c", code, project], cwd=str(tmp_path),
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == ascii(cleanPath(project) + "/appData")


def testScanLeavesOutAppData(tmp_path, base):
    makeFile(base, "a.txt")
    makeFile(tmp_path, "appData/bin/1_gone.txt")
    root, skipped = scanFolder(str(tmp_path))
    assert root.findChild("appData") is None
    assert root.findChild("files").findChild("a.txt") is not None
    assert skipped == []


@pytest.mark.skipif(not onWindows, reason="only Windows ignores capital letters")
def testScanLeavesOutAppDataInAnotherCase(tmp_path, base, monkeypatch):
    makeFile(tmp_path, "appData/bin/1_gone.txt")
    monkeypatch.setattr(fileSystem, "appDataFolder", str(tmp_path / "APPDATA").upper())
    root, skipped = scanFolder(str(tmp_path))
    assert root.findChild("appData") is None
    assert skipped == []
    with pytest.raises(ValueError):
        scanFolder(str(tmp_path / "appdata"))


def testScanKeepsAnotherFolderCalledAppData(tmp_path, base):
    makeFile(base, "appData/mine.txt")
    root, _ = scanFolder(str(tmp_path))
    assert root.findChild("files").findChild("appData").findChild("mine.txt") is not None


def testScanOfAppDataRaises(tmp_path, appData):
    with pytest.raises(ValueError):
        scanFolder(appData)                          # also when it does not exist yet
    makeFile(tmp_path, "appData/bin/1_folder/a.txt")
    makeFile(tmp_path, "appData2/a.txt")
    for path in [appData, appData + "/", appData + "/bin", appData + "/bin/1_folder"]:
        with pytest.raises(ValueError):
            scanFolder(path)
    assert scanFolder(appData + "2")[0].findChild("a.txt") is not None


# ---------------- pathExists ----------------
def testPathExists(base):
    path = makeFile(base, "a.txt")
    assert pathExists(path)
    assert pathExists(base)
    assert not pathExists(base + "/b.txt")


# ---------------- movePath on one drive ----------------
def testRenameAndMoveAFile(base):
    path = makeFile(base, "a.txt", b"hello")
    makeFolder(base + "/docs")
    movePath(path, base + "/b.txt")
    movePath(base + "/b.txt", base + "/docs/c.txt")
    assert os.listdir(base) == ["docs"]
    assert readFile(base + "/docs/c.txt") == b"hello"
    assert os.path.getmtime(base + "/docs/c.txt") == oldDate


def testMoveAFolderWithContents(base):
    makeFile(base, "docs/deep/a.txt", b"hello")
    makeFolder(base + "/other")
    movePath(base + "/docs", base + "/other/docs2")
    assert not pathExists(base + "/docs")
    assert readFile(base + "/other/docs2/deep/a.txt") == b"hello"


def testMoveMissingPathsRaise(base):
    path = makeFile(base, "a.txt")
    with pytest.raises(FileNotFoundError):
        movePath(base + "/nope.txt", base + "/b.txt")
    with pytest.raises(FileNotFoundError):
        movePath(path, base + "/nope/a.txt")
    with pytest.raises(FileNotFoundError):
        movePath(path, path + "/b.txt")              # the parent is a file
    assert readFile(path) == b"data"


def testMoveNeverOverwrites(base):
    makeFile(base, "a.txt", b"a")
    makeFile(base, "b.txt", b"b")
    makeFile(base, "docs/c.txt", b"c")
    makeFolder(base + "/empty")
    before = snapshot(base)
    for old, new in [("a.txt", "b.txt"), ("a.txt", "a.txt"), ("a.txt", "empty"), ("docs", "a.txt"),
                     ("docs", "empty"), ("empty", "docs"), ("docs", "docs")]:
        with pytest.raises(FileExistsError):
            movePath(base + "/" + old, base + "/" + new)
    assert snapshot(base) == before


@pytest.mark.skipif(not onWindows, reason="on Linux these are two different names")
def testChangeOnlyCapitalLetters(base):
    makeFile(base, "a.txt", b"a")
    makeFile(base, "docs/c.txt", b"c")
    movePath(base + "/a.txt", base + "/A.txt")
    movePath(base + "/docs", base + "/Docs")
    assert sorted(os.listdir(base)) == ["A.txt", "Docs"]
    assert readFile(base + "/A.txt") == b"a"
    assert readFile(base + "/Docs/c.txt") == b"c"


@pytest.mark.skipif(not onWindows, reason="on Linux these are two different names")
def testAnotherFileInAnotherCaseIsNotOverwritten(base):
    makeFile(base, "a.txt", b"a")
    makeFile(base, "b.txt", b"b")
    with pytest.raises(FileExistsError):
        movePath(base + "/a.txt", base + "/B.TXT")
    assert readFile(base + "/b.txt") == b"b"


def testMoveAFolderIntoItselfRaises(base):
    makeFile(base, "docs/deep/a.txt")
    makeFile(base, "docs2/b.txt")
    before = snapshot(base)
    for new in ["docs/docs", "docs/deep/docs", "docs/nope/docs"]:
        with pytest.raises(ValueError):
            movePath(base + "/docs", base + "/" + new)
    assert snapshot(base) == before
    movePath(base + "/docs", base + "/docs2/docs")   # a similar name is not inside
    assert pathExists(base + "/docs2/docs/deep/a.txt")


@pytest.mark.skipif(not onWindows, reason="only Windows ignores capital letters")
def testMoveAFolderIntoItselfInAnotherCaseRaises(base):
    makeFolder(base + "/docs")
    with pytest.raises(ValueError):
        movePath(base + "/docs", base + "/DOCS/inner")


def testLockedFileErrorChangesNothing(base, monkeypatch):
    path = makeFile(base, "a.txt")
    before = snapshot(base)

    def fakeRename(old, new):
        raise PermissionError(errno.EACCES, "in use")
    monkeypatch.setattr(fileSystem.os, "rename", fakeRename)
    with pytest.raises(PermissionError):
        movePath(path, base + "/b.txt")
    assert snapshot(base) == before


@pytest.mark.skipif(not onWindows, reason="only Windows locks open files")
def testReallyLockedFileChangesNothing(base):
    path = makeFile(base, "a.txt")
    with open(path, "rb"):
        with pytest.raises(PermissionError):
            movePath(path, base + "/b.txt")
    assert os.listdir(base) == ["a.txt"]
    assert readFile(path) == b"data"


# ---------------- movePath to another drive ----------------
def testOtherDriveMovesAFileAndKeepsTheDate(base, otherDrive):
    path = makeFile(base, "a.txt", b"hello")
    movePath(path, base + "/b.txt")
    assert os.listdir(base) == ["b.txt"]
    assert readFile(base + "/b.txt") == b"hello"
    assert os.path.getmtime(base + "/b.txt") == oldDate


def testOtherDriveMovesAFolderAndKeepsTheDates(base, otherDrive):
    makeFile(base, "docs/deep/a.txt", b"hello")
    makeFolder(base + "/docs/empty")
    os.utime(base + "/docs/deep", (oldDate, oldDate))
    os.utime(base + "/docs", (oldDate, oldDate))
    movePath(base + "/docs", base + "/moved")
    assert os.listdir(base) == ["moved"]
    assert readFile(base + "/moved/deep/a.txt") == b"hello"
    assert os.path.isdir(base + "/moved/empty")
    for name in ["/moved", "/moved/deep", "/moved/deep/a.txt"]:
        assert os.path.getmtime(base + name) == oldDate


def testOtherDriveNeverOverwrites(base, otherDrive):
    makeFile(base, "a.txt", b"a")
    makeFile(base, "b.txt", b"b")
    before = snapshot(base)
    with pytest.raises(FileExistsError):
        movePath(base + "/a.txt", base + "/b.txt")
    assert snapshot(base) == before


def testNameTakenAfterTheCheckIsNotOverwrittenOrDeleted(base, monkeypatch):
    # Another program creates the new name between our check and our copy
    makeFile(base, "a.txt", b"a")
    makeFile(base, "docs/c.txt", b"c")

    def fakeRename(old, new):
        if os.path.isdir(old):
            makeFile(new, "theirs.txt")
        else:
            makeFile(base, "new.txt", b"theirs")
        raise OSError(errno.EXDEV, "different drives")
    monkeypatch.setattr(fileSystem.os, "rename", fakeRename)
    with pytest.raises(FileExistsError):
        movePath(base + "/a.txt", base + "/new.txt")
    with pytest.raises(FileExistsError):
        movePath(base + "/docs", base + "/newDocs")
    assert readFile(base + "/new.txt") == b"theirs"
    assert os.listdir(base + "/newDocs") == ["theirs.txt"]
    assert readFile(base + "/a.txt") == b"a"
    assert readFile(base + "/docs/c.txt") == b"c"


def testOtherDriveMovesAReadOnlyFile(base, otherDrive):
    path = makeFile(base, "a.txt")
    os.chmod(path, stat.S_IREAD)
    movePath(path, base + "/b.txt")
    assert os.listdir(base) == ["b.txt"]
    assert not os.stat(base + "/b.txt").st_mode & stat.S_IWRITE
    os.chmod(base + "/b.txt", stat.S_IREAD | stat.S_IWRITE)


def testFailedFileCopyIsRemoved(base, otherDrive, monkeypatch):
    path = makeFile(base, "a.txt")
    before = snapshot(base)

    def fakeCopy(old, new):
        with open(new, "wb") as f:
            f.write(b"da")
        raise OSError(errno.ENOSPC, "disk full")
    monkeypatch.setattr(fileSystem.shutil, "copy2", fakeCopy)
    with pytest.raises(OSError, match="disk full"):
        movePath(path, base + "/b.txt")
    assert snapshot(base) == before


def testFailedFolderCopyIsRemoved(base, otherDrive, monkeypatch):
    makeFile(base, "docs/a.txt")
    before = snapshot(base)

    def fakeCopyTree(old, new, **options):
        makeFile(new, "deep/partial.txt")
        raise OSError(errno.ENOSPC, "disk full")
    monkeypatch.setattr(fileSystem.shutil, "copytree", fakeCopyTree)
    with pytest.raises(OSError, match="disk full"):
        movePath(base + "/docs", base + "/moved")
    assert snapshot(base) == before


def testCopyThatCannotBeRemovedIsReported(base, otherDrive, monkeypatch):
    path = makeFile(base, "a.txt")

    def fakeCopy(old, new):
        raise OSError(errno.ENOSPC, "disk full")
    monkeypatch.setattr(fileSystem.shutil, "copy2", fakeCopy)
    refuseToDelete(monkeypatch, base + "/b.txt")
    with pytest.raises(OSError, match="could not be removed"):
        movePath(path, base + "/b.txt")
    assert readFile(path) == b"data"


def testFileThatCannotBeDeletedAfterTheCopy(base, otherDrive, monkeypatch):
    path = makeFile(base, "a.txt")
    before = snapshot(base)
    refuseToDelete(monkeypatch, path)
    with pytest.raises(PermissionError):
        movePath(path, base + "/b.txt")
    assert snapshot(base) == before


def testFolderThatCannotBeFullyDeletedKeepsTheCopy(base, otherDrive, monkeypatch):
    makeFile(base, "docs/a.txt", b"a")
    locked = makeFile(base, "docs/b.txt", b"b")
    refuseToDelete(monkeypatch, locked)
    with pytest.raises(OSError, match="could not be fully deleted"):
        movePath(base + "/docs", base + "/moved")
    assert readFile(base + "/moved/a.txt") == b"a"
    assert readFile(base + "/moved/b.txt") == b"b"
    assert readFile(locked) == b"b"


def testOtherDriveKeepsALinkAsALink(base, tmp_path, otherDrive):
    outside = makeFile(tmp_path, "outside/keep.txt", b"keep")
    makeFile(base, "docs/a.txt")
    try:
        os.symlink(outside, base + "/docs/link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("cannot create symbolic links here")
    movePath(base + "/docs", base + "/moved")
    assert os.path.islink(base + "/moved/link.txt")
    assert readFile(outside) == b"keep"


def testOtherDriveRefusesAJunction(base, tmp_path, otherDrive):
    makeFile(tmp_path, "outside/keep.txt", b"keep")
    makeFile(base, "docs/a.txt")
    makeJunction(base + "/docs/link", tmp_path / "outside")
    with pytest.raises(OSError, match="shortcut"):
        movePath(base + "/docs", base + "/moved")
    assert os.listdir(base) == ["docs"]
    assert sorted(os.listdir(base + "/docs")) == ["a.txt", "link"]


# ---------------- makeFolder and removeEmptyFolder ----------------
def testMakeFolder(base):
    assert makeFolder(base + "/new") is True
    assert os.path.isdir(base + "/new")
    makeFile(base, "new/a.txt")
    assert makeFolder(base + "/new") is False
    assert readFile(base + "/new/a.txt") == b"data"


def testMakeFolderProblemsRaise(base):
    path = makeFile(base, "a.txt")
    with pytest.raises(FileExistsError):
        makeFolder(path)
    with pytest.raises(FileNotFoundError):
        makeFolder(base + "/nope/new")               # only one folder at a time
    assert readFile(path) == b"data"


def testRemoveEmptyFolder(base):
    makeFolder(base + "/empty")
    path = makeFile(base, "docs/a.txt")
    makeFolder(base + "/outer")
    makeFolder(base + "/outer/inner")
    assert removeEmptyFolder(base + "/empty") is True
    assert not pathExists(base + "/empty")
    assert removeEmptyFolder(base + "/docs") is False
    assert removeEmptyFolder(base + "/outer") is False
    assert removeEmptyFolder(path) is False
    assert removeEmptyFolder(base + "/nope") is False
    assert readFile(path) == b"data"
    assert pathExists(base + "/outer/inner")


# ---------------- binPath ----------------
def testBinPath(appData):
    assert not pathExists(appData)
    assert binPath(7, "a.txt") == appData + "/bin/7_a.txt"
    assert os.path.isdir(appData + "/bin")
    assert binPath(8, "a.txt") == appData + "/bin/8_a.txt"
    assert os.listdir(appData + "/bin") == []


def testBinPathWithASlashRaises():
    for name in ["../a.txt", "x\\a.txt", "x/../../a.txt"]:
        with pytest.raises(ValueError):
            binPath(1, name)


# ---------------- deleteForever ----------------
def testDeleteForeverRemovesAFileAndAFolder(appData):
    one = makeFile(appData, "bin/1_a.txt")
    makeFile(appData, "bin/2_docs/deep/b.txt")
    other = makeFile(appData, "bin/3_a.txt")
    deleteForever(one)
    deleteForever(appData + "/bin/2_docs")
    assert os.listdir(appData + "/bin") == ["3_a.txt"]
    assert pathExists(other)


def testDeleteForeverRefusesEverythingOutsideTheBin(base, appData, tmp_path):
    makeFile(base, "a.txt")
    makeFile(appData, "bin/1_a.txt")
    makeFile(appData, "bin.json")
    makeFile(appData, "bin2/a.txt")
    before = snapshot(tmp_path)
    for path in [base, base + "/a.txt", base + "/nope.txt", appData, appData + "/bin", appData + "/bin/",
                 appData + "/bin/.", appData + "/bin/x/..", appData + "/bin.json", appData + "/bin2/a.txt",
                 appData + "/bin/..", appData + "/bin/../bin.json", appData + "/bin/../../files/a.txt"]:
        with pytest.raises(ValueError):
            deleteForever(path)
    assert snapshot(tmp_path) == before


def testDeleteForeverOnAMissingItemRaises(appData):
    binPath(1, "a.txt")
    with pytest.raises(FileNotFoundError):
        deleteForever(appData + "/bin/1_a.txt")


def testDeleteForeverWorksOnReadOnlyItems(appData):
    one = makeFile(appData, "bin/1_a.txt")
    two = makeFile(appData, "bin/2_docs/b.txt")
    os.chmod(one, stat.S_IREAD)
    os.chmod(two, stat.S_IREAD)
    if onWindows:
        os.chmod(appData + "/bin/2_docs", stat.S_IREAD)
    deleteForever(one)
    deleteForever(appData + "/bin/2_docs")
    assert os.listdir(appData + "/bin") == []


@pytest.mark.skipif(not onWindows, reason="only Windows refuses to delete a read-only file")
def testReadOnlyMarkComesBackWhenTheDeleteStillFails(appData, monkeypatch):
    path = makeFile(appData, "bin/1_a.txt")
    os.chmod(path, stat.S_IREAD)
    refuseToDelete(monkeypatch, path)
    with pytest.raises(PermissionError):
        deleteForever(path)
    assert not os.stat(path).st_mode & stat.S_IWRITE
    os.chmod(path, stat.S_IREAD | stat.S_IWRITE)


def testDeleteForeverDoesNotFollowAJunction(base, appData):
    keep = makeFile(base, "keep.txt", b"keep")
    makeFile(appData, "bin/2_docs/a.txt")
    makeJunction(appData + "/bin/1_link", base)
    makeJunction(appData + "/bin/2_docs/link", base)
    for path in ["/bin/1_link", "/bin/1_link/keep.txt"]:
        with pytest.raises(ValueError):
            deleteForever(appData + path)
    deleteForever(appData + "/bin/2_docs")           # the junction inside goes, its target stays
    assert not pathExists(appData + "/bin/2_docs")
    assert readFile(keep) == b"keep"


def testDeleteForeverRefusesALinkOutsideThatLeadsIntoTheBin(base, appData):
    makeFile(appData, "bin/1_docs/a.txt")
    makeJunction(base + "/link", appData + "/bin/1_docs")
    with pytest.raises(ValueError):
        deleteForever(base + "/link")
    assert pathExists(base + "/link/a.txt")


# ---------------- currentTime, freePath, readNode, partsInside and listBin ----------------
def testCurrentTime(base):
    path = makeFile(base, "a.txt")
    os.utime(path)                                   # now
    assert abs(currentTime() - os.path.getmtime(path)) < 60


def testFreePathForAFile(base):
    path = base + "/report.pdf"
    assert freePath(path) == path
    makeFile(base, "report.pdf")
    assert freePath(path) == base + "/report (1).pdf"
    makeFile(base, "report (1).pdf")
    makeFile(base, "report (3).pdf")
    assert freePath(path) == base + "/report (2).pdf"
    for name, expected in [("a.tar.gz", "a.tar (1).gz"), (".gitignore", ".gitignore (1)"), ("notes", "notes (1)")]:
        makeFile(base, name)
        assert freePath(base + "/" + name) == base + "/" + expected


def testFreePathForAFolder(base):
    makeFolder(base + "/v1.2")
    assert freePath(base + "/v1.2") == base + "/v1.2 (1)"
    makeFolder(base + "/v1.2 (1)")
    assert freePath(base + "/v1.2") == base + "/v1.2 (2)"
    makeFile(base, "a.b")                            # a file is there, but a folder will come
    assert freePath(base + "/a.b", isFolder=True) == base + "/a.b (1)"
    assert freePath(base + "/v1.2", isFolder=False) == base + "/v1 (1).2"


def testReadNodeOfAFile(base):
    node, skipped = readNode(makeFile(base, "docs/a.txt", b"hello"))
    assert (node.name, node.isFolder, node.size, node.modified) == ("a.txt", False, 5, oldDate)
    assert node.parent is None and skipped == []


def testReadNodeOfAFolder(base):
    makeFile(base, "docs/deep/a.txt", b"hello")
    makeFolder(base + "/docs/empty")
    node, skipped = readNode(base + "/docs/")
    assert (node.name, node.isFolder, node.parent, skipped) == ("docs", True, None, [])
    assert node.findChild("empty").isFolder
    assert node.findChild("deep").findChild("a.txt").size == 5


def testReadNodeProblems(base, tmp_path):
    with pytest.raises(FileNotFoundError):
        readNode(base + "/nope")
    makeFile(tmp_path, "outside/keep.txt")
    makeFile(base, "docs/a.txt")
    makeJunction(base + "/docs/link", tmp_path / "outside")
    with pytest.raises(OSError, match="shortcut"):
        readNode(base + "/docs/link")
    node, skipped = readNode(base + "/docs")
    assert [child.name for child in node.children] == ["a.txt"]
    assert skipped == [(base + "/docs/link", "shortcut not followed")]


def testPartsInside(base):
    path = makeFile(base, "docs/deep/a.txt")
    makeFile(base, "docs2/b.txt")
    assert partsInside(path, base) == ["docs", "deep", "a.txt"]
    assert partsInside(path, base + "/docs/deep") == ["a.txt"]
    assert partsInside(base + "/docs2/b.txt", base + "/docs") == []
    assert partsInside(base, base) == []
    if onWindows:
        assert partsInside(path.upper(), base) == ["docs", "deep", "a.txt"]
        assert partsInside(path, path[:3])[-1] == "a.txt"      # a drive root


def testListBin(appData):
    assert listBin() == []
    assert not pathExists(appData)                   # looking does not create it
    makeFile(appData, "bin/1_a.txt")
    makeFile(appData, "bin/2_docs/b.txt")
    assert sorted(listBin()) == ["1_a.txt", "2_docs"]


# ---------------- months and names, for auto-organize ----------------
def testMonthOfIsInLocalTime():
    for year, month, day, hour in [(2026, 12, 31, 23), (2026, 1, 1, 0), (2024, 2, 29, 12)]:
        seconds = time.mktime((year, month, day, hour, 30, 0, 0, 0, -1))
        assert monthOf(seconds) == str(year) + "-" + format(month, "02d")
        assert monthOf(seconds + 0.75) == monthOf(seconds)


@pytest.mark.parametrize("modified", [1e30, -1e30, float("inf"), float("nan"), 10 ** 40])
def testMonthOfAnImpossibleDateIsEmpty(modified):
    assert monthOf(modified) == ""


@pytest.mark.parametrize("error", [OSError, OverflowError, ValueError])
def testMonthOfWhenTheSystemRefuses(monkeypatch, error):
    def refuse(seconds):
        raise error("bad date")
    monkeypatch.setattr(fileSystem.time, "localtime", refuse)
    assert monthOf(oldDate) == ""


def testNamesIn(base):
    assert namesIn(base) == [] and namesIn(base + "/missing") == []
    makeFile(base, "A.txt")
    makeFile(base, "docs/deep.txt")
    assert sorted(namesIn(base)) == ["A.txt", "docs"]
    assert not pathExists(base + "/missing")


# ---------------- readText ----------------
@pytest.mark.parametrize("content, text", [
    (b"", ""), (b"import a\r\n", "import a\r\n"), ("\u00fcber".encode("utf-8"), "\u00fcber"),
    (b"\xef\xbb\xbfabc", "abc"), (b"\xef\xbb\xbf", ""), (b"\xff\xfea\x00b\x00", "ab"), (b"\xfe\xff\x00a\x00b", "ab"),
    (b"a\xffb", "a\ufffdb"), (b"\xff\xfea\x00b", "a\ufffd"), (b"a\x00b", "a\x00b")])
def testReadText(base, content, text):
    path = makeFile(base, "a.md", content)
    before = os.stat(path).st_mtime_ns
    assert readText(path) == text
    assert readFile(path) == content and os.stat(path).st_mtime_ns == before


def testReadTextHasALimit(base):
    path = makeFile(base, "a.md", b"a" * (5 * 1024 * 1024))
    assert len(readText(path)) == 5 * 1024 * 1024
    with open(path, "ab") as f:
        f.write(b"a")
    with pytest.raises(ValueError, match="5 MB"):
        readText(path)


def testReadTextThatCannotBeOpened(base):
    with pytest.raises(FileNotFoundError):
        readText(base + "/missing.md")
    with pytest.raises(OSError):
        readText(base)
