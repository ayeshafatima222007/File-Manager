import os
import pytest

from core.hashMap import HashMap
from core.linkedList import DoublyLinkedList
from services import fileSystem, storage
from services.storage import loadData, saveData


@pytest.fixture(autouse=True)
def appData(tmp_path, monkeypatch):
    # No test here may ever reach the real appData
    folder = tmp_path / "appData"
    monkeypatch.setattr(fileSystem, "appDataFolder", str(folder))
    return folder


def makeMap(*pairs):
    result = HashMap()
    for key, value in pairs:
        result.put(key, value)
    return result


def writeRaw(folder, name, content):
    os.makedirs(str(folder), exist_ok=True)
    (folder / name).write_bytes(content)


# ---------------- save and load ----------------
def testSimpleValuesComeBack():
    for value in ["text", "", 0, -5, 2.5, True, False, None, [], [1, "a", None, [True]]]:
        saveData("data.json", value)
        data, problem = loadData("data.json")
        assert data == value
        assert type(data) is type(value)
        assert problem == ""


def testNestedHashMapsComeBack():
    item = makeMap(("id", 1), ("name", "a.txt"), ("isFolder", False), ("size", 2.5), ("note", None))
    saveData("bin.json", makeMap(("nextId", 2), ("items", [item, HashMap()]), ("inner", makeMap(("a", item)))))
    data, problem = loadData("bin.json")
    assert problem == ""
    assert isinstance(data, HashMap) and data.size == 3
    assert data.get("nextId") == 2
    first = data.get("items")[0]
    assert isinstance(first, HashMap) and first.size == 5
    assert first.get("name") == "a.txt"
    assert first.get("isFolder") is False
    assert first.get("size") == 2.5
    assert first.contains("note") and first.get("note") is None
    assert isinstance(data.get("items")[1], HashMap) and data.get("items")[1].size == 0
    assert data.get("inner").get("a").get("id") == 1


def testSaveCreatesTheFolderAndLeavesNoTemporaryFile(appData):
    assert not appData.exists()
    saveData("data.json", [1])
    saveData("data.json", [2])
    assert os.listdir(str(appData)) == ["data.json"]
    assert loadData("data.json") == ([2], "")


def testUrduAndAccentsAreWrittenAsUtf8(appData):
    name = "\u0631\u067e\u0648\u0631\u0679 caf\u00e9.pdf"
    saveData("data.json", makeMap((name, name)))
    assert name.encode("utf-8") in (appData / "data.json").read_bytes()
    assert loadData("data.json")[0].get(name) == name


def testBrokenWindowsNameComesBack():
    # Windows allows half of a two-part character in a file name
    saveData("data.json", ["a\ud800.txt"])
    assert loadData("data.json") == (["a\ud800.txt"], "")


# ---------------- refused data ----------------
def testRefusedDataLeavesTheOldFile(appData):
    saveData("data.json", ["old"])
    for bad in [makeMap((1, "a")), [makeMap(("x", makeMap((2, "b"))))], {"a": 1}, (1, 2), b"bytes",
                object(), DoublyLinkedList(), [[{1, 2}]]]:
        with pytest.raises(TypeError):
            saveData("data.json", bad)
    assert loadData("data.json") == (["old"], "")
    assert os.listdir(str(appData)) == ["data.json"]


def testRefusedDataCreatesNothing(appData):
    with pytest.raises(TypeError):
        saveData("data.json", makeMap((1, "a")))
    assert not appData.exists()


def testFileNameMustBeAPlainName(appData):
    for name in ["", "..", "../data.json", "x/data.json", "x\\data.json", "C:data.json"]:
        with pytest.raises(ValueError):
            saveData(name, [1])
        with pytest.raises(ValueError):
            loadData(name)
    assert not appData.exists()


# ---------------- failed save ----------------
def testFailedSwapKeepsTheOldFile(appData, monkeypatch):
    saveData("data.json", ["old"])

    def fakeReplace(old, new):
        raise PermissionError("in use")
    monkeypatch.setattr(storage.os, "replace", fakeReplace)
    with pytest.raises(PermissionError):
        saveData("data.json", ["new"])
    assert loadData("data.json") == (["old"], "")
    assert os.listdir(str(appData)) == ["data.json"]


def testFailedWriteKeepsTheOldFile(appData, monkeypatch):
    saveData("data.json", ["old"])

    def fakeSync(number):
        raise OSError("disk full")
    monkeypatch.setattr(storage.os, "fsync", fakeSync)
    with pytest.raises(OSError):
        saveData("data.json", ["new"])
    assert loadData("data.json") == (["old"], "")
    assert os.listdir(str(appData)) == ["data.json"]


def testHalfWrittenFileFromACrashIsIgnored(appData):
    # A crash leaves the temporary file behind. The real file is still the old one
    saveData("data.json", ["old"])
    writeRaw(appData, "data.json.tmp", b'["ne')
    assert loadData("data.json") == (["old"], "")
    saveData("data.json", ["new"])
    assert loadData("data.json") == (["new"], "")
    assert os.listdir(str(appData)) == ["data.json"]


# ---------------- missing and damaged files ----------------
def testMissingFile(appData):
    assert loadData("data.json") == (None, "")
    assert not appData.exists()


def testDamagedFilesAreKept(appData):
    # half a file, nothing, not UTF-8, zeros after a power cut, far too deep
    damaged = [b'{"a": [1, 2', b"", b'"\xff\xfe"', b"\x00" * 20, b"[" * 200000]
    names = ["data.json.broken"]
    for number in range(2, len(damaged) + 1):
        names.append("data.json.broken" + str(number))
    for i in range(len(damaged)):
        writeRaw(appData, "data.json", damaged[i])
        data, problem = loadData("data.json")
        assert data is None
        assert names[i] in problem
        assert loadData("data.json") == (None, "")   # it was moved away
    assert sorted(os.listdir(str(appData))) == names
    for i in range(len(damaged)):
        assert (appData / names[i]).read_bytes() == damaged[i]


def testSavingWorksAfterADamagedFile(appData):
    writeRaw(appData, "data.json", b"{")
    loadData("data.json")
    saveData("data.json", ["new"])
    assert loadData("data.json") == (["new"], "")
    assert (appData / "data.json.broken").read_bytes() == b"{"


def testFileThatCannotBeOpenedIsNotTreatedAsMissing(appData, monkeypatch):
    saveData("data.json", ["old"])

    def fakeOpen(path, mode):
        raise PermissionError("in use")
    monkeypatch.setattr(storage, "open", fakeOpen, raising=False)
    with pytest.raises(PermissionError):
        loadData("data.json")
    assert os.listdir(str(appData)) == ["data.json"]
