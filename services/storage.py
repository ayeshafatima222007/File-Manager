# Storage service: saves our data as JSON files in appData/ and loads it back.
# The rest of the app uses HashMap. A Python dict exists only here, at the moment of saving.

import json
import os

from algorithms.fileNames import nameProblem
from core.hashMap import HashMap
from services import fileSystem


def dataPath(fileName):
    # Full path of a data file. Only a plain name, so nothing is saved outside appData
    problem = nameProblem(fileName)
    if problem != "":
        raise ValueError("bad data file name: " + problem)
    return fileSystem.cleanPath(fileSystem.appDataFolder) + "/" + fileName


# ---------------- saving ----------------
def saveData(fileName, data):
    # Save data so that a crash at any moment leaves a complete file, old or new. O(n)
    path = dataPath(fileName)
    # everything that can go wrong with the data happens here, before any file is opened.
    # surrogatepass: Windows allows file names with half characters, plain UTF-8 does not
    text = json.dumps(toJson(data), ensure_ascii=False, indent=2)
    content = text.encode("utf-8", "surrogatepass")

    os.makedirs(fileSystem.appDataFolder, exist_ok=True)
    temporary = path + ".tmp"                        # same folder, so the swap is a rename
    try:
        with open(temporary, "wb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())                     # really on the disk before the swap
        os.replace(temporary, path)
    except BaseException:                            # also when the program is stopped
        if os.path.exists(temporary):
            os.remove(temporary)
        raise


def toJson(value):
    # Our structures -> what json can write. O(n) for n values
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    if isinstance(value, list):
        result = []
        for item in value:
            result.append(toJson(item))
        return result
    if isinstance(value, HashMap):
        result = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("a saved HashMap needs text keys, not " + repr(key))
            result[key] = toJson(item)
        return result
    raise TypeError("cannot save a value of type " + type(value).__name__)


# ---------------- loading ----------------
def loadData(fileName):
    # Returns (data, problem). O(n)
    # Missing file: (None, ""). Damaged file: it is put aside, and problem says why.
    # A file that cannot be opened (locked) raises: it is not damaged, and going on
    # with empty data would replace it at the next save
    path = dataPath(fileName)
    try:
        with open(path, "rb") as f:
            content = f.read()
    except FileNotFoundError:
        return None, ""
    try:
        text = content.decode("utf-8", "surrogatepass")
        return json.loads(text, object_pairs_hook=toHashMap), ""
    except (ValueError, RecursionError) as error:
        reason = str(error)
    brokenPath = freeBrokenPath(path)
    fileSystem.movePath(path, brokenPath)
    return None, fileName + " is damaged (" + reason + "). It was kept as " + brokenPath


def toHashMap(pairs):
    # json calls this for every object with its (key, value) pairs, inner objects first
    result = HashMap()
    for key, value in pairs:
        result.put(key, value)
    return result


def freeBrokenPath(path):
    # data.json.broken, then data.json.broken2, data.json.broken3 and so on
    candidate = path + ".broken"
    number = 2
    while fileSystem.pathExists(candidate):
        candidate = path + ".broken" + str(number)
        number += 1
    return candidate
