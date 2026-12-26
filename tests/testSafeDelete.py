import errno
import json
import os
import subprocess
import sys
import pytest

from algorithms.treeTraversal import collectNodes
from features import safeDelete
from features.recentFiles import getRecentFiles, openFile
from features.safeDelete import (Bin, BinItem, emptyBin, formatBin, getBinItems, itemsToRemoveFor, loadBin,
                                 moveToBin, removeOldest, restoreFile)
from features.search import searchByPrefix, searchByType
from services import fileSystem, storage
from services.appState import AppState
from services.fileSystem import cleanPath, pathExists

onWindows = os.name == "nt"


class Crash(BaseException):
    # The program stops here. Not an Exception, so no normal error handling catches it
    pass


def makeFile(root, name, content=b"data"):
    path = os.path.join(str(root), *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)
    return cleanPath(path)


def readFile(path):
    with open(path, "rb") as f:
        return f.read()


@pytest.fixture(autouse=True)
def appData(tmp_path, monkeypatch):
    # No test here may ever reach the real appData
    folder = cleanPath(str(tmp_path / "appData"))
    monkeypatch.setattr(fileSystem, "appDataFolder", folder)
    return folder


@pytest.fixture
def base(tmp_path):
    folder = tmp_path / "files"
    makeFile(folder, "report.pdf", b"root")
    makeFile(folder, "notes.txt", b"notes")
    makeFile(folder, "docs/report.pdf", b"in docs")
    makeFile(folder, "docs/deep/old.pdf", b"old one")
    makeFile(folder, "docs/deep/a.txt", b"a")
    return cleanPath(str(folder))


def openState(path, binLimit=50):
    # A new AppState, as after a restart
    state = AppState(binLimit=binLimit)
    state.scan(path)
    return state


@pytest.fixture
def state(base):
    return openState(base)


def find(state, path):
    node = state.explorer.root
    for name in path.split("/"):
        node = node.findChild(name)
    return node


def delete(state, path):
    return moveToBin(state, find(state, path))


def binFiles(appData):
    return sorted(os.listdir(appData + "/bin"))


def savedBin(appData):
    with open(appData + "/bin.json", encoding="utf-8") as f:
        return json.load(f)


def writeBin(appData, data):
    makeFile(appData, "bin.json", json.dumps(data).encode("utf-8"))


def record(binId, name, originalPath, **changes):
    result = {"binId": binId, "name": name, "originalPath": originalPath, "isFolder": False,
              "size": 4, "deletedAt": 1.5}
    result.update(changes)
    return result


def describe(node):
    # The tree as plain values, in a fixed order
    children = sorted([describe(child) for child in node.children])
    return [node.name, node.isFolder, node.size, children]


def checkInStep(state):
    # The tree, the folder sizes and both search indexes must match a fresh scan of the disk
    fresh = AppState()
    fresh.scan(state.explorer.root.name)
    assert describe(state.explorer.root) == describe(fresh.explorer.root)
    nodes = collectNodes(state.explorer.root)[1:]
    for node in nodes:
        found = [n for n in searchByPrefix(state, node.name) if n is node]
        assert len(found) == 1
        assert node.parent.findChild(node.name) is node
    assert len(state.nameIndex.prefixSearch("")) == len(nodes)
    files = [n for n in nodes if not n.isFolder]
    indexed = [n for group in state.extMap.values() for n in group]
    assert sorted(map(id, indexed)) == sorted(map(id, files))


def checkRecords(appData):
    # Every file in the bin has a record on the disk, and every record has a file
    names = [str(r["binId"]) + "_" + r["name"] for r in savedBin(appData)["items"]]
    assert sorted(names) == binFiles(appData)


def failWith(error):
    def fail(*args, **options):
        raise error
    return fail


@pytest.fixture
def otherDrive(monkeypatch):
    # Every rename fails the way it does between two drives
    monkeypatch.setattr(fileSystem.os, "rename", failWith(OSError(errno.EXDEV, "different drives")))


def lockFile(monkeypatch, name):
    # Deleting a file with this name fails, as if another program had it open
    realRemove = os.remove

    def fakeRemove(path):
        if os.path.basename(path) == name:
            raise PermissionError(errno.EACCES, "in use")
        realRemove(path)
    monkeypatch.setattr(fileSystem.os, "remove", fakeRemove)


def crashAfter(monkeypatch, steps):
    # The program stops when this many changes on the disk are done. After that nothing
    # can change the disk any more, just like after a real crash
    done = []

    def wrap(name):
        real = getattr(safeDelete, name)

        def step(*args):
            if len(done) == steps:
                raise Crash()
            result = real(*args)
            done.append(name)
            if len(done) == steps:
                raise Crash()
            return result
        monkeypatch.setattr(safeDelete, name, step)
    for name in ["saveData", "movePath", "makeFolder", "removeEmptyFolder", "deleteForever"]:
        wrap(name)
    return done


# ---------------- Bin, without a disk ----------------
def item(binId, size=10):
    return BinItem(binId, "f" + str(binId), "C:/f" + str(binId), False, size, 0)


def ids(items):
    return [i.binId for i in items]


def testBinKeepsTheOrder():
    b = Bin(3)
    assert b.isEmpty() and b.oldest() is None and b.getAll() == []
    for i in [1, 2, 3]:
        assert not b.isFull()
        b.add(item(i))
    assert b.isFull() and not b.isEmpty()
    assert ids(b.getAll()) == [3, 2, 1]
    assert b.oldest().binId == 1
    assert (b.size, b.limit, b.totalSize, b.nextId) == (3, 3, 30, 4)


def testBinRemovesFromTheMiddleWithoutSearching(monkeypatch):
    b = Bin(5)
    for i in [1, 2, 3]:
        b.add(item(i, size=i))
    monkeypatch.setattr(b.order, "toList", failWith(AssertionError("searched the list")))
    assert b.remove(2).binId == 2
    assert ids(b.getAll()) == [3, 1]
    assert b.get(2) is None and not b.contains(2)
    assert b.get(3).binId == 3 and b.contains(3)
    assert (b.size, b.totalSize) == (2, 4)
    assert b.remove(2) is None
    b.remove(1)
    assert b.oldest().binId == 3
    b.remove(3)
    assert b.isEmpty() and b.oldest() is None and b.totalSize == 0


def testBinNeverUsesAnIdTwice():
    b = Bin(5)
    b.add(item(7))
    b.remove(7)
    assert b.nextId == 8
    b.add(item(3))
    assert b.nextId == 8
    with pytest.raises(ValueError):
        b.add(item(3))
    assert b.size == 1


def testBinLimitMustBePositive():
    with pytest.raises(ValueError):
        Bin(0)


# ---------------- AppState ----------------
def testAppStateAloneTouchesNoDisk(appData, monkeypatch):
    for module, name in [(safeDelete, "loadData"), (safeDelete, "saveData"), (safeDelete, "listBin"),
                         (fileSystem.os, "listdir"), (fileSystem.os, "makedirs"), (storage.os, "replace")]:
        monkeypatch.setattr(module, name, failWith(AssertionError("used the disk")))
    s = AppState()
    assert s.bin.limit == 50 and s.bin.isEmpty()
    assert AppState(binLimit=3).bin.limit == 3
    assert not pathExists(appData)


def testNoCircularImport():
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for module in ["features.safeDelete", "services.appState"]:
        subprocess.run([sys.executable, "-c", "import " + module], cwd=project, check=True)


def testLoadingAnEmptyBinWritesNothing(state, appData):
    assert loadBin(state) == []
    assert getBinItems(state) == []
    assert emptyBin(state) == (0, [])
    assert not pathExists(appData)


def testANewScanKeepsTheBin(state, base):
    first = delete(state, "notes.txt")
    theBin = state.bin
    state.rescan()
    state.scan(base + "/docs")
    assert state.bin is theBin
    assert getBinItems(state) == [first]


# ---------------- delete ----------------
def testDeleteMovesTheFileAndSavesTheRecord(state, base, appData):
    result = delete(state, "docs/report.pdf")
    assert (result.binId, result.name, result.isFolder, result.size) == (1, "report.pdf", False, 7)
    assert result.originalPath == base + "/docs/report.pdf"
    assert result.deletedAt > 1_600_000_000
    assert not pathExists(result.originalPath)
    assert readFile(appData + "/bin/1_report.pdf") == b"in docs"
    checkRecords(appData)
    checkInStep(state)


def testSameNameFromTwoFolders(state, base, appData):
    one = delete(state, "report.pdf")
    two = delete(state, "docs/report.pdf")
    assert binFiles(appData) == ["1_report.pdf", "2_report.pdf"]
    restoreFile(state, one.binId)
    restoreFile(state, two.binId)
    assert readFile(base + "/report.pdf") == b"root"
    assert readFile(base + "/docs/report.pdf") == b"in docs"


def testRestoreTheMiddleItem(state, base):
    for path in ["report.pdf", "notes.txt", "docs/report.pdf"]:
        delete(state, path)
    assert restoreFile(state, 2) == base + "/notes.txt"
    assert ids(getBinItems(state)) == [3, 1]
    assert ids(getBinItems(openState(base))) == [3, 1]
    checkInStep(state)


def testEverythingIsRightAfterDeleteAndRestore(state):
    root = state.explorer.root
    openFile(state, find(state, "notes.txt"))
    openFile(state, find(state, "docs/report.pdf"))
    total, docs = root.size, find(state, "docs").size

    delete(state, "docs/report.pdf")
    assert [n.path() for n in searchByPrefix(state, "report")] == [root.name + "/report.pdf"]
    assert len(searchByType(state, "pdf")) == 2
    assert [n.name for n in getRecentFiles(state)] == ["notes.txt"]
    assert (root.size, find(state, "docs").size) == (total - 7, docs - 7)
    checkInStep(state)

    restoreFile(state, 1)
    assert len(searchByPrefix(state, "report")) == 2
    assert len(searchByType(state, "pdf")) == 3
    assert [n.name for n in getRecentFiles(state)] == ["notes.txt"]
    assert (root.size, find(state, "docs").size) == (total, docs)
    checkInStep(state)


def testDeleteAndRestoreAFolder(state, base, appData):
    openFile(state, find(state, "docs/deep/a.txt"))
    size = find(state, "docs").size
    result = delete(state, "docs")
    assert result.isFolder and result.size == size
    assert getRecentFiles(state) == []
    assert searchByPrefix(state, "old") == [] and len(searchByType(state, "pdf")) == 1
    checkInStep(state)
    assert restoreFile(state, result.binId) == base + "/docs"
    assert readFile(base + "/docs/deep/old.pdf") == b"old one"
    assert len(searchByPrefix(state, "old")) == 1
    checkInStep(state)


def testDeleteTheFolderThatIsOpen(state):
    state.explorer.openFolder("docs")
    state.explorer.openFolder("deep")
    delete(state, "docs")
    assert state.explorer.current is state.explorer.root
    assert not state.explorer.canGoBack() and not state.explorer.canGoForward()


def testDeleteRefusesWhatIsNotInTheTree(state, base, tmp_path, appData):
    old = find(state, "notes.txt")
    root = state.explorer.root
    folder = find(state, "docs")
    inside = find(state, "docs/report.pdf")
    delete(state, "docs")
    for node in [root, folder, inside, None]:
        with pytest.raises(ValueError):
            moveToBin(state, node)
    state.rescan()
    with pytest.raises(ValueError):
        moveToBin(state, old)                        # a node of the tree before the rescan
    with pytest.raises(ValueError):
        moveToBin(AppState(), None)
    assert binFiles(appData) == ["1_docs"]
    assert pathExists(base + "/notes.txt")


def testAFolderThatHoldsTheAppIsNotDeleted(tmp_path, monkeypatch):
    makeFile(tmp_path, "project/a.txt")
    monkeypatch.setattr(fileSystem, "appDataFolder", cleanPath(str(tmp_path / "project" / "appData")))
    s = openState(str(tmp_path))
    with pytest.raises(ValueError):
        moveToBin(s, find(s, "project"))
    assert pathExists(str(tmp_path / "project" / "a.txt"))
    assert s.bin.isEmpty() and find(s, "project") is not None


# ---------------- after a restart ----------------
def testRestart(state, base, appData):
    delete(state, "report.pdf")
    folder = delete(state, "docs")
    again = openState(base)
    assert loadBin(again) == [] and loadBin(again) == []
    assert ids(getBinItems(again)) == [2, 1]
    loaded = again.bin.get(2)
    for field in ["name", "originalPath", "isFolder", "size", "deletedAt"]:
        assert getattr(loaded, field) == getattr(folder, field)
    assert again.bin.totalSize == state.bin.totalSize
    restoreFile(again, 2)
    assert readFile(base + "/docs/report.pdf") == b"in docs"
    checkInStep(again)
    third = openState(base)                          # ID 2 was the highest and is gone
    assert delete(third, "notes.txt").binId == 3


def testADeleteBeforeLoadingKeepsTheSavedItems(state, base, appData):
    delete(state, "report.pdf")
    again = openState(base)
    delete(again, "notes.txt")                       # nobody called loadBin
    assert ids(getBinItems(again)) == [2, 1]
    checkRecords(appData)


def testEveryFunctionLoadsFirst(state, base):
    delete(state, "report.pdf")
    delete(state, "notes.txt")
    assert ids(itemsToRemoveFor(openState(base, binLimit=2), 1)) == [1]
    assert len(formatBin(openState(base))) == 3
    assert restoreFile(openState(base), 2) == base + "/notes.txt"
    assert removeOldest(openState(base)).binId == 1
    again = openState(base)
    delete(again, "notes.txt")
    assert emptyBin(openState(base)) == (5, [])


# ---------------- a full bin ----------------
def testAFullBinChangesNothing(base, appData):
    s = openState(base, binLimit=2)
    delete(s, "report.pdf")
    delete(s, "notes.txt")
    saved = readFile(appData + "/bin.json")
    with pytest.raises(ValueError, match="full"):
        delete(s, "docs")
    assert readFile(appData + "/bin.json") == saved
    assert binFiles(appData) == ["1_report.pdf", "2_notes.txt"]
    assert s.bin.nextId == 3
    checkInStep(s)

    assert ids(itemsToRemoveFor(s, 1)) == [1]
    assert removeOldest(s).name == "report.pdf"
    assert delete(s, "docs").binId == 3
    assert binFiles(appData) == ["2_notes.txt", "3_docs"]
    checkRecords(appData)


def testItemsToRemoveFor(base):
    s = openState(base, binLimit=3)
    delete(s, "report.pdf")
    delete(s, "notes.txt")
    assert itemsToRemoveFor(s, 0) == [] and itemsToRemoveFor(s, 1) == []
    assert ids(itemsToRemoveFor(s, 2)) == [1]
    assert ids(itemsToRemoveFor(s, 3)) == [1, 2]
    with pytest.raises(ValueError):
        itemsToRemoveFor(s, 4)
    assert s.bin.size == 2


def testMoreItemsThanTheLimitAreKept(state, base):
    for path in ["report.pdf", "notes.txt", "docs"]:
        delete(state, path)
    s = openState(base, binLimit=2)
    assert loadBin(s) == []
    assert s.bin.size == 3 and s.bin.isFull()
    assert ids(itemsToRemoveFor(s, 1)) == [1, 2]


# ---------------- errors while deleting ----------------
def testAFailedSaveChangesNothing(state, base, appData, monkeypatch):
    delete(state, "report.pdf")
    with monkeypatch.context() as m:
        m.setattr(storage.os, "replace", failWith(OSError(errno.ENOSPC, "disk full")))
        with pytest.raises(OSError, match="disk full"):
            delete(state, "notes.txt")
    assert ids(getBinItems(state)) == [1]
    assert readFile(base + "/notes.txt") == b"notes"
    checkRecords(appData)
    checkInStep(state)
    delete(state, "notes.txt")                       # and now it works


def testAFailedMoveChangesNothing(state, base, appData, monkeypatch):
    delete(state, "report.pdf")
    with monkeypatch.context() as m:
        m.setattr(fileSystem.os, "rename", failWith(PermissionError(errno.EACCES, "in use")))
        with pytest.raises(PermissionError):
            delete(state, "docs")
    assert ids(getBinItems(state)) == [1]
    checkRecords(appData)
    checkInStep(state)


def testAFailedMoveAndThenAFailedSave(state, base, monkeypatch):
    # The record stays on the disk without a file, and the first error is the one we see
    realSave = safeDelete.saveData
    calls = []

    def saveOnce(fileName, data):
        calls.append(fileName)
        if len(calls) > 1:
            raise OSError("disk full")
        realSave(fileName, data)
    with monkeypatch.context() as m:
        m.setattr(safeDelete, "saveData", saveOnce)
        m.setattr(safeDelete, "movePath", failWith(PermissionError("in use")))
        with pytest.raises(PermissionError, match="in use"):
            delete(state, "notes.txt")
    assert len(calls) == 2 and state.bin.isEmpty()
    again = openState(base)
    assert loadBin(again) == [] and again.bin.isEmpty()
    assert pathExists(base + "/notes.txt")


def testAFileThatIsAlreadyGone(state, base, appData):
    os.remove(base + "/notes.txt")
    with pytest.raises(FileNotFoundError):
        delete(state, "notes.txt")
    assert state.bin.isEmpty() and binFiles(appData) == []


def testAFolderFromAnotherDriveThatStaysKeepsItsRecord(state, base, appData, otherDrive, monkeypatch):
    lockFile(monkeypatch, "a.txt")
    with pytest.raises(OSError, match="could not be fully deleted"):
        delete(state, "docs")
    assert ids(getBinItems(state)) == [1]
    assert readFile(appData + "/bin/1_docs/deep/old.pdf") == b"old one"
    assert find(state, "docs") is not None           # the tree does not change after an error
    checkRecords(appData)


def testDeleteAndRestoreOnAnotherDrive(state, base, appData, otherDrive):
    delete(state, "docs")
    assert restoreFile(state, 1) == base + "/docs"
    assert binFiles(appData) == []
    checkInStep(state)


# ---------------- crashes ----------------
@pytest.mark.parametrize("path,content", [("notes.txt", b"notes"), ("docs", b"in docs")])
@pytest.mark.parametrize("steps", [0, 1, 2])
def testCrashWhileDeleting(state, base, appData, monkeypatch, steps, path, content):
    # The steps: save the record, move the file
    delete(state, "report.pdf")
    with monkeypatch.context() as m:
        done = crashAfter(m, steps)
        with pytest.raises(Crash):
            delete(state, path)
    assert done == ["saveData", "movePath"][:steps]
    inside = "/report.pdf" if path == "docs" else ""
    moved = steps == 2
    assert pathExists(base + "/" + path) is not moved
    assert pathExists(appData + "/bin/2_" + path) is moved

    again = openState(base)
    assert loadBin(again) == []
    assert ids(getBinItems(again)) == ([2, 1] if moved else [1])
    checkRecords(appData)
    if moved:
        restoreFile(again, 2)
    assert readFile(base + "/" + path + inside) == content
    assert again.bin.nextId == (2 if steps == 0 else 3)
    checkInStep(again)


@pytest.mark.parametrize("steps", [0, 1, 2, 3, 4])
def testCrashWhileRestoring(state, base, appData, monkeypatch, steps):
    # The steps: create two folders, move the file, save without the record
    delete(state, "docs/deep/a.txt")
    delete(state, "docs")
    with monkeypatch.context() as m:
        done = crashAfter(m, steps)
        with pytest.raises(Crash):
            restoreFile(state, 1)
    assert done == ["makeFolder", "makeFolder", "movePath", "saveData"][:steps]
    moved = steps >= 3
    target = base + "/docs/deep/a.txt"
    assert pathExists(target) is moved
    assert pathExists(appData + "/bin/1_a.txt") is not moved

    again = openState(base)
    assert loadBin(again) == []
    assert ids(getBinItems(again)) == ([2] if moved else [2, 1])
    checkRecords(appData)
    if not moved:
        assert restoreFile(again, 1) == target
    assert readFile(target) == b"a"
    assert again.bin.nextId == 3
    checkInStep(again)


def testCrashBetweenTheCopyAndTheDeleteOnAnotherDrive(state, base, appData, otherDrive, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(fileSystem, "removeAll", failWith(Crash()))
        with pytest.raises(Crash):
            delete(state, "notes.txt")
    assert readFile(base + "/notes.txt") == b"notes"
    again = openState(base)
    assert loadBin(again) == [] and ids(getBinItems(again)) == [1]
    assert restoreFile(again, 1) == base + "/notes (1).txt"
    assert readFile(base + "/notes.txt") == readFile(base + "/notes (1).txt") == b"notes"


@pytest.mark.parametrize("steps", [1, 2])
def testCrashWhileDeletingForever(state, base, appData, monkeypatch, steps):
    delete(state, "notes.txt")
    delete(state, "report.pdf")
    with monkeypatch.context() as m:
        crashAfter(m, steps)
        with pytest.raises(Crash):
            removeOldest(state)
    again = openState(base)
    assert loadBin(again) == []
    assert ids(getBinItems(again)) == [2]
    checkRecords(appData)


# ---------------- repairs while loading ----------------
def testDamagedJson(state, base, appData):
    for path in ["report.pdf", "notes.txt", "docs"]:
        delete(state, path)
    makeFile(appData, "bin.json", b'{"nextId": 4, "ite')
    again = openState(base)
    messages = loadBin(again)
    assert "damaged" in messages[0] and len(messages) == 4
    assert pathExists(appData + "/bin.json.broken")
    assert ids(getBinItems(again)) == [3, 2, 1]
    folder = again.bin.get(3)
    assert (folder.name, folder.isFolder, folder.size, folder.originalPath) == ("docs", True, 15, "")
    assert again.bin.nextId == 4
    assert loadBin(openState(base)) == []            # the repair was saved


def testFilesWithoutARecordComeBackInTheOrderOfTheirIds(state, appData):
    for i in [10, 9, 2, 100]:
        makeFile(appData, "bin/" + str(i) + "_a_b.txt")
    assert len(loadBin(state)) == 4
    assert ids(getBinItems(state)) == [100, 10, 9, 2]
    assert state.bin.oldest().name == "a_b.txt" and state.bin.nextId == 101


def wrongFields():
    # Every field with every wrong value, without the two pairs that are allowed
    result = []
    for field in ["binId", "name", "originalPath", "isFolder", "size", "deletedAt"]:
        for wrong in ["missing", None, [], -1.5, True, "a/b"]:
            if (field, wrong) not in [("isFolder", True), ("deletedAt", -1.5)]:
                result.append((field, wrong))
    return result


@pytest.mark.parametrize("field,wrong", wrongFields())
def testARecordWithAWrongField(state, base, appData, field, wrong):
    delete(state, "report.pdf")
    delete(state, "notes.txt")
    data = savedBin(appData)
    if wrong == "missing":
        del data["items"][0][field]
    else:
        data["items"][0][field] = wrong
    writeBin(appData, data)
    again = openState(base)
    assert len(loadBin(again)) == 2                  # the record, and the file that came back
    assert ids(getBinItems(again)) == [1, 2]         # the good record is as before
    assert again.bin.get(2).originalPath == base + "/notes.txt"
    assert again.bin.get(1).originalPath == ""
    checkRecords(appData)


@pytest.mark.parametrize("data", [[], 5, "text", {}, {"items": 3}, {"nextId": "x", "items": [None, 7, []]},
                                  {"nextId": True, "items": {}}, {"nextId": -4}])
def testValidJsonWithAWrongForm(state, appData, data):
    makeFile(appData, "bin/4_a.txt")
    writeBin(appData, data)
    assert len(loadBin(state)) >= 2
    assert ids(getBinItems(state)) == [4]
    assert state.bin.nextId == 5


def testARecordWithoutAFileIsDropped(state, base, appData):
    writeBin(appData, {"nextId": 2, "items": [record(8, "gone.txt", base + "/gone.txt")]})
    assert loadBin(state) == []
    assert state.bin.isEmpty() and state.bin.nextId == 9
    assert savedBin(appData) == {"nextId": 9, "items": []}


def testNextIdIsHigherThanEverything(state, base, appData):
    makeFile(appData, "bin/3_a.txt")
    makeFile(appData, "bin/20_")
    writeBin(appData, {"nextId": 1, "items": [record(3, "a.txt", base + "/a.txt")]})
    assert len(loadBin(state)) == 1
    assert state.bin.nextId == 21


def testTwoRecordsWithTheSameId(state, base, appData):
    makeFile(appData, "bin/3_a.txt")
    makeFile(appData, "bin/3_b.txt")
    writeBin(appData, {"nextId": 4, "items": [record(3, "a.txt", base + "/a.txt"),
                                              record(3, "b.txt", base + "/b.txt")]})
    assert len(loadBin(state)) == 2
    assert [i.name for i in getBinItems(state)] == ["a.txt"]
    assert binFiles(appData) == ["3_a.txt", "3_b.txt"]


def testOtherFilesInTheBinAreLeftAlone(state, base, appData):
    names = ["007_a.txt", "5_", "_a.txt", "a.txt", "x1_a.txt"]
    for name in names:
        makeFile(appData, "bin/" + name)
    messages = loadBin(state)
    assert len(messages) == 5
    for name in names:
        assert len([m for m in messages if m.startswith(name + " ")]) == 1
    delete(state, "notes.txt")
    emptyBin(state)
    assert binFiles(appData) == names


@pytest.mark.skipif(not onWindows, reason="junctions exist only on Windows")
def testAShortcutInTheBinIsLeftAlone(state, base, appData):
    os.makedirs(appData + "/bin")
    subprocess.run(["cmd", "/c", "mklink", "/J", os.path.normpath(appData + "/bin/1_link"),
                    os.path.normpath(base)], check=True, capture_output=True)
    assert len(loadBin(state)) == 1
    assert state.bin.isEmpty() and state.bin.nextId == 2


def testALockedBinListStopsTheDelete(state, base, appData, monkeypatch):
    delete(state, "report.pdf")
    again = openState(base)
    with monkeypatch.context() as m:
        m.setattr(safeDelete, "loadData", failWith(PermissionError("in use")))
        with pytest.raises(PermissionError):
            delete(again, "notes.txt")
    assert pathExists(base + "/notes.txt")
    delete(again, "notes.txt")                       # it was not marked as loaded, so it loads now
    assert ids(getBinItems(again)) == [2, 1]


def testARepairThatCannotBeSaved(state, appData, monkeypatch):
    makeFile(appData, "bin/1_a.txt")
    monkeypatch.setattr(safeDelete, "saveData", failWith(OSError("disk full")))
    messages = loadBin(state)
    assert len(messages) == 2 and "disk full" in messages[1]
    assert state.bin.size == 1


# ---------------- restore ----------------
def testRestoreRefusals(state, appData):
    with pytest.raises(ValueError):
        restoreFile(state, 99)
    makeFile(appData, "bin/3_lost.txt")
    again = AppState()
    loadBin(again)
    with pytest.raises(ValueError) as error:
        restoreFile(again, 3)
    assert appData + "/bin/3_lost.txt" in str(error.value)
    assert again.bin.size == 1 and pathExists(appData + "/bin/3_lost.txt")


def testRestoreWhenTheNameIsTaken(state, base):
    delete(state, "notes.txt")
    delete(state, "docs")
    makeFile(base, "notes.txt", b"new")
    makeFile(base, "docs/new.txt", b"new")
    state.rescan()
    assert restoreFile(state, 1) == base + "/notes (1).txt"
    assert restoreFile(state, 2) == base + "/docs (1)"
    assert readFile(base + "/notes.txt") == b"new"
    assert readFile(base + "/notes (1).txt") == b"notes"
    assert os.listdir(base + "/docs") == ["new.txt"]
    checkInStep(state)


def testRestoreWhenTheFolderIsGone(state, base, monkeypatch):
    delete(state, "docs/deep/a.txt")
    delete(state, "docs")
    added = []
    realHook = state.onAdded

    def hook(node):
        added.append(node.name)
        realHook(node)
    monkeypatch.setattr(state, "onAdded", hook)
    assert restoreFile(state, 1) == base + "/docs/deep/a.txt"
    assert added == ["docs"]                         # once, for the top new folder
    checkInStep(state)
    assert restoreFile(state, 2) == base + "/docs (1)"
    checkInStep(state)


def testRestoreIntoAFolderAnotherProgramRemoved(state, base):
    # The folder is gone on the disk but still in our tree: it must not appear twice
    delete(state, "docs/deep/a.txt")
    os.remove(base + "/docs/deep/old.pdf")
    os.rmdir(base + "/docs/deep")
    restoreFile(state, 1)
    names = [child.name for child in find(state, "docs").children]
    assert sorted(names) == ["deep", "report.pdf"]
    assert find(state, "docs/deep/a.txt") is not None


def testRestoreReplacesAnOldNodeWithTheSameName(state, base):
    delete(state, "notes.txt")
    makeFile(base, "notes.txt", b"short life")
    state.rescan()
    os.remove(base + "/notes.txt")                   # the tree still shows it
    assert restoreFile(state, 1) == base + "/notes.txt"
    assert find(state, "notes.txt").size == 5
    checkInStep(state)


def testRestoreWhenAnotherFolderIsOpen(state, base, tmp_path):
    makeFile(tmp_path, "other/b.txt")
    makeFile(tmp_path, "files2/c.txt")               # a similar name is not inside
    delete(state, "docs/report.pdf")
    delete(state, "notes.txt")
    delete(state, "report.pdf")
    for i, folder in [(1, "other"), (2, "files2")]:
        state.scan(str(tmp_path / folder))
        before = describe(state.explorer.root)
        restoreFile(state, i)
        assert describe(state.explorer.root) == before
        checkInStep(state)
    nothingOpen = AppState()
    assert restoreFile(nothingOpen, 3) == base + "/report.pdf"
    assert readFile(base + "/docs/report.pdf") == b"in docs"
    assert readFile(base + "/notes.txt") == b"notes"


def testRestoreWhenAFolderAboveOrBelowIsOpen(state, base, tmp_path):
    delete(state, "docs/deep/a.txt")
    delete(state, "notes.txt")
    state.scan(base + "/docs")
    restoreFile(state, 1)
    checkInStep(state)
    restoreFile(state, 2)
    checkInStep(state)
    delete(state, "deep")
    state.scan(str(tmp_path))
    restoreFile(state, 3)
    checkInStep(state)


@pytest.mark.skipif(not onWindows, reason="only Windows ignores capital letters")
def testRestoreWhenTheFolderWasOpenedInAnotherCase(state, base):
    delete(state, "docs/report.pdf")
    state.scan(base.upper())
    restoreFile(state, 1)
    assert find(state, "docs/report.pdf") is not None
    checkInStep(state)


def testAFailedRestoreChangesNothing(state, base, appData, monkeypatch):
    delete(state, "docs/deep/a.txt")
    delete(state, "docs")
    with monkeypatch.context() as m:
        m.setattr(fileSystem.os, "rename", failWith(PermissionError(errno.EACCES, "in use")))
        with pytest.raises(PermissionError):
            restoreFile(state, 1)
    assert not pathExists(base + "/docs")            # the folders we made are gone again
    assert ids(getBinItems(state)) == [2, 1]
    checkRecords(appData)
    checkInStep(state)
    restoreFile(state, 1)


def testRestoreWhenTheSaveFails(state, base, monkeypatch):
    delete(state, "notes.txt")
    with monkeypatch.context() as m:
        m.setattr(safeDelete, "saveData", failWith(OSError("disk full")))
        with pytest.raises(OSError, match="disk full"):
            restoreFile(state, 1)
    assert readFile(base + "/notes.txt") == b"notes"
    assert state.bin.isEmpty()
    checkInStep(state)
    again = openState(base)
    assert loadBin(again) == [] and again.bin.isEmpty()


def testRestoreToAnotherDriveThatCannotEmptyTheBin(state, base, appData, otherDrive, monkeypatch):
    delete(state, "docs")
    lockFile(monkeypatch, "a.txt")
    with pytest.raises(OSError, match="could not be fully deleted"):
        restoreFile(state, 1)
    assert readFile(base + "/docs/deep/a.txt") == b"a"
    assert ids(getBinItems(state)) == [1]            # a part is still in the bin
    checkRecords(appData)
    checkInStep(state)


def testRestoreAFileThatVanishedFromTheBin(state, base, appData):
    delete(state, "docs/deep/a.txt")
    delete(state, "docs")
    os.remove(appData + "/bin/1_a.txt")
    with pytest.raises(FileNotFoundError):
        restoreFile(state, 1)
    assert not pathExists(base + "/docs")


# ---------------- deleting forever ----------------
def testRemoveOldest(state, appData):
    with pytest.raises(ValueError):
        removeOldest(state)
    delete(state, "docs")
    delete(state, "notes.txt")
    assert removeOldest(state).name == "docs"
    assert binFiles(appData) == ["2_notes.txt"]
    assert state.bin.totalSize == 5
    checkRecords(appData)


def testRemoveOldestThatFailsKeepsTheRecord(state, appData, monkeypatch):
    delete(state, "notes.txt")
    lockFile(monkeypatch, "1_notes.txt")
    with pytest.raises(PermissionError):
        removeOldest(state)
    assert ids(getBinItems(state)) == [1]
    checkRecords(appData)


def testRemoveOldestWhenTheFileIsAlreadyGone(state, appData):
    delete(state, "notes.txt")
    os.remove(appData + "/bin/1_notes.txt")
    assert removeOldest(state).binId == 1            # or a full bin would be stuck
    assert state.bin.isEmpty()


def testEmptyBin(state, base, appData):
    delete(state, "docs")
    delete(state, "notes.txt")
    assert emptyBin(state) == (20, [])
    assert state.bin.isEmpty() and state.bin.totalSize == 0
    assert binFiles(appData) == []
    assert delete(openState(base), "report.pdf").binId == 3


def testEmptyBinWhenOneItemCannotBeDeleted(state, base, appData, monkeypatch):
    for path in ["report.pdf", "notes.txt", "docs"]:
        delete(state, path)
    lockFile(monkeypatch, "2_notes.txt")
    freed, problems = emptyBin(state)
    assert freed == 4 + 15
    assert len(problems) == 1
    assert problems[0][0] == appData + "/bin/2_notes.txt" and "in use" in problems[0][1]
    assert ids(getBinItems(state)) == [2]
    checkRecords(appData)
    assert restoreFile(state, 2) == base + "/notes.txt"


# ---------------- showing ----------------
def testFormatBin(state, base, appData):
    lines = formatBin(state)
    assert len(lines) == 1 and "only when the bin is emptied" in lines[0]
    makeFile(appData, "bin/1_lost.txt")
    again = openState(base)
    delete(again, "docs")
    lines = formatBin(again)
    assert lines[0] == "[folder] " + base + "/docs   15 B"
    assert "lost.txt" in lines[1] and "not known" in lines[1]
    assert "2 of 50 items, 19 B" in lines[2] and "only when the bin is emptied" in lines[2]
