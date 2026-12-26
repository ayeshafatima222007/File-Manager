import os
import shutil
import time
import pytest

from features import dependencyCheck, organizer
from features.fileActions import canUndo, createFolder, endGroup, renameFile, startGroup, undo, viewHistory
from features.organizer import (PlannedMove, SortResult, compareSortPerformance, folderForDate, folderForType,
                                formatPreview, formatSortResults, makeNumbers, makeRules, organizeByDate,
                                organizeByType, previewOrganize)
from features.search import searchByPrefix, searchByType
from services import fileSystem
from services.appState import AppState
from services.fileSystem import cleanPath, pathExists
from tests.testFileActions import lockRename, snapshot, undoClean
from tests.testSafeDelete import appData, checkInStep, failWith, find, makeFile, onWindows, openState, readFile


class FakeClock:
    # Each sort asks for the time twice: before and after. steps holds how long each sort takes
    def __init__(self, steps):
        self.steps = steps
        self.now = 100.0
        self.calls = 0

    def read(self):
        if self.calls % 2 == 1:
            self.now += self.steps[self.calls // 2]
        self.calls += 1
        return self.now


def useClock(monkeypatch, steps):
    clock = FakeClock(steps)
    monkeypatch.setattr(organizer, "preciseTime", clock.read)
    return clock


# ---------------- makeNumbers ----------------
def testRandomNumbersAreTheSameEveryTime():
    numbers = makeNumbers(500, "random")
    assert numbers == makeNumbers(500, "random")
    assert len(numbers) == 500
    assert numbers != sorted(numbers)
    assert len(set(numbers)) > 490


def testNumbersLookLikeFileSizes():
    for number in makeNumbers(2000, "random"):
        assert type(number) is int
        assert 0 <= number < 2 ** 25


def testSortedAndReversedHoldTheSameNumbers():
    numbers = makeNumbers(300, "random")
    assert makeNumbers(300, "sorted") == sorted(numbers)
    assert makeNumbers(300, "reversed") == sorted(numbers, reverse=True)


@pytest.mark.parametrize("order", ["random", "sorted", "reversed"])
def testNoNumbersAndOneNumber(order):
    assert makeNumbers(0, order) == []
    assert len(makeNumbers(1, order)) == 1


@pytest.mark.parametrize("order", ["", "Random", "backwards", None])
def testUnknownOrderRaises(order):
    with pytest.raises(ValueError):
        makeNumbers(5, order)


# ---------------- compareSortPerformance ----------------
def testFastestFirst(monkeypatch):
    # in the order of allSorts: merge, radix, quick, insertion, bubble, selection
    clock = useClock(monkeypatch, [3.0, 1.0, 2.0, 5.0, 6.0, 4.0])
    results = compareSortPerformance(makeNumbers(50, "random"))
    assert [r.name for r in results] == ["Radix sort", "Quick sort", "Merge sort",
                                         "Selection sort", "Insertion sort", "Bubble sort"]
    assert [r.seconds for r in results] == [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    assert clock.calls == 12


def testEqualTimesKeepTheOrderOfTheSorts(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    results = compareSortPerformance([3, 1, 2])
    assert [r.name for r in results] == [name for name, sort, complexity in organizer.allSorts]


@pytest.mark.parametrize("order", ["random", "sorted", "reversed"])
def testAllSixSortsGiveTheSameOrder(monkeypatch, order):
    useClock(monkeypatch, [1.0] * 6)
    results = compareSortPerformance(makeNumbers(200, order))
    assert len(results) == 6
    for result in results:
        assert result.sameOrder is True
        assert result.complexity.startswith("O(")


def testAWrongSortIsFound(monkeypatch):
    def brokenSort(items, key):
        return list(items)

    useClock(monkeypatch, [2.0, 1.0])
    monkeypatch.setattr(organizer, "allSorts", [organizer.allSorts[0], ("Broken sort", brokenSort, "O(n)")])
    results = compareSortPerformance([3, 1, 2])
    assert [(r.name, r.sameOrder) for r in results] == [("Broken sort", False), ("Merge sort", True)]


def testNumbersAreNotChanged(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    numbers = [3, 1, 2]
    compareSortPerformance(numbers)
    assert numbers == [3, 1, 2]


def testEmptyListCanBeCompared(monkeypatch):
    useClock(monkeypatch, [1.0] * 6)
    assert len(compareSortPerformance([])) == 6


def testTooManyNumbersRaise(monkeypatch):
    # sorts that do nothing, because here we only test the limit
    useClock(monkeypatch, [1.0])
    monkeypatch.setattr(organizer, "allSorts", [("Quick test", lambda items, key: [], "O(1)")])
    assert len(compareSortPerformance([1] * 5000)) == 1
    with pytest.raises(ValueError):
        compareSortPerformance([1] * 5001)


def testRealClockNeverGoesBack():
    from services.fileSystem import preciseTime
    first = preciseTime()
    assert preciseTime() >= first


# ---------------- formatSortResults ----------------
def testFormatShowsMilliseconds():
    results = [SortResult("Radix sort", 0.0015, "O(d * n)", True),
               SortResult("Bubble sort", 0.25, "O(n^2)", False)]
    assert formatSortResults(results) == ["Radix sort   1.50 ms   O(d * n)   same order",
                                          "Bubble sort   250.00 ms   O(n^2)   DIFFERENT ORDER"]


def testFormatWithoutResults():
    assert formatSortResults([]) == ["Nothing to compare."]


# ================ auto-organize ================
organizers = {"type": organizeByType, "date": organizeByDate}


def dateIn(year, month, day=15, hour=12):
    return time.mktime((year, month, day, hour, 0, 0, 0, 0, -1))


def makeDated(root, name, date, content=b"data"):
    path = makeFile(root, name, content)
    os.utime(path, (date, date))
    return path


@pytest.fixture
def downloads(tmp_path):
    # A folder with a clash, other capital letters, special files and a subfolder
    folder = cleanPath(str(tmp_path / "files" / "Downloads"))
    makeDated(folder, "report.pdf", dateIn(2026, 3), b"new report")
    makeDated(folder, "report (1).pdf", dateIn(2026, 5), b"really called (1)")
    makeDated(folder, "Zebra.JPG", dateIn(2026, 3, 20), b"zebra")
    makeDated(folder, "apple.png", dateIn(2025, 12), b"apple")
    makeDated(folder, "main.py", dateIn(2026, 5, 20), b"code")
    makeDated(folder, "README", dateIn(2024, 1), b"no extension")
    makeDated(folder, "data.xyz", dateIn(2024, 1, 20), b"unknown type")
    makeDated(folder, ".hidden", dateIn(2024, 1), b"dot")
    makeDated(folder, "Desktop.INI", dateIn(2024, 1), b"windows")
    makeDated(folder, "documents/REPORT.pdf", dateIn(2020, 1), b"old report")
    makeDated(folder, "project/photo.jpg", dateIn(2026, 3), b"part of a project")
    makeDated(folder, "2026-03/ZEBRA.jpg", dateIn(2020, 1), b"old zebra")
    return folder


@pytest.fixture
def opened(downloads):
    return openState(downloads)


def small(tmp_path, *names):
    # A folder with these files, each with its own name as content, and its state
    folder = cleanPath(str(tmp_path / "small"))
    os.makedirs(folder, exist_ok=True)
    for name in names:
        makeFile(folder, name, name.encode("utf-8"))
    return folder, openState(folder)


def preview(state, mode="type", path=""):
    return previewOrganize(state, find(state, path) if path != "" else state.explorer.root, mode)


def plan(p):
    return [(m.node.name, m.folderName, m.newName, m.isRenamed) for m in p.moves]


def historyData(appData):
    path = appData + "/history.json"
    return readFile(path) if pathExists(path) else None


def filesOnDisk(folder):
    # path inside folder -> content
    result = {}
    for place, folders, files in os.walk(folder):
        for name in files:
            path = cleanPath(os.path.join(place, name))
            result[path[len(folder) + 1:]] = readFile(path)
    return result


# ---------------- the rules ----------------
@pytest.mark.parametrize("name, folder", [
    ("a.jpg", "Images"), ("A.JPG", "Images"), ("a.mp4", "Videos"), ("a.mp3", "Music"), ("a.pdf", "Documents"),
    ("a.md", "Documents"), ("a.docx", "Documents"), ("a.zip", "Archives"), ("a.tar.gz", "Archives"),
    ("a.exe", "Programs"), ("a.py", "Code"), ("a.html", "Code"), ("a.css", "Code"), ("a.js", "Code"),
    ("a.xyz", "Other"), ("README", "Other"), (".jpg", "Other"), ("jpg", "Other")])
def testFolderForType(name, folder):
    assert folderForType(makeRules(), name) == folder


def testEveryExtensionHasOneRule():
    extensions = [e for name, group in organizer.typeRules for e in group]
    assert len(set(extensions)) == len(extensions) == len(makeRules())
    for extension in extensions:
        assert extension.startswith(".") and extension == extension.lower()


def testFolderForDate(opened, monkeypatch):
    assert folderForDate(find(opened, "report.pdf")) == "2026-03"
    monkeypatch.setattr(organizer, "monthOf", lambda modified: "")
    assert folderForDate(find(opened, "report.pdf")) == "Unknown date"


# ---------------- the preview ----------------
def testPreviewByType(opened):
    p = preview(opened)
    assert plan(p) == [
        ("main.py", "Code", "main.py", False),
        ("report (1).pdf", "documents", "report (1).pdf", False),
        ("report.pdf", "documents", "report (2).pdf", True),
        ("apple.png", "Images", "apple.png", False),
        ("Zebra.JPG", "Images", "Zebra.JPG", False),
        ("data.xyz", "Other", "data.xyz", False),
        ("README", "Other", "README", False)]
    assert p.newFolders == ["Code", "Images", "Other"]
    assert p.leftOut == [".hidden", "Desktop.INI"]
    assert p.folder is opened.explorer.root and p.mode == "type"
    assert [m.warning for m in p.moves] == [""] * 7


def testPreviewByDate(opened):
    p = preview(opened, "date")
    assert plan(p) == [
        ("README", "2024-01", "README", False),
        ("data.xyz", "2024-01", "data.xyz", False),
        ("apple.png", "2025-12", "apple.png", False),
        ("report.pdf", "2026-03", "report.pdf", False),
        ("Zebra.JPG", "2026-03", "Zebra (1).JPG", True),
        ("report (1).pdf", "2026-05", "report (1).pdf", False),
        ("main.py", "2026-05", "main.py", False)]
    assert p.newFolders == ["2024-01", "2025-12", "2026-05"]
    assert p.leftOut == [".hidden", "Desktop.INI"]


@pytest.mark.parametrize("mode", ["type", "date"])
def testPreviewChangesNothing(opened, appData, mode):
    renameFile(opened, find(opened, "main.py"), "start.py")
    before, history = snapshot(opened), historyData(appData)
    order = [n.name for n in opened.explorer.root.children]
    formatPreview(preview(opened, mode))
    assert snapshot(opened) == before and historyData(appData) == history
    assert [n.name for n in opened.explorer.root.children] == order
    assert len(viewHistory(opened)) == 1
    checkInStep(opened)


def testPreviewDoesNotEvenLoadTheHistory(opened, appData):
    preview(opened)
    assert not opened.history.loaded and not pathExists(appData)


def testPreviewRefusals(opened, downloads):
    root = opened.explorer.root
    for mode in ["", "Type", "size", None]:
        with pytest.raises(ValueError, match="unknown way"):
            previewOrganize(opened, root, mode)
    with pytest.raises(ValueError, match="not a folder"):
        preview(opened, "type", "report.pdf")
    for folder in [None, openState(downloads).explorer.root]:
        with pytest.raises(ValueError, match="open now"):
            previewOrganize(opened, folder, "type")
    with pytest.raises(ValueError):
        previewOrganize(AppState(), None, "type")
    shutil.rmtree(downloads + "/project")
    with pytest.raises(ValueError, match="does not exist"):
        preview(opened, "type", "project")


def testFilesThatStay(tmp_path):
    folder, state = small(tmp_path, ".gitignore", ".env.txt", "DESKTOP.ini", "thumbs.DB", "my desktop.ini", "a.txt")
    p = preview(state)
    assert p.leftOut == [".env.txt", ".gitignore", "DESKTOP.ini", "thumbs.DB"]
    assert [m.node.name for m in p.moves] == ["a.txt", "my desktop.ini"]


def testANameThatCannotBeMovedStays(tmp_path):
    # Windows allows this control character on the disk, but nameProblem does not
    folder, state = small(tmp_path, "a.txt", "b\u0085.txt")
    p = preview(state)
    assert p.leftOut == ["b\u0085.txt"]
    assert organizeByType(state, p).problems == []


# ---------------- names that clash ----------------
def testClashWithOtherCapitalLetters(tmp_path):
    folder, state = small(tmp_path, "A.TXT", "Documents/a.txt", "Documents/A (1).txt")
    p = preview(state)
    assert plan(p) == [("A.TXT", "Documents", "A (2).TXT", True)]
    organizeByType(state, p)
    assert filesOnDisk(folder) == {"Documents/a.txt": b"Documents/a.txt", "Documents/A (1).txt": b"Documents/A (1).txt",
                                   "Documents/A (2).TXT": b"A.TXT"}


def testAPlannedNameIsTakenToo(tmp_path):
    # By date report.pdf comes first and takes the name of the real report (1).pdf
    folder = cleanPath(str(tmp_path / "small"))
    makeDated(folder, "report.pdf", dateIn(2026, 3, 1), b"first")
    makeDated(folder, "report (1).pdf", dateIn(2026, 3, 2), b"second")
    makeDated(folder, "2026-03/report.pdf", dateIn(2026, 3), b"was there")
    state = openState(folder)
    p = preview(state, "date")
    assert [m.newName for m in p.moves] == ["report (1).pdf", "report (1) (1).pdf"]
    result = organizeByDate(state, p)
    assert (result.moved, result.problems) == (2, [])
    assert filesOnDisk(folder) == {"2026-03/report.pdf": b"was there", "2026-03/report (1).pdf": b"first",
                                   "2026-03/report (1) (1).pdf": b"second"}


def testAFolderInTheTargetTakesTheNameToo(tmp_path):
    folder, state = small(tmp_path, "a.txt", "Documents/a.txt/inside.md")
    assert plan(preview(state)) == [("a.txt", "Documents", "a (1).txt", True)]


def testAFileUnknownToTheTreeIsSeenInTheTarget(tmp_path):
    folder, state = small(tmp_path, "a.txt", "Documents/b.txt")
    makeFile(folder, "Documents/a.txt")
    assert preview(state).moves[0].newName == "a (1).txt"


def testAVeryLongNameStaysAllowed():
    taken = organizer.namesMap(["x" * 251 + ".txt"])
    name = organizer.freeName(taken, "x" * 251 + ".txt", ".txt")
    assert name == "x" * 247 + " (1).txt" and len(name) == 255


def testExistingFolderWithOtherCapitalLettersIsUsed(tmp_path):
    folder, state = small(tmp_path, "a.jpg", "IMAGES/b.jpg")
    p = preview(state)
    assert p.newFolders == [] and p.moves[0].folderName == "IMAGES"
    organizeByType(state, p)
    assert os.listdir(folder) == ["IMAGES"]
    checkInStep(state)


@pytest.mark.parametrize("name", ["Images", "images"])
def testAFileWithTheNameOfTheFolder(tmp_path, name):
    folder, state = small(tmp_path, name, "a.jpg", "images (1).txt", "Images (1)/x.txt")
    before = snapshot(state)
    p = preview(state)
    assert p.newFolders == ["Documents", "Images (2)", "Other"]
    assert organizeByType(state, p).problems == []
    assert readFile(folder + "/Images (2)/a.jpg") == b"a.jpg" and readFile(folder + "/Other/" + name) != b""
    undoClean(state, 6)
    assert snapshot(state) == before


def testAFileCalledOther(tmp_path):
    folder, state = small(tmp_path, "Other")
    organizeByType(state, preview(state))
    assert filesOnDisk(folder) == {"Other (1)/Other": b"Other"}


def testATargetFolderTheTreeDoesNotKnow(tmp_path):
    folder, state = small(tmp_path, "a.jpg")
    os.mkdir(folder + "/Images")
    with pytest.raises(ValueError, match="Scan again"):
        preview(state)
    state.rescan()
    assert preview(state).newFolders == []


def testATargetFolderThatIsGone(tmp_path):
    folder, state = small(tmp_path, "a.jpg", "Images/b.jpg")
    shutil.rmtree(folder + "/Images")
    p = preview(state)
    assert p.newFolders == ["Images"]
    assert organizeByType(state, p).problems == []
    checkInStep(state)


# ---------------- doing it ----------------
@pytest.mark.parametrize("mode", ["type", "date"])
def testResultIsExactlyThePreview(opened, downloads, mode):
    files = filesOnDisk(downloads)
    foldersBefore = [n.name for n in opened.explorer.root.children if n.isFolder]
    p = preview(opened, mode)
    expected = {name: content for name, content in files.items() if "/" in name or name in p.leftOut}
    for m in p.moves:
        expected[m.folderName + "/" + m.newName] = files[m.node.name]
    assert len(expected) == len(files)
    result = organizers[mode](opened, p)
    assert (result.moved, result.problems) == (7, [])
    assert filesOnDisk(downloads) == expected
    folders = [n for n in os.listdir(downloads) if os.path.isdir(downloads + "/" + n)]
    assert sorted(folders) == sorted(foldersBefore + p.newFolders)
    for m in p.moves:
        assert m.node.path() == downloads + "/" + m.folderName + "/" + m.newName
    checkInStep(opened)


@pytest.mark.parametrize("restart", [False, True])
@pytest.mark.parametrize("mode", ["type", "date"])
def testOneUndoBringsEverythingBack(opened, downloads, mode, restart):
    def searches(state):
        found = [searchByPrefix(state, text) for text in ["report", "zebra", "images", "2026", ""]]
        found += [searchByType(state, text) for text in ["pdf", "jpg", "py"]]
        return [sorted([n.path() for n in nodes]) for nodes in found]

    before, found = snapshot(opened), searches(opened)
    organizers[mode](opened, preview(opened, mode))
    assert snapshot(opened) != before and searches(opened) != found
    groups = viewHistory(opened)
    assert [g.label for g in groups] == ["Organize Downloads by " + mode]
    if restart:
        opened = openState(downloads)
    undoClean(opened, 10)                            # 7 files and 3 new folders
    assert snapshot(opened) == before and searches(opened) == found
    assert not canUndo(opened)
    checkInStep(opened)


@pytest.mark.parametrize("mode", ["type", "date"])
def testTheSecondTimeThereIsNothingToDo(opened, mode):
    organizers[mode](opened, preview(opened, mode))
    before = snapshot(opened)
    again = preview(opened, mode)
    assert again.moves == [] and again.newFolders == []
    with pytest.raises(ValueError, match="nothing to organize"):
        organizers[mode](opened, again)
    assert snapshot(opened) == before and len(viewHistory(opened)) == 1


def testTheOtherModeIsRefused(opened, appData):
    before = snapshot(opened)
    with pytest.raises(ValueError, match="by type"):
        organizeByDate(opened, preview(opened, "type"))
    with pytest.raises(ValueError, match="by date"):
        organizeByType(opened, preview(opened, "date"))
    assert snapshot(opened) == before and not pathExists(appData)


@pytest.mark.parametrize("names", [[], [".hidden"], ["sub/a.txt"]])
def testAnEmptyPreview(tmp_path, appData, names):
    folder, state = small(tmp_path, *names)
    p = preview(state)
    assert p.moves == []
    with pytest.raises(ValueError, match="nothing to organize"):
        organizeByType(state, p)
    assert not canUndo(state) and historyData(appData) is None


def testOnlyTheChosenSubfolderChanges(opened, downloads):
    before = filesOnDisk(downloads)
    result = organizeByType(opened, preview(opened, "type", "project"))
    assert (result.moved, result.problems) == (1, [])
    after = filesOnDisk(downloads)
    assert after.pop("project/Images/photo.jpg") == before.pop("project/photo.jpg")
    assert after == before
    assert viewHistory(opened)[0].label == "Organize project by type"
    checkInStep(opened)


def testAnOpenGroupIsNotDisturbed(opened):
    before = snapshot(opened)
    startGroup(opened, "mine")
    with pytest.raises(ValueError, match="still open"):
        organizeByType(opened, preview(opened))
    assert snapshot(opened) == before
    endGroup(opened)


# ---------------- a change between the preview and the confirmation ----------------
changes = {
    "added": lambda s, d: makeFile(d, "new.jpg"),
    "removed": lambda s, d: os.remove(d + "/apple.png"),
    "renamed": lambda s, d: os.rename(d + "/apple.png", d + "/pear.png"),
    "removedAndScanned": lambda s, d: (os.remove(d + "/apple.png"), s.rescan()),
    "scanned": lambda s, d: s.rescan(),
    "renamedInTheApp": lambda s, d: renameFile(s, find(s, "apple.png"), "pear.png"),
    "folderMadeInTheApp": lambda s, d: createFolder(s, s.explorer.root, "Images"),
    "nameTakenInTheTarget": lambda s, d: makeFile(d, "documents/report (2).pdf"),
    "nameFreeInTheTarget": lambda s, d: os.remove(d + "/documents/REPORT.pdf"),
    "folderGone": lambda s, d: shutil.rmtree(d),
}


@pytest.mark.parametrize("change", list(changes))
def testAChangeStopsEverything(opened, downloads, change):
    p = preview(opened)
    changes[change](opened, downloads)
    before, groups = snapshot(opened), len(viewHistory(opened))
    with pytest.raises(ValueError, match="has changed.*open the preview again"):
        organizeByType(opened, p)
    assert snapshot(opened) == before and len(viewHistory(opened)) == groups
    assert opened.history.openGroup is None


def testANewPreviewWorksAfterAChange(opened, downloads):
    p = preview(opened)
    os.remove(downloads + "/apple.png")
    with pytest.raises(ValueError):
        organizeByType(opened, p)
    result = organizeByType(opened, preview(opened))
    assert (result.moved, result.problems) == (6, [])


def testAPreviewWorksOnlyOnce(opened):
    p = preview(opened)
    organizeByType(opened, p)
    with pytest.raises(ValueError, match="has changed"):
        organizeByType(opened, p)


# ---------------- locked files ----------------
def testALockedFileInTheMiddle(opened, downloads, monkeypatch):
    before = snapshot(opened)
    p = preview(opened)
    with monkeypatch.context() as patch:
        lockRename(patch, "report (1).pdf")
        result = organizeByType(opened, p)
    assert result.moved == 6
    assert [path for path, reason in result.problems] == [downloads + "/report (1).pdf"]
    assert "in use" in result.problems[0][1]
    assert readFile(downloads + "/documents/report (2).pdf") == b"new report"
    assert pathExists(downloads + "/report (1).pdf")
    checkInStep(opened)
    undoClean(opened, 9)
    assert snapshot(opened) == before


def testTheFirstFileOfANewFolderIsLocked(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg", "b.jpg")
    before = snapshot(state)
    with monkeypatch.context() as patch:
        lockRename(patch, "a.jpg")
        assert organizeByType(state, preview(state)).moved == 1
    assert filesOnDisk(folder) == {"a.jpg": b"a.jpg", "Images/b.jpg": b"b.jpg"}
    checkInStep(state)
    undoClean(state, 2)
    assert snapshot(state) == before


def lockType(monkeypatch, extension):
    real = os.rename

    def fake(old, new):
        if old.endswith(extension):
            raise PermissionError(13, "in use")
        real(old, new)
    monkeypatch.setattr(fileSystem.os, "rename", fake)


def testATypeWhereEveryFileIsLocked(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg", "b.jpg", "c.txt", "d.zip")
    before = snapshot(state)
    with monkeypatch.context() as patch:
        lockType(patch, ".jpg")
        result = organizeByType(state, preview(state))
    assert result.moved == 2 and len(result.problems) == 2
    assert sorted(os.listdir(folder)) == ["Archives", "Documents", "a.jpg", "b.jpg"]
    assert state.explorer.root.findChild("Images") is None and searchByPrefix(state, "images") == []
    checkInStep(state)
    undoClean(state, 4)
    assert snapshot(state) == before


def testEverythingLockedLeavesNoHistory(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg", "b.txt")
    before = snapshot(state)
    with monkeypatch.context() as patch:
        lockRename(patch, "a.jpg")
        lockType(patch, ".txt")
        result = organizeByType(state, preview(state))
    assert result.moved == 0 and len(result.problems) == 2
    assert snapshot(state) == before and viewHistory(state) == []
    assert not canUndo(openState(folder))
    checkInStep(state)


def testAnExistingEmptyFolderIsNeverRemoved(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg")
    createFolder(state, state.explorer.root, "Images")
    with monkeypatch.context() as patch:
        lockRename(patch, "a.jpg")
        organizeByType(state, preview(state))
    assert pathExists(folder + "/Images") and len(viewHistory(state)) == 1


def testAFolderThatCannotBeCreated(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg", "b.txt")
    before = snapshot(state)
    with monkeypatch.context() as patch:
        patch.setattr(fileSystem.os, "mkdir", failWith(PermissionError(13, "not allowed")))
        result = organizeByType(state, preview(state))
    assert result.moved == 0 and [path for path, reason in result.problems] == [folder + "/b.txt", folder + "/a.jpg"]
    assert snapshot(state) == before and viewHistory(state) == []


def testTheGroupIsClosedAfterACrash(tmp_path, monkeypatch):
    folder, state = small(tmp_path, "a.jpg", "b.txt")
    before = snapshot(state)
    real = organizer.moveFile

    def crash(state, node, target, newName=None):
        if node.name == "a.jpg":
            raise RuntimeError("a mistake in the program")
        real(state, node, target, newName=newName)
    monkeypatch.setattr(organizer, "moveFile", crash)
    with pytest.raises(RuntimeError):
        organizeByType(state, preview(state))
    assert canUndo(state)
    undoClean(state, 3)                              # Documents, b.txt and Images
    assert snapshot(state) == before


# ---------------- the order ----------------
def testOrderByTypeIsByNameInsideEachFolder(tmp_path):
    folder, state = small(tmp_path, "b.jpg", "C.png", "a.gif", "z.txt", "Y.pdf", "x.zip")
    state.explorer.root.children.reverse()
    assert [m.node.name for m in preview(state).moves] == ["x.zip", "Y.pdf", "z.txt", "a.gif", "b.jpg", "C.png"]


def testOrderByDateIsOldestFirst(tmp_path):
    folder = cleanPath(str(tmp_path / "small"))
    for name, date in [("a.txt", dateIn(2026, 5)), ("b.txt", dateIn(2020, 1)), ("c.txt", dateIn(2026, 4)),
                       ("e.txt", dateIn(2023, 7) + 0.9), ("d.txt", dateIn(2023, 7))]:
        makeDated(folder, name, date)
    state = openState(folder)
    state.explorer.root.children.reverse()
    assert [m.node.name for m in preview(state, "date").moves] == ["b.txt", "d.txt", "e.txt", "c.txt", "a.txt"]


# ---------------- formatPreview ----------------
def testFormatPreview(opened):
    p = preview(opened)
    p.moves[0].warning = "index.html needs it"
    assert formatPreview(p) == [
        "Code   1 file   new folder",
        "    main.py   Warning: index.html needs it",
        "documents   2 files",
        "    report (1).pdf",
        "    report.pdf -> report (2).pdf",
        "Images   2 files   new folder",
        "    apple.png",
        "    Zebra.JPG",
        "Other   2 files   new folder",
        "    data.xyz",
        "    README",
        "Left out   2 files",
        "    .hidden",
        "    Desktop.INI"]


def testFormatOfAnEmptyPreview(tmp_path):
    folder, state = small(tmp_path, ".hidden")
    assert formatPreview(preview(state)) == ["Nothing to organize.", "Left out   1 file", "    .hidden"]


def testFormatPutsEachFolderInOneGroup(tmp_path):
    # Files without a usable date can be the oldest and the newest
    folder, state = small(tmp_path, "a.txt", "b.txt", "c.txt")
    p = preview(state)
    p.moves = [PlannedMove(m.node, name, m.newName, False)
               for m, name in zip(p.moves, ["Unknown date", "2026-01", "Unknown date"])]
    p.newFolders = ["Unknown date", "2026-01"]
    assert formatPreview(p) == ["Unknown date   2 files   new folder", "    a.txt", "    c.txt",
                                "2026-01   1 file   new folder", "    b.txt"]


# ---------------- the sample folder ----------------
def testACopyOfTheSampleFolder(tmp_path):
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    source = os.path.join(project, "sample_folder", "Downloads", "mixed")
    folder = cleanPath(str(tmp_path / "mixed"))
    shutil.copytree(source, folder)
    state = openState(folder)
    before = snapshot(state)
    p = preview(state)
    counts = {}
    for m in p.moves:
        counts[m.folderName] = counts.get(m.folderName, 0) + 1
    assert counts == {"Archives": 2, "Documents": 10, "Images": 9, "Music": 3, "Other": 2}
    result = organizeByType(state, p)
    assert (result.moved, result.problems) == (26, [])
    assert sorted(os.listdir(folder)) == ["Archives", "Documents", "Images", "Music", "Other"]
    checkInStep(state)
    undoClean(state, 31)
    assert snapshot(state) == before
    checkInStep(state)


# ---------------- the warnings of the dependency check ----------------
def linked(tmp_path):
    folder = cleanPath(str(tmp_path / "small"))
    makeFile(folder, "helper.py", b"")
    makeFile(folder, "main.py", b"import helper")
    makeFile(folder, "app.py", b"import helper, main")
    makeFile(folder, "photo.jpg", b"")
    makeFile(folder, "web/index.html", b"<img src='../photo.jpg'>")
    return folder, openState(folder)


@pytest.mark.parametrize("mode", ["type", "date"])
def testPreviewWarnsAboutFilesThatOthersUse(tmp_path, mode):
    folder, state = linked(tmp_path)
    p = preview(state, mode)
    warnings = {m.node.name: m.warning for m in p.moves}
    assert warnings == {"helper.py": "used by app.py, main.py", "main.py": "used by app.py", "app.py": "",
                        "photo.jpg": "used by index.html"}
    assert "    helper.py   Warning: used by app.py, main.py" in formatPreview(p)
    assert "    app.py" in formatPreview(p)


@pytest.mark.parametrize("mode", ["type", "date"])
def testOrganizingWithWarningsReadsEveryFileOnce(tmp_path, monkeypatch, mode):
    folder, state = linked(tmp_path)
    reads = []
    real = dependencyCheck.readText

    def counted(path):
        reads.append(path)
        return real(path)
    monkeypatch.setattr(dependencyCheck, "readText", counted)
    before = snapshot(state)
    p = preview(state, mode)
    assert len(reads) == 4
    result = organizers[mode](state, p)
    assert (result.moved, result.problems) == (4, [])
    preview(state, mode)                             # the graph is new, but the files are known
    assert len(reads) == 4
    checkInStep(state)
    undo(state)
    assert snapshot(state) == before
    assert [m.warning for m in preview(state, mode).moves] == [m.warning for m in p.moves]
    assert len(reads) == 4


def testANewUserOfAFileStopsTheRun(tmp_path):
    # Another file gets a name that makes a link right, so the user saw an old warning
    folder, state = small(tmp_path, "a.txt", "web/x.txt")
    makeFile(folder, "web/x.txt", b"[a](../a.txt)")
    state.rescan()
    p = preview(state)
    assert p.moves[0].warning == ""
    renameFile(state, find(state, "web/x.txt"), "x.md")
    before = snapshot(state)
    with pytest.raises(ValueError, match="changed"):
        organizeByType(state, p)
    assert snapshot(state) == before
    assert preview(state).moves[0].warning == "used by x.md"
