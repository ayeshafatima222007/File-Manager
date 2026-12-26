import errno
import json
import os
import random
import subprocess
import sys
import pytest

from algorithms.treeTraversal import collectNodes
from features import fileActions, safeDelete
from features.fileActions import (Action, ActionGroup, History, canUndo, createFolder, deleteFile, endGroup,
                                  formatHistory, loadHistory, moveFile, recordAction, removeNewFolder,
                                  renameFile, startGroup, undo, viewHistory)
from features.recentFiles import getRecentFiles, openFile
from features.safeDelete import emptyBin, getBinItems, loadBin, removeOldest, restoreFile
from features.search import searchByPrefix, searchByType
from services import fileSystem, storage
from services.appState import AppState
from services.fileSystem import cleanPath, pathExists
from tests.testSafeDelete import (Crash, appData, base, checkInStep, describe, failWith, find, lockFile,
                                  makeFile, onWindows, openState, otherDrive, readFile, state)


# ---------------- helpers ----------------
def diskPaths(folder):
    # Every path under folder, with the content of the files
    result = []
    for place, folders, files in os.walk(folder):
        for name in folders:
            result.append((cleanPath(os.path.join(place, name)), None))
        for name in files:
            path = cleanPath(os.path.join(place, name))
            result.append((path, readFile(path)))
    return sorted(result, key=lambda pair: pair[0])


def treePaths(state):
    return sorted([node.path() for node in collectNodes(state.explorer.root)[1:]])


def snapshot(state):
    return diskPaths(state.explorer.root.name), treePaths(state), describe(state.explorer.root)


def savedHistory(appData):
    with open(appData + "/history.json", encoding="utf-8") as f:
        return json.load(f)["groups"]


def writeHistory(appData, data):
    makeFile(appData, "history.json", json.dumps(data).encode("utf-8"))


def move(state, path, folder, **options):
    target = find(state, folder) if folder != "" else state.explorer.root
    moveFile(state, find(state, path), target, **options)


def rename(state, path, name):
    renameFile(state, find(state, path), name)


def undoClean(state, count=1):
    result = undo(state)
    assert (result.undone, result.problems) == (count, [])
    return result


def reasons(result):
    return [reason for path, reason in result.problems]


def crashAfter(monkeypatch, steps):
    # The program stops when this many changes on the disk are done, in either feature file
    done = []

    def wrap(module, name):
        real = getattr(module, name)

        def step(*args):
            if len(done) == steps:
                raise Crash()
            result = real(*args)
            done.append(name)
            if len(done) == steps:
                raise Crash()
            return result
        monkeypatch.setattr(module, name, step)
    for module in [fileActions, safeDelete]:
        for name in ["saveData", "movePath", "makeFolder", "removeEmptyFolder"]:
            wrap(module, name)
    return done


def lockRename(monkeypatch, name):
    # Moving a file with this name fails, as if another program had it open
    real = os.rename

    def fake(old, new):
        if os.path.basename(old) == name:
            raise PermissionError(errno.EACCES, "in use")
        real(old, new)
    monkeypatch.setattr(fileSystem.os, "rename", fake)


kinds = {
    "move": lambda s: move(s, "notes.txt", "docs"),
    "moveFolder": lambda s: move(s, "docs/deep", ""),
    "rename": lambda s: rename(s, "notes.txt", "other.md"),
    "renameFolder": lambda s: rename(s, "docs", "papers"),
    "delete": lambda s: deleteFile(s, find(s, "docs/report.pdf")),
    "deleteFolder": lambda s: deleteFile(s, find(s, "docs")),
    "createFolder": lambda s: createFolder(s, find(s, "docs"), "new"),
}


# ---------------- History and AppState ----------------
def testHistoryForgetsTheOldest():
    h = History(2)
    for label in ["a", "b", "c"]:
        h.groups.push(ActionGroup(label, 0, []))
        h.forgetOldest()
    assert [g.label for g in h.groups.itemsTopFirst()] == ["c", "b"]
    with pytest.raises(ValueError):
        History(0)


def testAppStateAloneTouchesNoDisk(appData, monkeypatch):
    for module, name in [(fileActions, "loadData"), (fileActions, "saveData"),
                         (fileSystem.os, "listdir"), (fileSystem.os, "makedirs"), (storage.os, "replace")]:
        monkeypatch.setattr(module, name, failWith(AssertionError("used the disk")))
    s = AppState()
    assert s.history.limit == 100 and s.history.groups.isEmpty()
    assert AppState(historyLimit=3).history.limit == 3
    assert not pathExists(appData)


def testNoCircularImport():
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    subprocess.run([sys.executable, "-c", "import features.fileActions"], cwd=project, check=True)


def testReadingAnEmptyHistoryWritesNothing(state, appData):
    assert loadHistory(state) == [] and viewHistory(state) == [] and not canUndo(state)
    assert formatHistory(state) == ["Nothing to undo."]
    with pytest.raises(ValueError, match="nothing to undo"):
        undo(state)
    assert not pathExists(appData)


def testANewScanKeepsTheHistory(state, base):
    rename(state, "notes.txt", "n.txt")
    history = state.history
    state.rescan()
    state.scan(base + "/docs")
    assert state.history is history and canUndo(state)


# ---------------- each kind, there and back ----------------
@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("kind", list(kinds))
def testEachKindAndItsUndo(state, base, kind, restart):
    before = snapshot(state)
    kinds[kind](state)
    assert snapshot(state) != before
    checkInStep(state)
    if restart:
        state = openState(base)
    undoClean(state)
    assert snapshot(state) == before
    checkInStep(state)
    assert not canUndo(state)
    assert not canUndo(openState(base))


@pytest.mark.parametrize("restart", [False, True])
def testSeveralUndosLeadBackToTheStart(state, base, restart):
    steps = [lambda s: createFolder(s, s.explorer.root, "Images"),
             lambda s: move(s, "docs/deep/a.txt", "Images"),
             lambda s: rename(s, "Images/a.txt", "b.txt"),
             lambda s: rename(s, "Images", "Pictures"),
             lambda s: move(s, "report.pdf", "docs", keepBoth=True),
             lambda s: deleteFile(s, find(s, "Pictures/b.txt")),
             lambda s: deleteFile(s, find(s, "docs"))]
    snapshots = []
    for step in steps:
        snapshots.append(snapshot(state))
        step(state)
        checkInStep(state)
    while len(snapshots) > 0:
        if restart:
            state = openState(base)
        undoClean(state)
        assert snapshot(state) == snapshots.pop()
        checkInStep(state)
    assert not canUndo(state)


@pytest.mark.parametrize("restart", [False, True])
def testAGroupIsUndoneWithOneCall(state, base, restart):
    rename(state, "notes.txt", "n.txt")
    before = snapshot(state)
    startGroup(state, "Organize")
    folder = createFolder(state, state.explorer.root, "PDF")
    moveFile(state, find(state, "report.pdf"), folder)
    moveFile(state, find(state, "docs/report.pdf"), folder, keepBoth=True)
    rename(state, "PDF/report (1).pdf", "second.pdf")
    deleteFile(state, find(state, "docs"))
    assert not canUndo(state)
    with pytest.raises(ValueError, match="open"):
        undo(state)
    endGroup(state)
    assert [g.label for g in viewHistory(state)] == ["Organize", "Rename notes.txt to n.txt"]
    assert formatHistory(state) == ["Organize   5 actions", "Rename notes.txt to n.txt   1 action"]
    if restart:
        state = openState(base)
    assert undoClean(state, 5).label == "Organize"
    assert snapshot(state) == before
    checkInStep(state)
    undoClean(state)
    assert pathExists(base + "/notes.txt")


def testGroupRules(state, appData):
    with pytest.raises(ValueError):
        endGroup(state)
    startGroup(state, "one")
    with pytest.raises(ValueError):
        startGroup(state, "two")
    endGroup(state)
    assert viewHistory(state) == [] and not pathExists(appData)
    startGroup(state, "failed")                      # its only action does not work
    with pytest.raises(ValueError):
        rename(state, "notes.txt", "report.pdf")
    endGroup(state)
    assert viewHistory(state) == []


def testACrashInsideAGroupKeepsWhatWasDone(state, base):
    before = snapshot(state)
    startGroup(state, "Organize")
    rename(state, "notes.txt", "n.txt")
    move(state, "report.pdf", "docs/deep")
    again = openState(base)                          # endGroup never came
    undoClean(again, 2)
    assert snapshot(again) == before


def testRecordAction(state, base, appData):
    os.rename(base + "/notes.txt", base + "/n.txt")
    recordAction(state, Action("rename", base + "/notes.txt", base + "/n.txt"))
    assert savedHistory(appData)[0]["actions"] == [
        {"kind": "rename", "oldPath": base + "/notes.txt", "newPath": base + "/n.txt", "binId": 0}]
    for bad in [Action("copy", base, base), Action("move", "a.txt", base), Action("delete", base, "", 0)]:
        with pytest.raises(ValueError):
            recordAction(state, bad)
    undo(state)
    assert pathExists(base + "/notes.txt")


# ---------------- search, recent files, sizes ----------------
def testSearchRecentAndSizesFollowEveryAction(state):
    root = state.explorer.root
    notes = find(state, "notes.txt")
    docs = find(state, "docs")
    openFile(state, notes)
    total, docsSize = root.size, docs.size

    rename(state, "notes.txt", "letter.pdf")
    assert searchByPrefix(state, "notes") == [] and searchByPrefix(state, "letter") == [notes]
    assert notes in searchByType(state, "pdf") and notes not in searchByType(state, "txt")
    assert getRecentFiles(state) == [notes]
    move(state, "letter.pdf", "docs")
    assert (root.size, docs.size) == (total, docsSize + 5)
    assert getRecentFiles(state) == [notes] and find(state, "docs/letter.pdf") is notes
    undoClean(state)
    assert (root.size, docs.size) == (total, docsSize)
    undoClean(state)
    assert find(state, "notes.txt") is notes and getRecentFiles(state) == [notes]
    assert searchByPrefix(state, "notes") == [notes] and searchByPrefix(state, "letter") == []
    assert notes not in searchByType(state, "pdf") and notes in searchByType(state, "txt")

    deleteFile(state, notes)
    assert getRecentFiles(state) == [] and searchByPrefix(state, "notes") == []
    assert root.size == total - 5
    undoClean(state)
    assert len(searchByPrefix(state, "notes")) == 1 and root.size == total
    createFolder(state, root, "notes2")
    assert len(searchByPrefix(state, "notes")) == 2
    undoClean(state)
    assert len(searchByPrefix(state, "notes")) == 1


def testARenamedFolderStaysOpen(state):
    state.explorer.openFolder("docs")
    docs = state.explorer.current
    rename(state, "docs", "papers")
    assert state.explorer.current is docs
    undoClean(state)
    assert state.explorer.current is docs and state.explorer.goBack()


# ---------------- refusals ----------------
def testRenameRefusals(state, base, appData):
    before = snapshot(state)
    old = find(state, "notes.txt")
    for node, name in [(old, ""), (old, "a/b"), (old, "CON"), (old, "notes.txt"), (old, "report.pdf"),
                       (old, "docs"), (state.explorer.root, "x"), (None, "x")]:
        with pytest.raises(ValueError):
            renameFile(state, node, name)
    state.rescan()
    with pytest.raises(ValueError):
        renameFile(state, old, "x")                  # a node of the tree before the scan
    with pytest.raises(ValueError):
        renameFile(AppState(), None, "x")
    assert snapshot(state) == before and not pathExists(appData)


def testMoveRefusals(state, appData):
    before = snapshot(state)
    root, docs, notes = state.explorer.root, find(state, "docs"), find(state, "notes.txt")
    deep, report = find(state, "docs/deep"), find(state, "report.pdf")
    outside = openState(root.name).explorer.root
    for node, folder in [(root, docs), (None, docs), (notes, None), (notes, report), (notes, root),
                         (docs, docs), (docs, deep), (report, docs), (notes, outside), (outside, docs)]:
        with pytest.raises(ValueError):
            moveFile(state, node, folder)
    assert snapshot(state) == before and not pathExists(appData)


def testCreateFolderRefusals(state, base, appData):
    root = state.explorer.root
    for folder, name in [(root, "docs"), (root, "notes.txt"), (root, "a?"), (find(state, "notes.txt"), "x"),
                         (None, "x")]:
        with pytest.raises(ValueError):
            createFolder(state, folder, name)
    assert not pathExists(appData)


def testMakeFolderThatAnotherProgramMadeFirst(state, monkeypatch):
    monkeypatch.setattr(fileActions, "makeFolder", lambda path: False)
    with pytest.raises(ValueError):
        createFolder(state, state.explorer.root, "x")
    assert not canUndo(state) and find(state, "x") is None


def testDeleteRefusals(state, base):
    s = openState(base, binLimit=1)
    for node in [None, s.explorer.root]:
        with pytest.raises(ValueError):
            deleteFile(s, node)
    deleteFile(s, find(s, "notes.txt"))
    with pytest.raises(ValueError, match="full"):
        deleteFile(s, find(s, "docs"))
    assert len(viewHistory(s)) == 1 and len(viewHistory(openState(base))) == 1


def testAFolderThatHoldsTheAppStays(tmp_path, monkeypatch):
    makeFile(tmp_path, "project/a.txt")
    os.mkdir(tmp_path / "other")
    monkeypatch.setattr(fileSystem, "appDataFolder", cleanPath(str(tmp_path / "project" / "appData")))
    s = openState(str(tmp_path))
    with pytest.raises(ValueError, match="app"):
        rename(s, "project", "x")
    with pytest.raises(ValueError, match="app"):
        move(s, "project", "other")


def testKeepBoth(state, base):
    move(state, "report.pdf", "docs", keepBoth=True)
    assert readFile(base + "/docs/report.pdf") == b"in docs"
    assert readFile(base + "/docs/report (1).pdf") == b"root"
    assert len(searchByPrefix(state, "report (1)")) == 1
    checkInStep(state)


@pytest.mark.skipif(not onWindows, reason="only Windows ignores capital letters")
@pytest.mark.parametrize("path,name", [("notes.txt", "NOTES.txt"), ("docs", "Docs")])
@pytest.mark.parametrize("steps", [None, 1, 2])
def testOnlyCapitalLetters(state, base, monkeypatch, path, name, steps):
    before = snapshot(state)
    if steps is None:
        rename(state, path, name)
        assert name in os.listdir(base)
        checkInStep(state)
        undoClean(state)
    else:
        with monkeypatch.context() as m:
            crashAfter(m, steps)
            with pytest.raises(Crash):
                rename(state, path, name)
        state = openState(base)
        undoClean(state, steps - 1)
    assert snapshot(state) == before


def testAnOldNodeWithTheNewNameIsReplaced(state, base):
    os.remove(base + "/report.pdf")                  # the tree still shows it
    rename(state, "notes.txt", "report.pdf")
    checkInStep(state)
    undoClean(state)
    checkInStep(state)


# ---------------- errors before and during the work ----------------
@pytest.mark.parametrize("kind", list(kinds))
def testAFailedSaveChangesNothing(state, base, appData, monkeypatch, kind):
    before = snapshot(state)
    with monkeypatch.context() as m:
        m.setattr(storage.os, "replace", failWith(OSError(errno.ENOSPC, "disk full")))
        with pytest.raises(OSError, match="disk full"):
            kinds[kind](state)
    assert snapshot(state) == before
    assert not canUndo(state) and state.bin.isEmpty()
    kinds[kind](state)                               # and now it works
    undoClean(state)


@pytest.mark.parametrize("kind", list(kinds))
def testFailedWorkLeavesNoEntry(state, base, monkeypatch, kind):
    before = snapshot(state)
    with monkeypatch.context() as m:
        for name in ["rename", "mkdir"]:
            if kind == "createFolder" or name == "rename":
                m.setattr(fileSystem.os, name, failWith(PermissionError(errno.EACCES, "in use")))
        with pytest.raises(PermissionError):
            kinds[kind](state)
    assert snapshot(state) == before
    assert not canUndo(state) and not canUndo(openState(base))


def testFailedWorkDoesNotForgetTheOldest(base, monkeypatch):
    s = AppState(historyLimit=1)
    s.scan(base)
    rename(s, "notes.txt", "n.txt")
    with monkeypatch.context() as m:
        lockRename(m, "report.pdf")
        with pytest.raises(PermissionError):
            rename(s, "report.pdf", "r.pdf")
    assert [g.label for g in viewHistory(openState(base))] == ["Rename notes.txt to n.txt"]
    undoClean(s)


# ---------------- another drive ----------------
def testEveryKindOnAnotherDrive(state, base, otherDrive):
    before = snapshot(state)
    for kind in ["move", "deleteFolder"]:
        kinds[kind](state)
        checkInStep(state)
    undoClean(state)
    undoClean(state)
    assert snapshot(state) == before


def testACopyThatStayedKeepsItsAction(state, base, otherDrive, monkeypatch):
    os.mkdir(base + "/target")
    state.rescan()
    with monkeypatch.context() as m:
        lockFile(m, "a.txt")
        with pytest.raises(OSError, match="could not be fully deleted"):
            move(state, "docs", "target")
    assert readFile(base + "/target/docs/report.pdf") == b"in docs"
    assert len(viewHistory(state)) == 1
    checkInStep(state)
    result = undo(state)                             # a part of the old folder is in the way
    assert result.undone == 1 and "docs (1)" in reasons(result)[0]
    assert readFile(base + "/docs (1)/deep/old.pdf") == b"old one"
    checkInStep(state)


@pytest.mark.parametrize("kind", ["moveFolder", "deleteFolder"])
def testAnUndoThatLeavesAPart(state, base, otherDrive, monkeypatch, kind):
    kinds[kind](state)
    with monkeypatch.context() as m:
        lockFile(m, "a.txt")
        result = undo(state)
    assert result.undone == 1 and "fully deleted" in reasons(result)[0]
    assert readFile(base + "/docs/deep/old.pdf") == b"old one"
    assert not canUndo(state)
    checkInStep(state)


def testAFailedDeleteThatLeftACopyInTheBinKeepsItsAction(state, base, otherDrive, monkeypatch):
    with monkeypatch.context() as m:
        lockFile(m, "a.txt")
        with pytest.raises(OSError, match="fully deleted"):
            deleteFile(state, find(state, "docs"))
    assert canUndo(state)
    assert undo(state).undone == 1
    assert readFile(base + "/docs (1)/deep/old.pdf") == b"old one"


# ---------------- crashes ----------------
@pytest.mark.parametrize("kind", list(kinds))
@pytest.mark.parametrize("steps", [0, 1, 2, 3])
def testCrashDuringAnAction(state, base, monkeypatch, kind, steps):
    rename(state, "report.pdf", "r.pdf")
    before = snapshot(state)
    with monkeypatch.context() as m:
        crashAfter(m, steps)
        try:
            kinds[kind](state)
            assert steps == 3 and "delete" not in kind
        except Crash:
            pass
    again = openState(base)
    assert loadHistory(again) == [] and loadBin(again) == []
    if steps > 0:
        result = undo(again)
        workDone = steps == 3 or (steps == 2 and "delete" not in kind)
        assert result.undone == (1 if workDone else 0)
        if "delete" not in kind or workDone:
            assert result.problems == []
    assert snapshot(again) == before
    checkInStep(again)
    undoClean(again)                                 # the older action is still right
    assert pathExists(base + "/report.pdf")


@pytest.mark.parametrize("kind", list(kinds))
@pytest.mark.parametrize("taken", [False, True])
@pytest.mark.parametrize("steps", [0, 1, 2, 3, 4, 5])
def testCrashDuringUndo(state, base, monkeypatch, kind, steps, taken):
    # Nothing is lost, and the file that took the old name never moves
    files = sorted(content for path, content in diskPaths(base) if content is not None)
    kinds[kind](state)
    oldPath = viewHistory(state)[0].actions[0].oldPath
    if taken and oldPath != "":
        makeFile(os.path.dirname(oldPath), os.path.basename(oldPath), b"mine")
        files = sorted(files + [b"mine"])
    with monkeypatch.context() as m:
        crashAfter(m, steps)
        try:
            undo(state)
        except Crash:
            pass
    again = openState(base)
    if canUndo(again):
        undo(again)
    assert sorted(content for path, content in diskPaths(base) if content is not None) == files
    if taken and oldPath != "":
        assert readFile(oldPath) == b"mine"
    checkInStep(again)


# ---------------- the bin lost it ----------------
@pytest.mark.parametrize("how", ["removeOldest", "emptyBin", "restored", "vanished"])
def testUndoOfADeleteThatLeftTheBin(state, base, appData, how):
    startGroup(state, "Clean")
    rename(state, "report.pdf", "r.pdf")
    deleteFile(state, find(state, "notes.txt"))
    move(state, "docs/deep/a.txt", "")
    endGroup(state)
    if how == "removeOldest":
        removeOldest(state)
    elif how == "emptyBin":
        emptyBin(state)
    elif how == "restored":
        restoreFile(state, 1)
    else:
        os.remove(appData + "/bin/1_notes.txt")
    result = undo(state)
    assert result.undone == 2 and len(result.problems) == 1
    assert result.problems[0][0] == base + "/notes.txt" and "not in the bin" in result.problems[0][1]
    assert pathExists(base + "/report.pdf") and pathExists(base + "/docs/deep/a.txt")
    assert pathExists(base + "/notes.txt") is (how == "restored")
    assert not canUndo(state)
    checkInStep(state)


def testADamagedBinListIsNoProblem(state, base, appData):
    before = snapshot(state)
    deleteFile(state, find(state, "docs/report.pdf"))
    makeFile(appData, "bin.json", b"{")
    again = openState(base)
    assert len(loadBin(again)) == 2 and again.bin.get(1).originalPath == ""
    undoClean(again)
    assert snapshot(again) == before


def testAnIdThatWasUsedAgain(state, base, appData):
    # The same ID and even the same name, but from another folder
    deleteFile(state, find(state, "report.pdf"))
    emptyBin(state)
    os.remove(appData + "/bin.json")
    again = openState(base)
    deleteFile(again, find(again, "docs/report.pdf"))
    group = again.history.groups.pop()               # look only at the older action
    result = undo(again)
    assert result.undone == 0 and "not in the bin" in reasons(result)[0]
    assert [i.binId for i in getBinItems(again)] == [1]
    again.history.groups.push(group)
    undoClean(again)


# ---------------- things that changed before the undo ----------------
@pytest.mark.parametrize("kind", list(kinds))
@pytest.mark.parametrize("where", ["other", "below", "above", "nothing"])
def testUndoWhenAnotherFolderIsOpen(state, base, tmp_path, kind, where):
    before = diskPaths(base)
    kinds[kind](state)
    makeFile(tmp_path, "other/b.txt")
    if where == "nothing":
        state = AppState()
    else:
        below = base + ("/papers" if kind == "renameFolder" else "/docs")
        if kind == "deleteFolder":
            below = str(tmp_path / "other")
        state.scan({"other": str(tmp_path / "other"), "below": below, "above": str(tmp_path)}[where])
    undoClean(state)
    assert diskPaths(base) == before
    if where != "nothing":
        checkInStep(state)


def testTheOpenFolderItselfIsPutBack(state, base):
    createFolder(state, state.explorer.root, "new")
    state.scan(base + "/new")
    result = undo(state)
    assert result.undone == 0 and "open now" in reasons(result)[0]
    state.scan(base)
    undoClean(state)
    rename(state, "docs", "papers")
    state.scan(base + "/papers/deep")
    undoClean(state)
    assert state.explorer.root.name == base + "/docs/deep"
    checkInStep(state)


@pytest.mark.parametrize("kind", ["move", "rename", "moveFolder", "renameFolder", "delete", "deleteFolder"])
def testUndoWhenTheOldNameIsTaken(state, base, kind):
    kinds[kind](state)
    oldPath = viewHistory(state)[0].actions[0].oldPath
    makeFile(os.path.dirname(oldPath), os.path.basename(oldPath), b"new")
    state.rescan()
    result = undo(state)
    assert result.undone == 1 and len(result.problems) == 1
    assert result.problems[0][0] == oldPath and " (1)" in result.problems[0][1]
    assert readFile(oldPath) == b"new"
    checkInStep(state)


def testUndoWhenTheOldFolderIsGone(state, base):
    move(state, "docs/deep/a.txt", "")
    node = find(state, "a.txt")
    openFile(state, node)
    deleteFile(state, find(state, "docs"))
    state.history.groups.pop()                       # only the move is undone
    undoClean(state)
    assert readFile(base + "/docs/deep/a.txt") == b"a"
    assert find(state, "docs/deep/a.txt") is node and getRecentFiles(state) == [node]
    checkInStep(state)


def testUndoOfAMissingFile(state, base):
    startGroup(state, "g")
    rename(state, "report.pdf", "r.pdf")
    rename(state, "notes.txt", "n.txt")
    endGroup(state)
    os.remove(base + "/n.txt")
    result = undo(state)
    assert result.undone == 1 and result.problems[0][0] == base + "/n.txt"
    assert pathExists(base + "/report.pdf") and not canUndo(state)


def testUndoOfSomethingAlreadyBack(state, base):
    rename(state, "notes.txt", "n.txt")
    os.rename(base + "/n.txt", base + "/notes.txt")
    undoClean(state, 0)
    assert readFile(base + "/notes.txt") == b"notes" and not canUndo(state)


def testANewFolderThatIsNotEmptyStays(state, base):
    createFolder(state, state.explorer.root, "new")
    makeFile(base, "new/mine.txt")
    result = undo(state)
    assert result.undone == 0 and "not an empty folder" in reasons(result)[0]
    assert pathExists(base + "/new/mine.txt") and not canUndo(state)
    createFolder(state, state.explorer.root, "gone")
    os.rmdir(base + "/gone")
    undoClean(state, 0)


@pytest.mark.parametrize("restart", [False, True])
def testALockedFileStaysInItsGroup(state, base, monkeypatch, restart):
    before = snapshot(state)
    startGroup(state, "Organize")
    createFolder(state, state.explorer.root, "all")
    move(state, "notes.txt", "all")
    move(state, "report.pdf", "all")
    rename(state, "all/notes.txt", "n.txt")
    endGroup(state)
    with monkeypatch.context() as m:
        lockRename(m, "n.txt")
        result = undo(state)
    # the rename failed, so the older move of the same file and its folder must wait
    assert result.undone == 1 and len(result.problems) == 3
    assert "in use" in reasons(result)[0] and "wait" in reasons(result)[1]
    assert pathExists(base + "/report.pdf") and pathExists(base + "/all/n.txt")
    assert [a.kind for a in viewHistory(state)[0].actions] == ["createFolder", "move", "rename"]
    checkInStep(state)
    if restart:
        state = openState(base)
    undoClean(state, 3)
    assert snapshot(state) == before and not canUndo(state)


def testALockedDeletedFile(state, base, monkeypatch):
    deleteFile(state, find(state, "docs/deep/a.txt"))
    deleteFile(state, find(state, "docs"))
    state.history.groups.pop()
    with monkeypatch.context() as m:
        lockRename(m, "1_a.txt")
        assert undo(state).undone == 0
    assert canUndo(state) and not pathExists(base + "/docs")
    undoClean(state)
    checkInStep(state)


def testUndoWhenTheHistoryCannotBeSaved(state, base, monkeypatch):
    rename(state, "notes.txt", "n.txt")
    with monkeypatch.context() as m:
        m.setattr(fileActions, "saveData", failWith(OSError("disk full")))
        result = undo(state)
    assert result.undone == 1 and "disk full" in reasons(result)[0]
    undoClean(openState(base), 0)                    # the saved action is skipped
    assert pathExists(base + "/notes.txt")


# ---------------- older paths ----------------
@pytest.mark.parametrize("restart", [False, True])
def testTheOtherFileNeverMoves(state, base, restart):
    move(state, "docs/deep/a.txt", "")
    rename(state, "a.txt", "b.txt")
    makeFile(base, "a.txt", b"other")
    state.rescan()
    assert undo(state).undone == 1
    assert readFile(base + "/a (1).txt") == b"a"
    if restart:
        state = openState(base)
    undoClean(state)
    assert readFile(base + "/docs/deep/a.txt") == b"a"
    assert readFile(base + "/a.txt") == b"other"
    checkInStep(state)


def testOlderPathsInsideAFolder(state, base):
    # The folder comes back as "docs (1)", and everything older inside it goes there
    deleteFile(state, find(state, "docs/report.pdf"))
    move(state, "notes.txt", "docs")
    rename(state, "docs/deep/a.txt", "b.txt")
    deleteFile(state, find(state, "docs"))
    makeFile(base, "docs/notes.txt", b"other")
    makeFile(base, "docs/deep/b.txt", b"other")
    state = openState(base)
    assert undo(state).undone == 1
    for i in range(3):
        state = openState(base)
        undoClean(state)
        checkInStep(state)
    assert readFile(base + "/docs (1)/deep/a.txt") == b"a"
    assert readFile(base + "/docs (1)/report.pdf") == b"in docs"
    assert readFile(base + "/notes.txt") == b"notes"
    assert sorted(os.listdir(base + "/docs")) == ["deep", "notes.txt"]


def testOlderPathsWhenTheFolderAroundItWasRenamed(state, base):
    # In the oldest action the file is called docs/notes.txt, not papers/notes.txt
    move(state, "notes.txt", "docs")
    rename(state, "docs", "papers")
    rename(state, "papers/notes.txt", "n.txt")
    makeFile(base, "papers/notes.txt", b"other")
    state.rescan()
    assert len(undo(state).problems) == 1
    undoClean(state)
    undoClean(state)
    assert readFile(base + "/notes.txt") == b"notes"
    assert readFile(base + "/docs/notes.txt") == b"other"


def testAnotherFileThatHadTheNameBefore(state, base):
    # notes.txt was the name of two files. Only the actions of the second one are corrected
    rename(state, "notes.txt", "first.txt")
    rename(state, "docs/deep/a.txt", "notes.txt")
    move(state, "docs/deep/notes.txt", "")
    rename(state, "notes.txt", "second.txt")
    makeFile(base, "notes.txt", b"other")
    assert len(undo(state).problems) == 1
    undoClean(state)
    undoClean(state)
    os.remove(base + "/notes.txt")
    undoClean(state)
    assert readFile(base + "/notes.txt") == b"notes"
    assert readFile(base + "/docs/deep/a.txt") == b"a"


def testAFailedUndoDoesNotChangeOlderPaths(state, base, appData, monkeypatch):
    move(state, "docs/deep/a.txt", "")
    rename(state, "a.txt", "b.txt")
    makeFile(base, "a.txt", b"other")
    saved = savedHistory(appData)
    with monkeypatch.context() as m:
        lockRename(m, "b.txt")
        assert undo(state).undone == 0
    assert savedHistory(appData) == saved
    os.remove(base + "/a.txt")
    undoClean(state)
    undoClean(state)
    assert readFile(base + "/docs/deep/a.txt") == b"a"


# ---------------- the saved file ----------------
def testTheHistoryLimit(base, appData):
    s = AppState(historyLimit=2)
    s.scan(base)
    for name in ["1.txt", "2.txt", "3.txt"]:
        renameFile(s, find(s, "docs/deep").children[0], name)
        assert len(savedHistory(appData)) == len(viewHistory(s)) <= 2
    undoClean(s)
    undoClean(s)
    with pytest.raises(ValueError):
        undo(s)
    for name in ["4.txt", "5.txt"]:
        renameFile(s, find(s, "docs/deep").children[0], name)
    small = AppState(historyLimit=1)
    assert loadHistory(small) == [] and "5.txt" in viewHistory(small)[0].label


def testAnActionBeforeLoadingKeepsTheSavedHistory(state, base):
    rename(state, "notes.txt", "n.txt")
    again = openState(base)
    rename(again, "report.pdf", "r.pdf")
    assert len(viewHistory(openState(base))) == 2


def testDamagedJson(state, base, appData):
    rename(state, "notes.txt", "n.txt")
    makeFile(appData, "history.json", b'{"groups": [')
    again = openState(base)
    assert "damaged" in loadHistory(again)[0] and loadHistory(again) == []
    assert pathExists(appData + "/history.json.broken") and not canUndo(again)
    assert loadHistory(openState(base)) == []


@pytest.mark.parametrize("data", [[], 5, "text", {}, {"groups": 3}, None])
def testValidJsonWithAWrongForm(state, appData, data):
    writeHistory(appData, data)
    assert len(loadHistory(state)) == (0 if data is None else 1)
    assert not canUndo(state)


def wrongChanges():
    result = []
    for field in ["label", "time", "actions"]:
        for wrong in ["missing", None, [], True, {}]:
            result.append((field, wrong))
    for field in ["kind", "oldPath", "newPath", "binId"]:
        for wrong in ["missing", None, [], True, -1, "a/b", "C:/a/../b", "C:/a\0b", 4]:
            result.append((field, wrong))
    return result


@pytest.mark.parametrize("field,wrong", wrongChanges())
def testOnlyTheDamagedGroupIsSkipped(state, base, appData, field, wrong):
    for path, name in [("notes.txt", "n.txt"), ("report.pdf", "r.pdf"), ("docs", "d")]:
        rename(state, path, name)
    groups = savedHistory(appData)
    record = groups[1] if field in groups[1] else groups[1]["actions"][0]
    if wrong == "missing":
        del record[field]
    else:
        record[field] = wrong
    writeHistory(appData, {"groups": groups})
    again = openState(base)
    assert len(loadHistory(again)) == 1
    assert [g.label for g in viewHistory(again)] == ["Rename docs to d", "Rename notes.txt to n.txt"]
    assert loadHistory(openState(base)) == []        # the repair was saved
    undoClean(again)
    undoClean(again)


def testALockedHistoryStopsTheAction(state, base, monkeypatch):
    rename(state, "notes.txt", "n.txt")
    again = openState(base)
    with monkeypatch.context() as m:
        m.setattr(fileActions, "loadData", failWith(PermissionError("in use")))
        with pytest.raises(PermissionError):
            rename(again, "report.pdf", "r.pdf")
    assert pathExists(base + "/report.pdf")
    rename(again, "report.pdf", "r.pdf")
    assert len(viewHistory(again)) == 2


# ---------------- many random actions ----------------
def randomAction(state, rng):
    nodes = collectNodes(state.explorer.root)
    folders = [n for n in nodes if n.isFolder]
    kind = rng.choice(["move", "move", "rename", "rename", "delete", "createFolder"])
    name = rng.choice(["a.txt", "b.txt", "x", "y", "report.pdf"])
    try:
        if kind == "move":
            moveFile(state, rng.choice(nodes), rng.choice(folders), keepBoth=rng.random() < 0.7)
        elif kind == "rename":
            renameFile(state, rng.choice(nodes), name)
        elif kind == "delete":
            deleteFile(state, rng.choice(nodes))
        else:
            createFolder(state, rng.choice(folders), name)
    except ValueError:
        pass                                         # not possible right now


@pytest.mark.parametrize("seed", range(12))
def testRandomActionsLeadBackToTheStart(state, base, seed):
    rng = random.Random(seed)
    before = snapshot(state)
    for i in range(25):
        if rng.random() < 0.2:
            state = openState(base)
        randomAction(state, rng)
    checkInStep(state)
    while canUndo(state):
        undoClean(state)
        if rng.random() < 0.2:
            state = openState(base)
    assert snapshot(state) == before
    checkInStep(state)


@pytest.mark.parametrize("seed", range(12))
def testRandomActionsNeverLoseAFile(state, base, seed):
    # Another program often takes an old name before the undo. No file is lost or overwritten
    rng = random.Random(100 + seed)
    for i in range(15):
        randomAction(state, rng)
    mine = [b"root", b"notes", b"in docs", b"old one", b"a"]
    others = []
    while canUndo(state):
        action = viewHistory(state)[0].actions[0]
        if action.oldPath != "" and not pathExists(action.oldPath) and rng.random() < 0.5:
            if os.path.isdir(os.path.dirname(action.oldPath)):
                content = b"other " + str(len(others)).encode()
                makeFile(os.path.dirname(action.oldPath), os.path.basename(action.oldPath), content)
                others.append(content)
                state.rescan()
        result = undo(state)
        if result.undone == 0:                       # only a new folder that is in use may stay
            assert action.kind == "createFolder" and "not an empty folder" in reasons(result)[0]
        checkInStep(state)
    contents = [content for path, content in diskPaths(base) if content is not None]
    assert sorted(contents) == sorted(mine + others)


# ---------------- moveFile with a new name, and removeNewFolder ----------------
@pytest.mark.parametrize("restart", [False, True])
def testMoveWithANewName(state, base, restart):
    before = snapshot(state)
    node = find(state, "report.pdf")
    move(state, "report.pdf", "docs", newName="second.txt")
    assert find(state, "docs/second.txt") is node and readFile(base + "/docs/second.txt") == b"root"
    assert node in searchByType(state, "txt") and searchByPrefix(state, "second") == [node]
    checkInStep(state)
    if restart:
        state = openState(base)
    undoClean(state)
    assert snapshot(state) == before
    checkInStep(state)


def testMoveWithTheSameNameAsNewName(state, base):
    move(state, "notes.txt", "docs", newName="notes.txt")
    assert readFile(base + "/docs/notes.txt") == b"notes"


def testMoveWithANewNameRefusals(state, appData):
    before = snapshot(state)
    for name in ["", "a/b", "CON", "a.", "report.pdf", "deep"]:
        with pytest.raises(ValueError):
            move(state, "notes.txt", "docs", newName=name)
    with pytest.raises(ValueError, match="together"):
        move(state, "notes.txt", "docs", keepBoth=True, newName="free.txt")
    with pytest.raises(ValueError, match="already in this folder"):
        move(state, "notes.txt", "", newName="free.txt")
    assert snapshot(state) == before and not pathExists(appData)


def testRemoveNewFolder(state, base):
    rename(state, "notes.txt", "n.txt")
    before = snapshot(state)
    folder = createFolder(state, state.explorer.root, "Images")
    assert removeNewFolder(state, folder)
    assert snapshot(state) == before
    checkInStep(state)
    assert [g.label for g in viewHistory(state)] == ["Rename notes.txt to n.txt"]
    assert len(viewHistory(openState(base))) == 1


def testRemoveNewFolderOnlyWhenItIsNewAndEmpty(state, base):
    assert not removeNewFolder(state, find(state, "docs"))       # no history at all
    folder = createFolder(state, state.explorer.root, "Images")
    makeFile(base, "Images/other.txt")
    assert not removeNewFolder(state, folder)                    # another program used it
    os.remove(base + "/Images/other.txt")
    rename(state, "notes.txt", "n.txt")
    assert not removeNewFolder(state, folder)                    # it is not the newest action
    assert find(state, "Images") is folder and pathExists(base + "/Images")
    assert len(viewHistory(state)) == 2


def testRemoveNewFolderThatCannotBeRemoved(state, monkeypatch):
    folder = createFolder(state, state.explorer.root, "Images")
    monkeypatch.setattr(fileSystem.os, "rmdir", failWith(PermissionError(errno.EACCES, "in use")))
    assert not removeNewFolder(state, folder)
    assert find(state, "Images") is folder and canUndo(state)
