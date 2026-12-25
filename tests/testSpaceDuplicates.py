import os
import pytest

from features.spaceDuplicates import (
    findLargestFiles, groupBySize, findDuplicates, showRecoverableSpace,
    displaySpaceReport, DuplicateGroup,
)
from algorithms.treeTraversal import collectFiles
from services.appState import AppState
from services.fileHash import partialHash, fullHash, PARTIAL_BYTES


def makeFile(folder, name, content):
    path = os.path.join(str(folder), name)
    with open(path, "wb") as f:
        f.write(content)
    return path


def scanned(folder):
    state = AppState()
    state.scan(str(folder))
    return state


def paths(group):
    return sorted([n.name for n in group.files])


# ---------------- hashing ----------------
def testSameContentSameHashWhateverTheName(tmp_path):
    a = makeFile(tmp_path, "a.bin", b"hello world")
    b = makeFile(tmp_path, "totally_different_name.dat", b"hello world")
    assert fullHash(a) == fullHash(b)
    assert partialHash(a) == partialHash(b)


def testDifferentContentDifferentHash(tmp_path):
    a = makeFile(tmp_path, "a", b"hello world")
    b = makeFile(tmp_path, "b", b"hello worle")
    assert fullHash(a) != fullHash(b)


def testPartialHashOnlyLooksAtTheStart(tmp_path):
    start = b"s" * PARTIAL_BYTES
    a = makeFile(tmp_path, "a", start + b"AAAA")
    b = makeFile(tmp_path, "b", start + b"BBBB")
    assert partialHash(a) == partialHash(b)          # same start
    assert fullHash(a) != fullHash(b)                # different end


def testFullHashReadsAFileBiggerThanOneChunk(tmp_path):
    a = makeFile(tmp_path, "a", b"x" * (3 * 1024 * 1024 + 5))
    b = makeFile(tmp_path, "b", b"x" * (3 * 1024 * 1024 + 5))
    assert fullHash(a) == fullHash(b)


# ---------------- biggest files ----------------
def testLargestFilesBiggestFirst(tmp_path):
    for name, size in [("a", 5), ("b", 90), ("c", 20), ("d", 70), ("e", 1)]:
        makeFile(tmp_path, name, b"x" * size)
    state = scanned(tmp_path)
    top = findLargestFiles(state, 3)
    assert [n.name for n in top] == ["b", "d", "c"]


def testLargestFilesIgnoresFoldersAndHandlesBigK(tmp_path):
    (tmp_path / "sub").mkdir()
    makeFile(tmp_path / "sub", "x", b"x" * 10)
    makeFile(tmp_path, "y", b"x" * 3)
    state = scanned(tmp_path)
    assert [n.name for n in findLargestFiles(state, 50)] == ["x", "y"]
    assert findLargestFiles(state, 0) == []
    assert findLargestFiles(AppState(), 3) == []


def testLargestFilesMatchesAFullSort(tmp_path):
    sizes = [37, 5, 99, 12, 64, 8, 71, 20, 3, 88, 41]
    for i, size in enumerate(sizes):
        makeFile(tmp_path, "f" + str(i), b"x" * size)
    state = scanned(tmp_path)
    top = findLargestFiles(state, 4)
    assert [n.size for n in top] == sorted(sizes, reverse=True)[:4]


# ---------------- grouping by size ----------------
def testGroupBySize(tmp_path):
    makeFile(tmp_path, "a", b"xx")
    makeFile(tmp_path, "b", b"yy")
    makeFile(tmp_path, "c", b"zzz")
    state = scanned(tmp_path)
    groups = groupBySize(collectFiles(state.explorer.root))
    assert len(groups.get(2)) == 2
    assert len(groups.get(3)) == 1


# ---------------- duplicates ----------------
def testRenamedCopyIsFound(tmp_path):
    makeFile(tmp_path, "photo.jpg", b"pixels" * 100)
    makeFile(tmp_path, "holiday_copy.jpg", b"pixels" * 100)
    makeFile(tmp_path, "other.jpg", b"different content here")
    groups, unreadable = findDuplicates(scanned(tmp_path))
    assert len(groups) == 1
    assert paths(groups[0]) == ["holiday_copy.jpg", "photo.jpg"]
    assert unreadable == []


def testSameSizeDifferentContentIsNotADuplicate(tmp_path):
    makeFile(tmp_path, "a.bin", b"A" * 50)
    makeFile(tmp_path, "b.bin", b"B" * 50)
    groups, _ = findDuplicates(scanned(tmp_path))
    assert groups == []


def testSameStartDifferentEndIsNotADuplicate(tmp_path):
    start = b"s" * PARTIAL_BYTES
    makeFile(tmp_path, "a.bin", start + b"AAAA")
    makeFile(tmp_path, "b.bin", start + b"BBBB")
    groups, _ = findDuplicates(scanned(tmp_path))
    assert groups == []


def testBigIdenticalFilesAreFound(tmp_path):
    big = b"z" * (PARTIAL_BYTES * 3 + 7)
    makeFile(tmp_path, "movie.mp4", big)
    makeFile(tmp_path, "movie_copy.mp4", big)
    groups, _ = findDuplicates(scanned(tmp_path))
    assert len(groups) == 1
    assert groups[0].size == len(big)


def testEmptyFilesAreNotReported(tmp_path):
    makeFile(tmp_path, "empty1", b"")
    makeFile(tmp_path, "empty2", b"")
    groups, _ = findDuplicates(scanned(tmp_path))
    assert groups == []


def testThreeCopiesAndRecoverableSpace(tmp_path):
    for name in ["a", "b", "c"]:
        makeFile(tmp_path, name, b"same" * 25)             # 100 bytes each
    makeFile(tmp_path, "x", b"pair" * 10)                   # 40 bytes
    makeFile(tmp_path, "y", b"pair" * 10)
    groups, _ = findDuplicates(scanned(tmp_path))
    assert len(groups) == 2
    assert groups[0].wastedSpace() == 200                   # biggest waste first
    assert groups[1].wastedSpace() == 40
    assert showRecoverableSpace(groups) == 240


def testTwoSeparateGroupsOfTheSameSize(tmp_path):
    makeFile(tmp_path, "a1", b"A" * 30)
    makeFile(tmp_path, "a2", b"A" * 30)
    makeFile(tmp_path, "b1", b"B" * 30)
    makeFile(tmp_path, "b2", b"B" * 30)
    groups, _ = findDuplicates(scanned(tmp_path))
    assert len(groups) == 2
    assert sorted([paths(g)[0] for g in groups]) == ["a1", "b1"]


def testDuplicatesInDifferentFolders(tmp_path):
    (tmp_path / "one").mkdir()
    (tmp_path / "two").mkdir()
    makeFile(tmp_path / "one", "same.txt", b"hello there")
    makeFile(tmp_path / "two", "same.txt", b"hello there")
    groups, _ = findDuplicates(scanned(tmp_path))
    assert len(groups) == 1
    assert {n.parent.name for n in groups[0].files} == {"one", "two"}


def testFilesOfDifferentSizesAreNeverHashed(tmp_path):
    makeFile(tmp_path, "a", b"x" * 10)
    makeFile(tmp_path, "b", b"x" * 11)
    makeFile(tmp_path, "c", b"x" * 12)
    calls = []

    def spyPartial(path):
        calls.append(path)
        return partialHash(path)

    groups, _ = findDuplicates(scanned(tmp_path), partialHasher=spyPartial)
    assert groups == []
    assert calls == []


def testFullHashIsSkippedWhenTheStartsDiffer(tmp_path):
    big = PARTIAL_BYTES * 2
    makeFile(tmp_path, "a", b"A" * big)
    makeFile(tmp_path, "b", b"B" * big)
    wholeCalls = []

    def spyFull(path):
        wholeCalls.append(path)
        return fullHash(path)

    groups, _ = findDuplicates(scanned(tmp_path), fullHasher=spyFull)
    assert groups == []
    assert wholeCalls == []


def testSmallFilesNeedNoFullHash(tmp_path):
    makeFile(tmp_path, "a", b"tiny same")
    makeFile(tmp_path, "b", b"tiny same")
    wholeCalls = []

    def spyFull(path):
        wholeCalls.append(path)
        return fullHash(path)

    groups, _ = findDuplicates(scanned(tmp_path), fullHasher=spyFull)
    assert len(groups) == 1
    assert wholeCalls == []


def testUnreadableFileIsReportedNotCrashed(tmp_path):
    makeFile(tmp_path, "a", b"same text")
    makeFile(tmp_path, "b", b"same text")
    makeFile(tmp_path, "c", b"same text")

    def failOnB(path):
        if path.endswith("/b"):
            raise PermissionError("locked")
        return partialHash(path)

    groups, unreadable = findDuplicates(scanned(tmp_path), partialHasher=failOnB)
    assert len(unreadable) == 1 and unreadable[0].endswith("/b")
    assert len(groups) == 1
    assert paths(groups[0]) == ["a", "c"]


def testDuplicateGroupWaste():
    g = DuplicateGroup(100, ["x", "y", "z"])
    assert g.wastedSpace() == 200


def testNoFolderScannedGivesNothing():
    groups, unreadable = findDuplicates(AppState())
    assert groups == [] and unreadable == []


# ---------------- report ----------------
def testReportText(tmp_path):
    makeFile(tmp_path, "a.bin", b"copy" * 1000)
    makeFile(tmp_path, "b.bin", b"copy" * 1000)
    makeFile(tmp_path, "small.txt", b"hi")
    state = scanned(tmp_path)
    groups, _ = findDuplicates(state)
    text = "\n".join(displaySpaceReport(state, 2, groups))
    assert "Biggest files:" in text
    assert "2 copies of" in text
    assert "You can recover" in text


def testReportWithoutDuplicates(tmp_path):
    makeFile(tmp_path, "a", b"one")
    state = scanned(tmp_path)
    text = "\n".join(displaySpaceReport(state, 2, []))
    assert "No duplicate files found." in text


# ---------------- the project's own sample folder ----------------
def testOnTheSampleFolder():
    here = os.path.dirname(os.path.abspath(__file__))
    sample = os.path.join(here, "..", "sample_folder")
    if not os.path.isdir(sample):
        pytest.skip("sample_folder not found")
    state = scanned(sample)
    groups, unreadable = findDuplicates(state)
    found = [paths(g) for g in groups]
    assert ["movie.mp4", "movie_copy.mp4"] in found
    assert ["IMG_0042_copy.jpg", "holiday.jpg"] in found
    # same size as holiday.jpg but different content, and the two empty files: not duplicates
    for names in found:
        assert "other_same_size.jpg" not in names
        assert "empty1.jpg" not in names
    assert unreadable == []
