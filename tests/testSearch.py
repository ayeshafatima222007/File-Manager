import os
import pytest

from algorithms.treeTraversal import collectNodes
from core.tree import TreeNode
from features.search import (
    searchByPrefix, searchByType, filterByType, searchByPrefixAndType,
    searchContains, formatResults,
)
from services.appState import AppState


def makeFile(folder, name, size=1):
    with open(os.path.join(str(folder), name), "wb") as f:
        f.write(b"x" * size)


@pytest.fixture
def state(tmp_path):
    # root
    #   Report.pdf, report_final.pdf, reprint_notes.txt, photo.JPG, notes
    #   Reports/            (a folder)
    #     report_2024.pdf
    #     notes.txt
    #   other/
    #     notes.txt
    for name in ["Report.pdf", "report_final.pdf", "reprint_notes.txt", "photo.JPG", "notes"]:
        makeFile(tmp_path, name, 10)
    reports = tmp_path / "Reports"
    reports.mkdir()
    makeFile(reports, "report_2024.pdf", 20)
    makeFile(reports, "notes.txt", 5)
    other = tmp_path / "other"
    other.mkdir()
    makeFile(other, "notes.txt", 7)
    s = AppState()
    s.scan(str(tmp_path))
    return s


def names(nodes):
    return [n.name for n in nodes]


# ---------------- building the indexes ----------------
def testIndexesCoverEveryNodeExceptTheRoot(state):
    everything = collectNodes(state.explorer.root)
    assert state.nameIndex.size == len(everything) - 1


def testExtensionMap(state):
    assert len(state.extMap.get(".pdf")) == 3
    assert len(state.extMap.get(".txt")) == 3
    assert len(state.extMap.get(".jpg")) == 1
    assert len(state.extMap.get("")) == 1            # the file called "notes"


# ---------------- search by prefix ----------------
def testPrefixFindsFilesAndFolders(state):
    found = names(searchByPrefix(state, "rep"))
    assert sorted(found) == sorted(["Report.pdf", "Reports", "report_2024.pdf",
                                    "report_final.pdf", "reprint_notes.txt"])


def testPrefixIsCaseInsensitive(state):
    assert names(searchByPrefix(state, "REP")) == names(searchByPrefix(state, "rep"))
    assert names(searchByPrefix(state, "PhOtO")) == ["photo.JPG"]


def testPrefixResultsAreAlphabetical(state):
    keys = [n.name.lower() for n in searchByPrefix(state, "rep")]
    assert keys == sorted(keys)


def testPrefixWithNothingTypedOrNoMatch(state):
    assert searchByPrefix(state, "") == []
    assert searchByPrefix(state, "   ") == []
    assert searchByPrefix(state, "zzz") == []


def testPrefixDoesNotFindTheMiddleOfAName(state):
    # a trie-style limit: "final" is inside report_final.pdf but does not start it
    assert searchByPrefix(state, "final") == []


def testSameNameInTwoFoldersReturnsBoth(state):
    found = searchByPrefix(state, "notes.txt")
    assert len(found) == 2
    assert {n.parent.name for n in found} == {"Reports", "other"}


# ---------------- search by type ----------------
def testSearchByTypeAcceptsDifferentSpellings(state):
    a = names(searchByType(state, ".pdf"))
    assert sorted(a) == ["Report.pdf", "report_2024.pdf", "report_final.pdf"]
    assert names(searchByType(state, "pdf")) == a
    assert names(searchByType(state, "PDF")) == a


def testSearchByTypeIsCaseInsensitiveOnTheFileName(state):
    assert names(searchByType(state, "jpg")) == ["photo.JPG"]


def testSearchByTypeNoMatch(state):
    assert searchByType(state, "exe") == []


def testSearchByTypeReturnsACopy(state):
    result = searchByType(state, "pdf")
    result.append("junk")
    assert len(searchByType(state, "pdf")) == 3


# ---------------- prefix plus type filter ----------------
def testPrefixThenTypeFilter(state):
    both = searchByPrefixAndType(state, "rep", "pdf")
    assert sorted(names(both)) == ["Report.pdf", "report_2024.pdf", "report_final.pdf"]
    assert all(not n.isFolder for n in both)           # the Reports folder is filtered out


def testFilterWithEmptyTypeKeepsEverything(state):
    nodes = searchByPrefix(state, "rep")
    assert filterByType(nodes, "") == nodes


# ---------------- contains ----------------
def testContainsFindsTheMiddleOfAName(state):
    assert names(searchContains(state, "final")) == ["report_final.pdf"]
    assert searchContains(state, "") == []
    assert searchContains(state, "FINAL") == searchContains(state, "final")


# ---------------- showing results ----------------
def testFormatResults(state):
    lines = formatResults(searchByPrefix(state, "reports"))
    assert len(lines) == 1
    assert lines[0].startswith("[folder] ")
    lines = formatResults(searchByPrefix(state, "photo"))
    assert lines[0].endswith("10 B")


# ---------------- staying right after changes ----------------
def testAfterRemovingAFile(state):
    node = state.explorer.root.findChild("report_final.pdf")
    state.explorer.root.removeChild(node)
    state.onRemoved(node)
    assert "report_final.pdf" not in names(searchByPrefix(state, "rep"))
    assert "report_final.pdf" not in names(searchByType(state, "pdf"))
    assert searchContains(state, "final") == []


def testAfterRemovingAFolderItsContentsDisappear(state):
    folder = state.explorer.root.findChild("Reports")
    state.explorer.root.removeChild(folder)
    state.onRemoved(folder)
    assert "report_2024.pdf" not in names(searchByType(state, "pdf"))
    assert names(searchByPrefix(state, "notes.txt")) == ["notes.txt"]
    assert len(searchByPrefix(state, "notes.txt")) == 1


def testAfterAddingAFile(state):
    newFile = TreeNode("report_new.pdf", size=3)
    state.explorer.root.addChild(newFile)
    state.onAdded(newFile)
    assert "report_new.pdf" in names(searchByPrefix(state, "rep"))
    assert newFile in searchByType(state, "pdf")


def testAfterRenaming(state):
    node = state.explorer.root.findChild("photo.JPG")
    old = node.name
    node.name = "holiday.png"
    state.onRenamed(node, old)
    assert searchByPrefix(state, "photo") == []
    assert names(searchByPrefix(state, "holi")) == ["holiday.png"]
    assert searchByType(state, "jpg") == []
    assert names(searchByType(state, "png")) == ["holiday.png"]


def testAfterMovingAFileSearchStillFindsIt(state):
    node = state.explorer.root.findChild("report_final.pdf")
    oldParent = node.parent
    oldParent.removeChild(node)
    other = state.explorer.root.findChild("other")
    other.addChild(node)
    state.onMoved(node, oldParent)
    found = searchByPrefix(state, "report_final")
    assert found == [node]
    assert found[0].parent is other


def testFolderSizesAreRefreshedByTheHooks(state):
    before = state.explorer.root.size
    node = state.explorer.root.findChild("report_final.pdf")
    state.explorer.root.removeChild(node)
    state.onRemoved(node)
    assert state.explorer.root.size == before - 10


def testRescanningBuildsFreshIndexes(state, tmp_path):
    makeFile(tmp_path, "brandnew.txt", 1)
    state.scan(str(tmp_path))
    assert names(searchByPrefix(state, "brand")) == ["brandnew.txt"]


# ---------------- the project's own sample folder ----------------
def testOnTheSampleFolder():
    here = os.path.dirname(os.path.abspath(__file__))
    sample = os.path.join(here, "..", "sample_folder")
    if not os.path.isdir(sample):
        pytest.skip("sample_folder not found")
    s = AppState()
    s.scan(sample)
    assert names(searchByPrefix(s, "rep")) == [
        "report.pdf", "report_2024.pdf", "report_final.pdf", "reprint_notes.txt"]
    assert names(searchByPrefixAndType(s, "rep", ".pdf")) == [
        "report.pdf", "report_2024.pdf", "report_final.pdf"]
    assert len(searchByType(s, "pdf")) >= 3
