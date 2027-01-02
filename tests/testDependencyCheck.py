import os
import shutil
import pytest

from core.tree import TreeNode
from features import dependencyCheck
from features.dependencyCheck import (ReadFile, buildGraph, extractLinks, findAffectedFiles, findCycles,
                                      formatCycles, formatLinks, formatWarning, safeDeleteOrder, showLinks,
                                      usedByText)
from features.fileActions import createFolder, deleteFile, moveFile, renameFile, undo
from features.safeDelete import restoreFile
from services.appState import AppState
from services.fileSystem import cleanPath, largestText, pathExists, readText
from tests.testSafeDelete import appData, find, makeFile, openState


# ---------------- helpers ----------------
def opened(tmp_path, files):
    # A state for a folder with these files: path -> text
    folder = cleanPath(str(tmp_path / "files"))
    os.makedirs(folder, exist_ok=True)
    for path, text in files.items():
        makeFile(folder, path, text.encode("utf-8"))
    return openState(folder)


@pytest.fixture
def sample(tmp_path):
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    folder = cleanPath(str(tmp_path / "sample"))
    shutil.copytree(os.path.join(project, "sample_folder"), folder)
    return openState(folder)


def names(nodes):
    return [node.name for node in nodes]


def links(state, path):
    return names(extractLinks(state, find(state, path)))


def warning(state, path):
    return formatWarning(state, find(state, path))


def affected(state, path):
    return [(a.node.name, a.steps, a.through.name) for a in findAffectedFiles(state, find(state, path))]


def countReads(monkeypatch):
    # The names of the files that are read from now on
    reads = []

    def counted(path):
        reads.append(path.split("/")[-1])
        return readText(path)
    monkeypatch.setattr(dependencyCheck, "readText", counted)
    return reads


def everythingOnDisk(folder):
    # Path -> content and date
    result = {}
    for place, folders, files in os.walk(folder):
        for name in folders + files:
            path = os.path.join(place, name)
            content = None
            if name in files:
                with open(path, "rb") as f:
                    content = f.read()
            result[path] = (content, os.stat(path).st_mtime_ns)
    return result


# ---------------- the sample folder ----------------
def testSampleHelper(sample):
    assert affected(sample, "code/helper.py") == [
        ("app.py", 1, "helper.py"), ("main.py", 1, "helper.py"), ("notes.md", 1, "helper.py"),
        ("index.html", 2, "notes.md")]
    assert warning(sample, "code/helper.py") == [
        "app.py uses it", "main.py uses it", "notes.md uses it", "index.html needs it through notes.md"]


def testSampleVideoAndPhoto(sample):
    assert warning(sample, "Videos/intro.mp4") == ["index.html uses it"]
    assert warning(sample, "Pictures/holiday.jpg") == []
    assert findAffectedFiles(sample, find(sample, "Pictures/holiday.jpg")) == []
    assert not sample.links.graph.hasNode(find(sample, "Pictures/holiday.jpg").path())


def testSampleLoopAndOrder(sample):
    assert [names(loop) for loop in findCycles(sample)] == [["loop_a.py", "loop_b.py"]]
    assert formatCycles(sample) == ["Loop of 2 files: loop_a.py, loop_b.py"]
    order, stuck = safeDeleteOrder(sample)
    order = names(order)
    assert sorted(names(stuck)) == ["loop_a.py", "loop_b.py"]
    assert sorted(order) == ["app.py", "helper.py", "index.html", "intro.mp4", "main.py", "notes.md"]
    assert order.index("app.py") < order.index("main.py") < order.index("helper.py")


def testSampleLinks(sample):
    main = showLinks(sample, find(sample, "code/main.py"))
    assert (main.node.name, names(main.uses), names(main.usedBy)) == ("main.py", ["helper.py"], ["app.py"])
    assert formatLinks(sample, find(sample, "code/main.py")) == ["main.py", "    uses helper.py", "    used by app.py"]
    assert formatLinks(sample, find(sample, "Pictures/holiday.jpg")) == ["holiday.jpg", "    no links"]
    assert usedByText(sample, find(sample, "code/helper.py")) == "used by app.py, main.py, notes.md"


def testNothingOnTheDiskChanges(sample, appData):
    folder = sample.explorer.root.name
    before = everythingOnDisk(folder)
    node = find(sample, "code/helper.py")
    buildGraph(sample)
    for ask in [extractLinks, findAffectedFiles, showLinks, usedByText, formatWarning, formatLinks]:
        ask(sample, node)
        ask(sample, node.parent)
    for ask in [findCycles, safeDeleteOrder, formatCycles]:
        ask(sample)
    assert everythingOnDisk(folder) == before
    assert not pathExists(appData)


def testCodeOfAUserIsNeverRun(tmp_path):
    state = opened(tmp_path, {"bad.py": "import b\nopen('ran.txt', 'w')\nraise SystemExit", "b.py": "raise SystemExit"})
    assert links(state, "bad.py") == ["b.py"]
    assert not os.path.exists("ran.txt")


# ---------------- from a target to a file ----------------
def testPythonLinksOnlyInTheSameFolder(tmp_path):
    state = opened(tmp_path, {"main.py": "import helper, os, deep\nfrom .tools import x\nfrom ..up import y",
                              "helper.py": "", "tools.py": "", "up.py": "", "deep/deep.py": "import helper"})
    assert links(state, "main.py") == ["helper.py", "tools.py"]
    assert links(state, "deep/deep.py") == []


def testLibraryNameCountsOnlyWithARealFile(tmp_path):
    state = opened(tmp_path, {"a/main.py": "import os", "b/main.py": "import os", "b/os.py": ""})
    assert links(state, "a/main.py") == []
    assert links(state, "b/main.py") == ["os.py"]


def testWebAndMarkdownPaths(tmp_path):
    state = opened(tmp_path, {
        "web/index.HTML": '<img src="../img/a%20b.png"><a href="./sub/page.htm#x"><a href="..\\notes.md?x=1">',
        "web/sub/page.htm": "<a href='../../web/index.HTML'>",
        "notes.md": "[a](web/sub/page.htm) ![b](<img/a b.png>) <a href='web/index.HTML'>",
        "img/a b.png": "", "read.txt": "[a](notes.md)", "style.css": "src='notes.md'"})
    assert links(state, "web/index.HTML") == ["a b.png", "page.htm", "notes.md"]
    assert links(state, "web/sub/page.htm") == ["index.HTML"]
    assert links(state, "notes.md") == ["page.htm", "a b.png", "index.HTML"]
    assert links(state, "read.txt") == [] and links(state, "style.css") == []


def testTargetsThatAreNoLink(tmp_path):
    makeFile(tmp_path, "outside.md")
    state = opened(tmp_path, {"a.md": "[a](a.md) [b](#x) [c](missing.md) [d](docs) [e](docs/) [f](../outside.md) "
                                      "[g](../../../../../../../../../../outside.md) [h](/b.md) [i](https://x/b.md)",
                              "b.md": "", "docs/c.md": ""})
    assert links(state, "a.md") == []
    assert state.links.graph.nodeCount == 0


def testAWayOutAndBackIn(tmp_path):
    state = opened(tmp_path, {"a.md": "[b](../files/b.md)", "b.md": ""})
    assert links(state, "a.md") == ["b.md"]


def testOtherCapitalLetters(tmp_path):
    state = opened(tmp_path, {"main.py": "import HELPER", "helper.py": "", "a.md": "[x](DOCS/b.MD)", "docs/B.md": ""})
    assert links(state, "main.py") == ["helper.py"]
    assert links(state, "a.md") == ["B.md"]


def testTheExactNameIsBetter(tmp_path):
    # Windows cannot hold both files, so the second name exists only in the tree
    state = opened(tmp_path, {"main.py": "import helper", "Helper.py": "", "x.txt": ""})
    find(state, "x.txt").name = "helper.py"
    assert links(state, "main.py") == ["helper.py"]


def testTheSameFileTwiceIsOneLink(tmp_path):
    state = opened(tmp_path, {"a.md": "[x](b.md) [y](b.md#part) [z](./B.md)", "b.md": ""})
    assert links(state, "a.md") == ["b.md"]
    assert state.links.graph.edgeCount == 1


# ---------------- what breaks ----------------
def costs(state, path):
    return [(a.node.name, a.cost) for a in findAffectedFiles(state, find(state, path))]


def testSampleCosts(sample):
    assert costs(sample, "code/helper.py") == [("app.py", 1), ("main.py", 1), ("notes.md", 5), ("index.html", 7)]


def testCodeComesBeforeANoteThatIsNearer(tmp_path):
    state = opened(tmp_path, {"helper.py": "", "main.py": "import helper", "app.py": "import main",
                              "notes.md": "[h](helper.py)", "page.htm": "<a href='helper.py'>"})
    assert costs(state, "helper.py") == [("main.py", 1), ("app.py", 2), ("page.htm", 2), ("notes.md", 5)]
    assert warning(state, "helper.py") == ["main.py uses it", "app.py needs it through main.py",
                                           "page.htm uses it", "notes.md uses it"]


def testTheWorstWayIsShownAndNotTheShortest(tmp_path):
    # end.html: 2 steps through the note (5 + 2), or 3 steps through the two pages (2 + 2 + 2)
    state = opened(tmp_path, {"x.py": "", "note.md": "[x](x.py)", "one.html": "<a href='x.py'>",
                              "two.html": "<a href='one.html'>", "end.html": "<a href='note.md'><a href='two.html'>"})
    assert affected(state, "x.py")[-1] == ("end.html", 3, "two.html")
    assert costs(state, "x.py") == [("one.html", 2), ("two.html", 4), ("note.md", 5), ("end.html", 6)]


def testNearestFirstThenByName(tmp_path):
    state = opened(tmp_path, {"x.py": "", "Zed.py": "import x", "b.py": "import x", "A.py": "import b",
                              "c.py": "import A, Zed"})
    assert affected(state, "x.py") == [("b.py", 1, "x.py"), ("Zed.py", 1, "x.py"), ("A.py", 2, "b.py"),
                                       ("c.py", 2, "Zed.py")]


def testALoopDoesNotFreeze(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": "import c", "c.py": "import a, a", "self.py": "import self"})
    assert affected(state, "a.py") == [("c.py", 1, "a.py"), ("b.py", 2, "c.py")]
    assert [names(loop) for loop in findCycles(state)] == [["a.py", "b.py", "c.py"]]
    assert warning(state, "self.py") == []


def testNoLoops(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": ""})
    assert findCycles(state) == [] and formatCycles(state) == ["No loops found."]


def testDeletingAFolder(tmp_path):
    state = opened(tmp_path, {
        "lib/a.md": "[b](b.md)", "lib/b.md": "", "lib/deep/c.md": "[o](../../inner.md)",
        "one.md": "[a](lib/a.md) [b](lib/b.md)", "two.md": "[one](one.md)", "three.md": "[c](lib/deep/c.md) [2](two.md)",
        "inner.md": "[a](lib/a.md)", "alone.md": ""})
    # inner.md is reached directly, and also through c.md, which is in the folder
    assert [(a.node.name, a.steps) for a in findAffectedFiles(state, find(state, "lib"))] == [
        ("inner.md", 1), ("one.md", 1), ("three.md", 1), ("two.md", 2)]
    assert warning(state, "lib") == ["inner.md uses a.md inside it", "one.md uses a.md inside it",
                                     "three.md uses c.md inside it", "two.md needs it through one.md"]
    assert formatWarning(state, state.explorer.root) == []


def reverseChildren(folder):
    folder.children.reverse()
    for child in folder.children:
        reverseChildren(child)


def testTheOrderOfTheDiskDoesNotMatter(tmp_path):
    # some systems list b.md before a.md. The warning must name the same file
    state = opened(tmp_path, {
        "lib/a.md": "", "lib/b.md": "", "lib/deep/c.md": "", "one.md": "[a](lib/a.md) [b](lib/b.md)",
        "two.md": "[c](lib/deep/c.md) [b](lib/b.md)", "three.md": "[2](two.md) [1](one.md)"})
    expected = ["one.md uses a.md inside it", "two.md uses b.md inside it", "three.md needs it through one.md"]
    assert warning(state, "lib") == expected
    reverseChildren(state.explorer.root)
    state.links.clear()
    assert warning(state, "lib") == expected


def testSameNamesShowWhereTheyAre(tmp_path):
    state = opened(tmp_path, {"index.html": "<a href='x.md'>", "old/index.html": "<a href='../x.md'>", "x.md": "",
                              "b.md": "[x](x.md)"})
    assert warning(state, "x.md") == ["files/index.html uses it", "files/old/index.html uses it", "b.md uses it"]
    assert usedByText(state, find(state, "x.md")) == "used by b.md, files/index.html, files/old/index.html"


def testUsedByTextShowsThreeNames(tmp_path):
    files = {"x.py": "", "far.py": "import a"}
    state = opened(tmp_path, files)
    assert usedByText(state, find(state, "x.py")) == ""
    for name, text in [("a", "used by a.py"), ("b", "used by a.py, b.py"), ("c", "used by a.py, b.py, c.py"),
                       ("d", "used by a.py, b.py, c.py and 1 more"), ("e", "used by a.py, b.py, c.py and 2 more")]:
        files[name + ".py"] = "import x"
        state = opened(tmp_path, files)
        assert usedByText(state, find(state, "x.py")) == text


def testANodeThatIsNotInTheTree(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": ""})
    old = find(state, "b.py")
    deleteFile(state, old)
    for ask in [extractLinks, findAffectedFiles, showLinks, usedByText, formatWarning, formatLinks]:
        with pytest.raises(ValueError, match="open now"):
            ask(state, old)


def testWithoutAFolder():
    state = AppState()
    assert findCycles(state) == [] and safeDeleteOrder(state) == ([], [])
    assert state.links.isReady


# ---------------- after a change ----------------
def testRenameAndUndo(sample):
    helper = find(sample, "code/helper.py")
    assert links(sample, "code/main.py") == ["helper.py"]
    renameFile(sample, helper, "tools.py")
    assert links(sample, "code/main.py") == [] and formatWarning(sample, helper) == []
    undo(sample)
    assert links(sample, "code/main.py") == ["helper.py"]
    assert len(warning(sample, "code/helper.py")) == 4


def testMoveDeleteRestoreAndUndo(sample):
    full = warning(sample, "code/helper.py")
    moveFile(sample, find(sample, "code/helper.py"), find(sample, "Pictures"))
    assert warning(sample, "Pictures/helper.py") == []
    undo(sample)
    assert warning(sample, "code/helper.py") == full
    deleteFile(sample, find(sample, "code/notes.md"))
    assert warning(sample, "code/helper.py") == ["app.py uses it", "main.py uses it"]
    undo(sample)
    assert warning(sample, "code/helper.py") == full
    item = deleteFile(sample, find(sample, "code/app.py"))
    assert warning(sample, "code/helper.py") == ["main.py uses it"] + full[2:]
    restoreFile(sample, item.binId)
    assert warning(sample, "code/helper.py") == full


def testAChangedFileIsReadAfterANewScan(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": "", "c.py": ""})
    assert warning(state, "b.py") == ["a.py uses it"]
    makeFile(state.explorer.root.name, "a.py", b"import c")
    state.rescan()
    assert not state.links.isReady and state.links.alreadyRead.size == 0
    assert warning(state, "b.py") == [] and warning(state, "c.py") == ["a.py uses it"]


def testAFailedScanKeepsTheLinks(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": ""})
    with pytest.raises(NotADirectoryError):
        state.scan(str(tmp_path / "missing"))
    assert warning(state, "b.py") == ["a.py uses it"]


def testUndoThatRenamesTheOpenFolder(tmp_path):
    # No hook is called for the open folder itself, but every path is different
    state = opened(tmp_path, {"old/a.py": "import b", "old/b.py": ""})
    renameFile(state, find(state, "old"), "new")
    state.scan(state.explorer.root.name + "/new")
    assert warning(state, "b.py") == ["a.py uses it"]
    undo(state)
    assert state.explorer.root.name.endswith("/old")
    assert warning(state, "b.py") == ["a.py uses it"]


# ---------------- reading as little as possible ----------------
def testOnlyOneReadForEveryFile(sample, monkeypatch):
    reads = countReads(monkeypatch)
    assert not sample.links.isReady                  # a scan does not build it
    warning(sample, "code/helper.py")
    everyFile = ["app.py", "helper.py", "index.html", "loop_a.py", "loop_b.py", "main.py", "notes.md"]
    assert sorted(reads) == everyFile                # and no photo or text file
    reads.clear()
    renameFile(sample, find(sample, "code/helper.py"), "tools.py")
    assert reads == []                               # the hooks do not build anything
    findCycles(sample)
    assert reads == []
    renameFile(sample, find(sample, "code/notes.md"), "notes.html")
    findCycles(sample)
    assert reads == ["notes.html"]                   # another extension, so other links


def testHooksOnlyMarkTheGraph(sample, monkeypatch):
    buildGraph(sample)
    monkeypatch.setattr(dependencyCheck, "buildGraph", lambda state: pytest.fail("built too early"))
    node = find(sample, "code/helper.py")
    for change in [lambda: renameFile(sample, node, "x.py"), lambda: moveFile(sample, node, sample.explorer.root),
                   lambda: createFolder(sample, sample.explorer.root, "new"), lambda: deleteFile(sample, node)]:
        sample.links.isReady = True
        change()
        assert not sample.links.isReady


def testAnIdThatIsUsedAgain(tmp_path):
    state = opened(tmp_path, {"a.py": "import b", "b.py": "", "c.py": ""})
    a, other = find(state, "a.py"), find(state, "b.py")
    state.links.alreadyRead.put(id(a), ReadFile(other, ".py", ["c"]))
    assert links(state, "a.py") == ["b.py"]


# ---------------- files that cannot be read ----------------
def checkNotComplete(state, badName):
    assert [path.split("/")[-1] for path, reason in state.links.problems] == [badName]
    assert "1 file could not be read, so this check may not be complete." in formatCycles(state)


def testALockedFile(tmp_path, monkeypatch):
    state = opened(tmp_path, {"locked.py": "import x", "a.py": "import x", "x.py": "", "photo.jpg": ""})

    def refuse(path):
        if path.endswith("locked.py"):
            raise PermissionError("in use")
        return readText(path)
    monkeypatch.setattr(dependencyCheck, "readText", refuse)
    line = "1 file could not be read, so this check may not be complete."
    assert warning(state, "x.py") == ["a.py uses it", line]
    assert warning(state, "photo.jpg") == [line]
    checkNotComplete(state, "locked.py")
    # it is not remembered as a file without links
    monkeypatch.setattr(dependencyCheck, "readText", readText)
    renameFile(state, find(state, "photo.jpg"), "p.jpg")
    assert warning(state, "x.py") == ["a.py uses it", "locked.py uses it"]


def testTooLargeAndMissingFiles(tmp_path):
    state = opened(tmp_path, {"big.md": "", "gone.py": "import x", "a.py": "import x", "x.py": ""})
    with open(state.explorer.root.name + "/big.md", "wb") as f:
        f.truncate(largestText + 1)
    os.remove(state.explorer.root.name + "/gone.py")
    assert warning(state, "x.py") == ["a.py uses it", "2 files could not be read, so this check may not be complete."]


def testEmptyAndStrangeFiles(tmp_path):
    state = opened(tmp_path, {"empty.py": "", "empty.md": "", "x.py": ""})
    folder = state.explorer.root.name
    makeFile(folder, "strange.py", bytes(range(256)) + b"\nimport x\n")
    makeFile(folder, "wide.py", "import x".encode("utf-16"))
    makeFile(folder, "bom.py", b"\xef\xbb\xbfimport x")
    state.rescan()
    assert warning(state, "x.py") == ["bom.py uses it", "strange.py uses it", "wide.py uses it"]
    assert state.links.problems == []


def testALongChain(tmp_path, monkeypatch):
    # Longer than the recursion limit of Python. The files are only in the tree, because
    # opening so many new files is slow on Windows
    state = opened(tmp_path, {})
    for i in range(1500):
        state.explorer.root.addChild(TreeNode("f" + str(i) + ".py"))
    monkeypatch.setattr(dependencyCheck, "readText",
                        lambda path: "import f" + str(int(path.split("/f")[-1][:-3]) - 1))
    result = findAffectedFiles(state, find(state, "f0.py"))
    assert [a.steps for a in result] == list(range(1, 1500))
    assert [a.node.name for a in result[:2]] == ["f1.py", "f2.py"]
