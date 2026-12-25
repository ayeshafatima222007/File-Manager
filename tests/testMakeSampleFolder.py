import os
import shutil
import time
import pytest

from tools.makeSampleFolder import makeSampleFolder, megabyte, monthSeconds


def makeFile(root, name, content):
    path = os.path.join(str(root), *name.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(content)


def readFile(root, name):
    with open(os.path.join(str(root), *name.split("/")), "rb") as f:
        return f.read()


def sizeOf(root, name):
    return os.path.getsize(os.path.join(str(root), *name.split("/")))


def ageInMonths(root, name):
    modified = os.path.getmtime(os.path.join(str(root), *name.split("/")))
    return (time.time() - modified) / monthSeconds


def snapshot(root):
    # Every file with its content and date, to see if anything changed
    result = []
    for folder, folderNames, fileNames in os.walk(str(root)):
        for name in fileNames:
            path = os.path.join(folder, name)
            with open(path, "rb") as f:
                result.append((path, f.read(), os.stat(path).st_mtime_ns))
    return sorted(result)


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "source"
    makeFile(folder, "Downloads/big_archive.zip", b"archive")
    makeFile(folder, "Downloads/old_setup.exe", b"setup")
    makeFile(folder, "Videos/movie.mp4", b"movie")
    makeFile(folder, "Videos/movie_copy.mp4", b"movie")
    makeFile(folder, "Videos/intro.mp4", b"intro")
    makeFile(folder, "Pictures/holiday.jpg", b"beach")
    makeFile(folder, "Pictures/IMG_0042_copy.jpg", b"beach")
    makeFile(folder, "Downloads/mixed/file_01.jpg", b"1")
    makeFile(folder, "Downloads/mixed/file_11.pdf", b"11")
    makeFile(folder, "Downloads/mixed/file_12.pdf", b"12")
    makeFile(folder, "Downloads/mixed/file_26.xyz", b"26")
    makeFile(folder, "code/main.py", b"import helper")
    return folder


@pytest.fixture
def smallSource(tmp_path):
    # No file that gets enlarged, so these tests stay fast
    folder = tmp_path / "small"
    makeFile(folder, "Pictures/holiday.jpg", b"beach")
    makeFile(folder, "code/main.py", b"import helper")
    return folder


@pytest.fixture
def target(tmp_path):
    folder = tmp_path / "target"
    yield folder
    # pytest keeps old tmp folders, and this one can be 200 MB
    shutil.rmtree(str(folder), ignore_errors=True)


# ---------------- the copy ----------------
def testSizesDatesAndContent(source, target):
    before = snapshot(source)
    assert makeSampleFolder(str(source), str(target)) == []

    assert sizeOf(target, "Downloads/big_archive.zip") == 60 * megabyte
    assert sizeOf(target, "Videos/movie.mp4") == 40 * megabyte
    assert sizeOf(target, "Videos/movie_copy.mp4") == 40 * megabyte
    assert sizeOf(target, "Downloads/old_setup.exe") == 35 * megabyte
    assert sizeOf(target, "Videos/intro.mp4") == 25 * megabyte
    assert sizeOf(target, "Pictures/holiday.jpg") == 5

    ages = [
        ("Downloads/old_setup.exe", 20),
        ("Downloads/big_archive.zip", 14),
        ("Videos/intro.mp4", 12),
        ("Videos/movie.mp4", 8),
        ("Videos/movie_copy.mp4", 8),
        ("Pictures/holiday.jpg", 6),
        ("Pictures/IMG_0042_copy.jpg", 6),
        ("Downloads/mixed/file_01.jpg", 1),
        ("Downloads/mixed/file_11.pdf", 11),
        ("Downloads/mixed/file_12.pdf", 0),
        ("Downloads/mixed/file_26.xyz", 2),
        ("code/main.py", 1),
    ]
    for name, months in ages:
        assert ageInMonths(target, name) == pytest.approx(months, abs=0.01), name

    # the old content is still at the start, and only zero bytes were added
    movie = readFile(target, "Videos/movie.mp4")
    assert movie == b"movie" + bytes(40 * megabyte - 5)
    assert movie == readFile(target, "Videos/movie_copy.mp4")

    assert snapshot(source) == before


def testRunningTwiceBuildsItAgain(smallSource, target):
    makeSampleFolder(str(smallSource), str(target))
    makeFile(target, "extra.txt", b"left over")
    makeFile(target, "code/main.py", b"changed")
    makeSampleFolder(str(smallSource), str(target))
    assert not os.path.exists(str(target / "extra.txt"))
    assert readFile(target, "code/main.py") == b"import helper"


def testMissingFilesAreSkippedAndReported(smallSource, target):
    missing = makeSampleFolder(str(smallSource), str(target))
    assert "Videos/movie.mp4" in missing
    assert "Pictures/holiday.jpg" not in missing
    assert len(missing) == 6
    assert not os.path.exists(str(target / "Videos"))      # nothing is invented
    assert ageInMonths(target, "Pictures/holiday.jpg") == pytest.approx(6, abs=0.01)


# ---------------- unsafe targets ----------------
def testTargetSameAsSourceRaises(smallSource):
    before = snapshot(smallSource)
    with pytest.raises(ValueError):
        makeSampleFolder(str(smallSource), str(smallSource))
    assert snapshot(smallSource) == before


def testTargetInsideSourceRaises(smallSource):
    before = snapshot(smallSource)
    with pytest.raises(ValueError):
        makeSampleFolder(str(smallSource), str(smallSource / "code"))
    assert snapshot(smallSource) == before


def testTargetContainingSourceRaises(smallSource, tmp_path):
    before = snapshot(smallSource)
    with pytest.raises(ValueError):
        makeSampleFolder(str(smallSource), str(tmp_path))
    assert snapshot(smallSource) == before


def testMissingSourceDoesNotDeleteTarget(tmp_path, target):
    makeFile(target, "keep.txt", b"keep")
    with pytest.raises(NotADirectoryError):
        makeSampleFolder(str(tmp_path / "nope"), str(target))
    assert readFile(target, "keep.txt") == b"keep"
