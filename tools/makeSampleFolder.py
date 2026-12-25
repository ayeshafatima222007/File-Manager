# Makes demo_folder: a copy of sample_folder with realistic sizes and dates.
# Git does not keep file dates, and the files in sample_folder are small, so the demo
# uses this copy. sample_folder itself is never changed.
# Run it with: python tools/makeSampleFolder.py

import os
import shutil
import time

megabyte = 1024 * 1024
monthSeconds = 30 * 24 * 60 * 60     # one month is counted as 30 days
normalAge = 1                        # months, for every file not named below
mixedFolder = "Downloads/mixed"

# (file, age in months, size in MB). Size 0 means keep the size it has
specialFiles = [
    ("Downloads/old_setup.exe", 20, 35),
    ("Downloads/big_archive.zip", 14, 60),
    ("Videos/intro.mp4", 12, 25),
    ("Videos/movie.mp4", 8, 40),
    ("Videos/movie_copy.mp4", 8, 40),
    ("Pictures/holiday.jpg", 6, 0),
    ("Pictures/IMG_0042_copy.jpg", 6, 0),
]


def isSameOrInside(path, folder):
    # True if path is folder itself or somewhere inside it
    if path == folder:
        return True
    if not folder.endswith(os.sep):
        folder = folder + os.sep
    return path.startswith(folder)


def checkSafe(source, target):
    # target gets deleted, so it must not touch source in any way
    if not os.path.isdir(source):
        raise NotADirectoryError(str(source) + " is not a folder")
    # realpath follows links, normcase ignores capital letters on Windows
    realSource = os.path.normcase(os.path.realpath(source))
    realTarget = os.path.normcase(os.path.realpath(target))
    if isSameOrInside(realTarget, realSource):
        raise ValueError("target is the source folder or is inside it")
    if isSameOrInside(realSource, realTarget):
        raise ValueError("target contains the source folder")


def enlarge(path, size):
    # Add zero bytes at the end until the file has this size. Never makes it smaller
    if os.path.getsize(path) < size:
        os.truncate(path, size)


def setAge(path, months, now):
    # Set the modified date to this many months before now
    modified = now - months * monthSeconds
    os.utime(path, (modified, modified))


def mixedAge(name):
    # file_01.jpg -> 1 month, file_11.pdf -> 11, file_12.pdf -> 0, and so on
    digits = ""
    for letter in os.path.splitext(name)[0]:
        if letter in "0123456789":
            digits = digits + letter
    if digits == "":
        return normalAge
    return int(digits) % 12


def makeSampleFolder(source, target):
    # Build target again from source. Returns the special files that source does not have.
    # O(n) for n files, plus the bytes copied
    checkSafe(source, target)
    if os.path.exists(target):
        shutil.rmtree(target)
    # copyfile leaves out the read-only mark, which would stop the next delete
    shutil.copytree(source, target, copy_function=shutil.copyfile)

    now = time.time()
    mixedPath = os.path.join(target, *mixedFolder.split("/"))
    for folder, folderNames, fileNames in os.walk(target):
        for name in fileNames:
            age = mixedAge(name) if folder == mixedPath else normalAge
            setAge(os.path.join(folder, name), age, now)

    missing = []
    for name, age, size in specialFiles:
        path = os.path.join(target, *name.split("/"))
        if not os.path.isfile(path):
            missing.append(name)
            continue
        enlarge(path, size * megabyte)
        setAge(path, age, now)       # after enlarge, because enlarge changes the date
    return missing


def folderSize(path):
    # Total bytes of all files inside path. O(n)
    total = 0
    for folder, folderNames, fileNames in os.walk(path):
        for name in fileNames:
            total += os.path.getsize(os.path.join(folder, name))
    return total


def main():
    # The paths are fixed on purpose, so this can never delete a real folder
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target = os.path.join(project, "demo_folder")
    missing = makeSampleFolder(os.path.join(project, "sample_folder"), target)
    print("Demo folder made at: " + target)
    print("Total size: " + str(round(folderSize(target) / megabyte, 1)) + " MB")
    for name in missing:
        print("Warning, not in sample_folder: " + name)


if __name__ == "__main__":
    main()
