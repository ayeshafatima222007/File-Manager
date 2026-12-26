import os
import random
import shutil
import pytest

from core.tree import TreeNode
from features import cleanupAdvisor, dependencyCheck, spaceDuplicates
from features.cleanupAdvisor import acceptSuggestions, scoreFile, showReasons, suggestCleanup
from features.fileActions import canUndo, deleteFile, moveFile, renameFile, startGroup, undo, viewHistory
from features.safeDelete import getBinItems
from services import fileSystem
from services.appState import AppState
from services.fileSystem import cleanPath, pathExists
from tests.testFileActions import lockRename, undoClean
from tests.testSafeDelete import appData, checkInStep, failWith, find, makeFile, openState
from tools.makeSampleFolder import makeSampleFolder

megabyte = 1024 * 1024
month = 30 * 24 * 60 * 60
now = 1_700_000_000
everything = 10 ** 15                    # a target that is never reached


# ---------------- helpers ----------------
@pytest.fixture(autouse=True)
def fixedNow(monkeypatch):
    monkeypatch.setattr(cleanupAdvisor, "currentTime", lambda: now)


def makeAged(folder, name, content, months):
    path = makeFile(folder, name, content)
    os.utime(path, (now - months * month, now - months * month))
    return path


def opened(tmp_path, files, binLimit=50):
    # files: path -> (content, age in months). Older files are suggested first
    folder = cleanPath(str(tmp_path / "files"))
    os.makedirs(folder, exist_ok=True)
    for name, (content, months) in files.items():
        makeAged(folder, name, content, months)
    return openState(folder, binLimit)


def names(plan):
    return [s.node.name for s in plan.suggestions]


def skippedReasons(plan):
    return {node.name: reason for node, reason in plan.skipped}


def diskFiles(folder):
    # Path -> content and date of every file
    result = {}
    for place, folders, files in os.walk(folder):
        for name in files:
            path = os.path.join(place, name)
            with open(path, "rb") as f:
                result[cleanPath(path)] = (f.read(), os.stat(path).st_mtime_ns)
    return result


def rootOf(state):
    return state.explorer.root.name


def problems(result):
    return [(path.split("/")[-1], reason) for path, reason in result.problems]


def pick(plan, *wanted):
    return [s for s in plan.suggestions if s.node.name in wanted]


# video.mp4 is used by page.html. photo has a copy. old.zip stands alone
usual = {"page.html": (b"<video src='video.mp4'>", 9), "video.mp4": (b"v" * 50, 5), "old.zip": (b"z" * 30, 7),
         "photo.jpg": (b"p" * 20, 3), "photo_copy.jpg": (b"p" * 20, 3)}


# ---------------- the score ----------------
@pytest.mark.parametrize("size,age,isCopy,score,reasons", [
    (40 * megabyte, 8 * month, True, 62, ["extra copy", "40.0 MB", "not changed for 8 months"]),
    (10 * megabyte - 1, month - 1, False, 0, []),
    (10 * megabyte, month, False, 2, ["10.0 MB", "not changed for 1 month"]),
    (5, 0, True, 50, ["extra copy"]),
    (300 * megabyte, 20 * month, False, 50, ["300.0 MB", "not changed for 20 months"]),
    (5000 * megabyte, 99 * month, True, 100, ["extra copy", "4.9 GB", "not changed for 99 months"]),
    (5, -5 * month, False, 0, []),
])
def testScore(size, age, isCopy, score, reasons):
    result = scoreFile(None, TreeNode("a", size=size, modified=now - age), isCopy, now)
    assert (result.score, result.reasons) == (score, reasons)


# ---------------- the sample folder ----------------
@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    # Built once, because it is large. The tests only read it
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    folder = tmp_path_factory.mktemp("advisor") / "demo"
    makeSampleFolder(os.path.join(project, "sample_folder"), str(folder))
    yield openState(cleanPath(str(folder)))
    shutil.rmtree(str(folder), ignore_errors=True)


@pytest.fixture
def realNow(monkeypatch):
    # the sample folder has dates that count from the real time
    monkeypatch.setattr(cleanupAdvisor, "currentTime", fileSystem.currentTime)


def testSampleTargetReached(sample, realNow):
    plan = suggestCleanup(sample, 100 * megabyte)
    assert [(s.node.name, s.score) for s in plan.suggestions] == [
        ("movie_copy.mp4", 62), ("IMG_0042_copy.jpg", 56), ("old_setup.exe", 23), ("big_archive.zip", 20)]
    assert round(plan.total / megabyte) == 137
    assert plan.isReached is True
    lines = showReasons(plan)
    assert "Found 137.0 MB in 4 files. You asked for 100.0 MB." in lines
    assert "The target was not reached." not in lines


def testSampleTargetNotReached(sample, realNow):
    plan = suggestCleanup(sample, 140 * megabyte)
    assert plan.isReached is False
    assert plan.total / megabyte == pytest.approx(139.5, abs=0.1)
    reasons = skippedReasons(plan)
    assert reasons["intro.mp4"] == "index.html needs it"
    assert reasons["helper.py"] == "app.py, main.py, notes.md need it"
    assert reasons["movie.mp4"] == reasons["holiday.jpg"] == "one copy must stay"
    assert reasons["loop_a.py"] == "loop_b.py needs it" and reasons["loop_b.py"] == "loop_a.py needs it"
    assert "empty1.jpg" not in names(plan) and "empty1.jpg" not in reasons
    assert "The target was not reached." in showReasons(plan)


def testSuggestingChangesNothing(sample, realNow, appData):
    def look():
        return [(place, sorted(files), [os.stat(os.path.join(place, f))[6:9:2] for f in sorted(files)])
                for place, folders, files in os.walk(rootOf(sample))]
    before = look()
    showReasons(suggestCleanup(sample, everything))
    assert look() == before
    assert not pathExists(appData)


# ---------------- suggestCleanup ----------------
@pytest.mark.parametrize("target", [0, -1, 1.5, "5", None, True])
def testWrongTarget(tmp_path, target):
    with pytest.raises(ValueError):
        suggestCleanup(opened(tmp_path, usual), target)


def testNoFolderIsOpen():
    with pytest.raises(ValueError):
        suggestCleanup(AppState(), 5)


def testOrderForEqualScores(tmp_path):
    state = opened(tmp_path, {"a.x": (b"1", 2), "b.x": (b"2", 2), "long.x": (b"3", 2), "big.x": (b"44", 2)})
    assert names(suggestCleanup(state, everything)) == ["big.x", "long.x", "a.x", "b.x"]
    state.explorer.root.children.reverse()
    assert names(suggestCleanup(state, everything)) == ["big.x", "long.x", "a.x", "b.x"]


def testItStopsExactlyAtTheTarget(tmp_path):
    state = opened(tmp_path, {"a.x": (b"1" * 10, 3), "b.x": (b"2" * 10, 2)})
    plan = suggestCleanup(state, 10)
    assert (names(plan), plan.total, plan.isReached) == (["a.x"], 10, True)
    plan = suggestCleanup(state, 11)
    assert (names(plan), plan.total, plan.isReached) == (["a.x", "b.x"], 20, True)
    plan = suggestCleanup(state, 21)
    assert (names(plan), plan.total, plan.isReached) == (["a.x", "b.x"], 20, False)


@pytest.mark.parametrize("target", [1, 5, 9, 10, 15, everything])
def testThreeCopiesLeaveOne(tmp_path, target):
    state = opened(tmp_path, {"a.x": (b"12345", 2), "b.x": (b"12345", 3), "c.x": (b"12345", 4)})
    plan = suggestCleanup(state, target)
    assert names(plan) == ["c.x", "b.x"][:1 if target <= 5 else 2]
    if target > 10:
        assert skippedReasons(plan) == {"a.x": "one copy must stay"}


def testACopyThatIsNeededStays(tmp_path):
    # needed.x comes first on the heap, and it is skipped
    state = opened(tmp_path, {"needed.x": (b"12345", 9), "free.x": (b"12345", 2), "page.md": (b"[n](needed.x)", 0)})
    plan = suggestCleanup(state, everything)
    assert names(plan) == ["free.x"]
    assert skippedReasons(plan) == {"needed.x": "page.md needs it"}


def testANeededFileFollowsItsUser(tmp_path):
    plan = suggestCleanup(opened(tmp_path, usual), everything)
    assert names(plan) == ["photo_copy.jpg", "page.html", "old.zip", "video.mp4"]
    assert skippedReasons(plan) == {"photo.jpg": "one copy must stay"}


def testASkippedFileDoesNotComeBack(tmp_path):
    state = opened(tmp_path, {"video.mp4": (b"v", 9), "page.html": (b"<a href='video.mp4'>", 2)})
    plan = suggestCleanup(state, everything)
    assert names(plan) == ["page.html"]
    assert skippedReasons(plan) == {"video.mp4": "page.html needs it"}


def testManyUsers(tmp_path):
    files = {"x.txt": (b"x", 5)}
    for letter in "abcde":
        files[letter + ".md"] = (b"[x](x.txt) " + letter.encode(), 0)
    plan = suggestCleanup(opened(tmp_path, files), everything)
    assert skippedReasons(plan) == {"x.txt": "a.md, b.md, c.md and 2 more need it"}


def testFilesThatAreNeverSuggested(tmp_path):
    state = opened(tmp_path, {
        "empty.x": (b"", 9), "new.x": (b"new", 0), ".hidden": (b"h", 9), "desktop.ini": (b"d", 9),
        "sub/Thumbs.db": (b"t", 9), ".git/config": (b"g", 9), "sub/.git/deep/obj": (b"o", 9), "sub/ok.x": (b"k", 9)})
    plan = suggestCleanup(state, everything)
    assert names(plan) == ["ok.x"] and plan.skipped == []


def testTheOpenFolderItselfMayStartWithADot(tmp_path):
    makeAged(tmp_path / ".config", "a.x", b"a", 3)
    assert names(suggestCleanup(openState(cleanPath(str(tmp_path / ".config"))), 1)) == ["a.x"]


def testTheLimitOfTheBin(tmp_path):
    files = {str(i) + ".x": (str(i).encode(), 2) for i in range(4)}
    plan = suggestCleanup(opened(tmp_path, files, binLimit=3), everything)
    assert len(plan.suggestions) == 3 and plan.isReached is False
    assert plan.notes == ["The bin holds only 3 items, so the list stops here."]
    assert showReasons(plan)[-1] == plan.notes[0]
    assert suggestCleanup(openState(cleanPath(str(tmp_path / "files")), 3), 3).notes == []


def testNoteAboutFilesThatCannotBeRead(tmp_path, monkeypatch):
    # the same two files fail for the copies and for the links, and count once
    state = opened(tmp_path, {"a.md": (b"same", 1), "b.md": (b"same", 1)})
    monkeypatch.setattr(dependencyCheck, "readText", failWith(PermissionError("in use")))
    real = spaceDuplicates.findDuplicates
    monkeypatch.setattr(cleanupAdvisor, "findDuplicates",
                        lambda s: real(s, partialHasher=failWith(PermissionError("in use"))))
    state.explorer.skipped.append(("C:/x", "cannot open folder"))
    assert suggestCleanup(state, 1).notes == [
        "2 files could not be read, so copies or links may be missing.",
        "The scan left out 1 item, so copies or links may be missing."]


def testDuplicatesAreSearchedOnce(tmp_path, monkeypatch):
    calls = []
    real = spaceDuplicates.findDuplicates
    monkeypatch.setattr(cleanupAdvisor, "findDuplicates", lambda s: calls.append(1) or real(s))
    suggestCleanup(opened(tmp_path, usual), everything)
    assert calls == [1]


# ---------------- showReasons ----------------
def testShowReasons(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, 40)
    expected = [
        "photo_copy.jpg   20 B   score 53", "    extra copy, not changed for 3 months", "    in " + rootOf(state),
        "page.html   23 B   score 9", "    not changed for 9 months", "    in " + rootOf(state),
        "Found 43 B in 2 files. You asked for 40 B.",
        "The files go to the bin. The space is free only after the bin is emptied.",
        "Skipped   1 file", "    photo.jpg   one copy must stay"]
    assert showReasons(plan) == expected
    acceptSuggestions(state, plan, plan.suggestions)
    assert showReasons(plan) == expected             # also when the files are in the bin


def testShowReasonsWithoutSuggestions(tmp_path):
    assert showReasons(suggestCleanup(opened(tmp_path, {}), 2048)) == [
        "Nothing to suggest.", "Found 0 B in 0 files. You asked for 2.0 KB.", "The target was not reached.",
        "The files go to the bin. The space is free only after the bin is emptied."]


# ---------------- acceptSuggestions ----------------
@pytest.mark.parametrize("restart", [False, True])
def testAcceptAndUndo(tmp_path, restart):
    state = opened(tmp_path, usual)
    before = diskFiles(rootOf(state))
    plan = suggestCleanup(state, everything)
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert (result.moved, result.movedSize, result.problems) == (4, plan.total, [])
    assert [p.split("/")[-1] for p in diskFiles(rootOf(state))] == ["photo.jpg"]
    assert [item.name for item in getBinItems(state)] == ["video.mp4", "old.zip", "page.html", "photo_copy.jpg"]
    checkInStep(state)
    assert [group.label for group in viewHistory(state)] == ["Clean up 4 files"]
    if restart:
        state = openState(rootOf(state))
    undoClean(state, 4)
    assert diskFiles(rootOf(state)) == before
    assert not canUndo(state)
    checkInStep(state)


def testOnlyTheTickedFilesMove(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    result = acceptSuggestions(state, plan, pick(plan, "old.zip"))
    assert (result.moved, result.movedSize) == (1, 30)
    assert [item.name for item in getBinItems(state)] == ["old.zip"]
    assert viewHistory(state)[0].label == "Clean up 1 file"


def testTheOrderIsThatOfThePlan(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    result = acceptSuggestions(state, plan, list(reversed(plan.suggestions)))
    assert result.problems == [] and getBinItems(state)[0].name == "video.mp4"


def refuse(state, plan, chosen, text):
    # Nothing may move, and nothing may stay in the history
    before = diskFiles(rootOf(state))
    history = len(viewHistory(state))
    with pytest.raises(ValueError, match=text):
        acceptSuggestions(state, plan, chosen)
    assert diskFiles(rootOf(state)) == before
    assert len(viewHistory(state)) == history


def testWrongChoices(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    other = suggestCleanup(state, everything)
    refuse(state, plan, [], "no file is chosen")
    refuse(state, plan, plan.suggestions + [plan.suggestions[0]], "chosen twice")
    refuse(state, plan, plan.suggestions[:1] + other.suggestions[1:2], "not in the list")
    refuse(state, plan, [plan.suggestions[0], plan.suggestions[0].node], "not in the list")
    # the user keeps page.html, which uses video.mp4
    refuse(state, plan, pick(plan, "old.zip", "video.mp4"), "video.mp4 .*page.html needs it")


def testAFileOfThePlanLeftTheTree(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    deleteFile(state, find(state, "old.zip"))
    refuse(state, plan, pick(plan, "photo_copy.jpg"), "Scan again")
    plan = suggestCleanup(state, everything)
    state.rescan()                                   # new nodes, so the old plan is not valid
    refuse(state, plan, plan.suggestions, "Scan again")


def testAPlanWorksOnlyOnce(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    acceptSuggestions(state, plan, plan.suggestions)
    refuse(state, plan, plan.suggestions, "Scan again")


def testTheBinIsTooFull(tmp_path):
    files = dict(usual)
    files["first.x"] = (b"1", 0)
    files["second.x"] = (b"2", 0)
    state = opened(tmp_path, files, binLimit=5)
    plan = suggestCleanup(state, everything)
    deleteFile(state, find(state, "first.x"))
    deleteFile(state, find(state, "second.x"))
    refuse(state, plan, plan.suggestions, "1 item must leave it first")
    assert [item.name for item in getBinItems(state)] == ["second.x", "first.x"]
    assert acceptSuggestions(state, plan, plan.suggestions[:3]).moved == 3


def testAnOpenGroupRefuses(tmp_path):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    startGroup(state, "other")
    refuse(state, plan, plan.suggestions, "still open")


def testANewUserAfterThePlanRefuses(tmp_path):
    # new.md had a wrong name for its link. After the rename it uses old.zip
    files = dict(usual)
    files["new.md"] = (b"[z](better.zip)", 0)
    state = opened(tmp_path, files)
    plan = suggestCleanup(state, everything)
    renameFile(state, find(state, "old.zip"), "better.zip")
    refuse(state, plan, pick(plan, "better.zip"), "new.md needs it")


def changeText(path):
    with open(path, "ab") as f:
        f.write(b"more")


def changeDate(path):
    os.utime(path, (now, now))


def becomeAFolder(path):
    os.remove(path)
    os.mkdir(path)


@pytest.mark.parametrize("change,reason", [
    (changeText, "it was changed after the scan"), (changeDate, "it was changed after the scan"),
    (becomeAFolder, "it was changed after the scan"), (os.remove, "it is not there any more")])
def testAChangedFileStays(tmp_path, change, reason):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    change(rootOf(state) + "/old.zip")
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert problems(result) == [("old.zip", reason)]
    assert (result.moved, result.movedSize) == (3, plan.total - 30)
    undoClean(state, 3)


@pytest.mark.parametrize("change", [changeText, changeDate, os.remove])
def testTheOtherCopyWasChanged(tmp_path, change):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    change(rootOf(state) + "/photo.jpg")
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert problems(result) == [("photo_copy.jpg", "no other copy of it is left unchanged")]
    assert pathExists(rootOf(state) + "/photo_copy.jpg") and result.moved == 3


def testTheOtherCopyWasDeletedOrMovedInTheApp(tmp_path):
    files = dict(usual)
    files["sub/x.md"] = (b"x", 0)
    state = opened(tmp_path, files)
    plan = suggestCleanup(state, everything)
    moveFile(state, find(state, "photo.jpg"), find(state, "sub"))
    assert acceptSuggestions(state, plan, pick(plan, "photo_copy.jpg")).moved == 1
    undoClean(state)
    plan = suggestCleanup(state, everything)
    assert "photo_copy.jpg" in names(plan)           # the shorter path is photo.jpg in sub
    deleteFile(state, find(state, "sub/photo.jpg"))
    result = acceptSuggestions(state, plan, pick(plan, "photo_copy.jpg"))
    assert (result.moved, len(result.problems)) == (0, 1)


def testThreeCopiesAndTheThirdIsGone(tmp_path):
    # the first copy still has another one. For the second nothing is left
    state = opened(tmp_path, {"a.x": (b"12345", 2), "b.x": (b"12345", 3), "c.x": (b"12345", 4)})
    plan = suggestCleanup(state, everything)
    os.remove(rootOf(state) + "/a.x")
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert result.moved == 1 and problems(result) == [("b.x", "no other copy of it is left unchanged")]
    assert list(diskFiles(rootOf(state))) == [rootOf(state) + "/b.x"]


def testALockedUserKeepsTheFilesItUses(tmp_path, monkeypatch):
    # far.html uses page.html, which uses video.mp4
    files = dict(usual)
    files["far.html"] = (b"<a href='page.html'>", 12)
    state = opened(tmp_path, files)
    plan = suggestCleanup(state, everything)
    lockRename(monkeypatch, "far.html")
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert [name for name, reason in problems(result)] == ["far.html", "page.html", "video.mp4"]
    assert "in use" in problems(result)[0][1]
    assert problems(result)[1][1] == "far.html needs it and did not go to the bin"
    assert problems(result)[2][1] == "page.html needs it and did not go to the bin"
    assert result.moved == 2
    checkInStep(state)
    undoClean(state, 2)


def testNothingCouldBeMoved(tmp_path, monkeypatch):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    monkeypatch.setattr(fileSystem.os, "rename", failWith(PermissionError("in use")))
    result = acceptSuggestions(state, plan, plan.suggestions)
    assert (result.moved, result.movedSize, len(result.problems)) == (0, 0, 4)
    assert not canUndo(state) and state.bin.isEmpty()


def testTheGraphIsBuiltOnlyOnce(tmp_path, monkeypatch):
    state = opened(tmp_path, usual)
    builds = []
    real = dependencyCheck.buildGraph
    monkeypatch.setattr(dependencyCheck, "buildGraph", lambda s: builds.append(1) or real(s))
    plan = suggestCleanup(state, everything)
    assert acceptSuggestions(state, plan, plan.suggestions).moved == 4
    assert builds == [1]


def testTheGroupIsClosedAfterACrash(tmp_path, monkeypatch):
    state = opened(tmp_path, usual)
    plan = suggestCleanup(state, everything)
    monkeypatch.setattr(cleanupAdvisor, "deleteFile", failWith(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        acceptSuggestions(state, plan, plan.suggestions)
    assert state.history.openGroup is None


# ---------------- random folders ----------------
sizePoint = 10                           # bytes for one point, so that small files get points too


def randomFolder(rng, folder):
    # Returns path -> (content, months, paths it uses)
    files = {}
    places = ["", "a/", "a/b/", ".git/"]
    for i in range(rng.randint(3, 9)):
        name = rng.choice(places) + rng.choice(["f", "file", ".f"] if rng.random() < 0.2 else ["f", "file"]) + str(i)
        months = rng.choice([0, 1, 1, 2, 5, 30, -3])
        if rng.random() < 0.45 and len(files) > 0:
            # a page with full freedom to link to anything, also in a loop
            files[name + ".md"] = ("page", months)
        else:
            files[name + ".x"] = (rng.choice([b"", b"A" * 25, b"B" * 25, b"C" * 400, str(i).encode() * 7]), months)
    result = {}
    for name, (content, months) in files.items():
        uses = []
        if content == "page":
            uses = [other for other in rng.sample(list(files), min(len(files), rng.randint(0, 3))) if other != name]
            up = "../" * name.count("/")
            content = " ".join("[l](" + up + other + ")" for other in uses).encode()
        makeAged(folder, name, content, months)
        result[name] = (content, months, uses)
    return result


def slowPlan(folder, files, target):
    # The same rules in a simple slow way: sort everything, then walk through the list
    copies = {}
    for name, (content, months, uses) in files.items():
        copies.setdefault(content, []).append(name)

    def scoreOf(name):
        content, months, uses = files[name]
        copy = 50 if len(copies[content]) > 1 else 0
        return copy + min(len(content) // sizePoint, 30) + max(0, min(months, 20))
    order = sorted(files, key=lambda n: (-scoreOf(n), -len(files[n][0]), -len(folder + "/" + n), n))
    chosen, skipped, total = [], [], 0
    for name in order:
        hidden = any(part.startswith(".") for part in name.split("/"))
        if total >= target or hidden or files[name][0] == b"" or scoreOf(name) == 0:
            continue
        twins = copies[files[name][0]]
        lastCopy = len(twins) > 1 and len([t for t in twins if t not in chosen]) == 1
        if lastCopy or any(name in files[user][2] and user not in chosen for user in files):
            skipped.append(name)
            continue
        chosen.append(name)
        total += len(files[name][0])
    return chosen, skipped, total


@pytest.mark.parametrize("seed", range(10))
def testRandomFolders(tmp_path, monkeypatch, seed):
    # 30 folders for each seed
    monkeypatch.setattr(cleanupAdvisor, "bytesForPoint", sizePoint)
    rng = random.Random(seed)
    for number in range(30):
        folder = cleanPath(str(tmp_path / ("files" + str(number))))
        os.makedirs(folder)
        files = randomFolder(rng, folder)
        state = openState(folder)
        before = diskFiles(folder)
        target = rng.choice([1, 30, 100, 400, everything])
        plan = suggestCleanup(state, target)
        assert diskFiles(folder) == before

        def short(node):
            return node.path()[len(folder) + 1:]
        suggested = [short(s.node) for s in plan.suggestions]
        chosen, skipped, total = slowPlan(folder, files, target)
        assert suggested[:5] == chosen[:5]
        assert suggested == chosen
        assert [short(node) for node, reason in plan.skipped] == skipped
        assert plan.total == total == sum(len(files[name][0]) for name in suggested)
        assert plan.isReached == (total >= target)
        for content in {files[name][0] for name in files if files[name][0] != b""}:
            twins = [name for name in files if files[name][0] == content]
            assert len(twins) == 1 or any(name not in suggested for name in twins)
        for name in files:
            if name not in suggested:
                assert not any(used in suggested for used in files[name][2])

        if len(suggested) > 0:
            result = acceptSuggestions(state, plan, plan.suggestions)
            assert (result.moved, result.movedSize, result.problems) == (len(suggested), total, [])
            assert set(diskFiles(folder)) == {folder + "/" + n for n in files if n not in suggested}
            undoClean(state, len(suggested))
        assert diskFiles(folder) == before
        assert not canUndo(state)
