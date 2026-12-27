# The rules of section 2 of the plan: the core logic uses only our own structures and our own sorts.
# Python's ast module reads the code. No file is run. A dict is allowed here: tests are not core logic.

import ast
import os

import pytest

project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
coreFolders = ["core", "algorithms", "features"]
ownPackages = ["core", "algorithms", "features", "services"]
bannedNames = ["dict", "set", "frozenset", "sorted"]
bannedParts = {ast.Dict: "a dict {...}", ast.DictComp: "a dict comprehension",
               ast.Set: "a set {...}", ast.SetComp: "a set comprehension"}

# The only import from outside. unquote turns %20 in a link into a space. It is not a data structure
allowedImport = ("algorithms/linkFinder.py", "urllib.parse", "unquote")


def findProblems(text, fileName):
    # A list of (line, what) for everything that is not allowed in this code
    problems = []
    for part in ast.walk(ast.parse(text)):
        if type(part) in bannedParts:
            problems.append((part.lineno, bannedParts[type(part)]))
        elif isinstance(part, ast.Name) and part.id in bannedNames:
            problems.append((part.lineno, part.id))
        elif isinstance(part, ast.Attribute) and part.attr == "sort":
            problems.append((part.lineno, ".sort"))
        elif isinstance(part, ast.Import):
            for name in part.names:
                if name.name.split(".")[0] not in ownPackages:
                    problems.append((part.lineno, "import " + name.name))
        elif isinstance(part, ast.ImportFrom):
            for name in part.names:
                if not isAllowed(part, name.name, fileName):
                    problems.append((part.lineno, "import from " + str(part.module)))
    return sorted(problems)


def isAllowed(part, name, fileName):
    if part.level > 0:                               # "from . import x" stays in the same package
        return True
    return part.module.split(".")[0] in ownPackages or (fileName, part.module, name) == allowedImport


def coreFiles():
    # Every Python file of the three folders, also in subfolders
    result = []
    for folder in coreFolders:
        for place, folders, names in os.walk(os.path.join(project, folder)):
            for name in names:
                if name.endswith(".py"):
                    path = os.path.relpath(os.path.join(place, name), project)
                    result.append(path.replace("\\", "/"))
    return sorted(result)


def readCode(fileName):
    with open(os.path.join(project, fileName), encoding="utf-8") as f:
        return f.read()


def testTheCoreLogicFollowsTheRules():
    lines = []
    for fileName in coreFiles():
        for line, what in findProblems(readCode(fileName), fileName):
            lines.append(fileName + ":" + str(line) + "   " + what)
    assert lines == [], "not allowed in the core logic:\n" + "\n".join(lines)


def testAllThreeFoldersAreRead():
    # A wrong path would find no file, and then the test above would check nothing
    files = coreFiles()
    for fileName in ["core/hashMap.py", "algorithms/mergeSort.py", "features/organizer.py", allowedImport[0]]:
        assert fileName in files


@pytest.mark.parametrize("code, what", [
    ("x = dict()", "dict"),
    ("x = dict", "dict"),                            # also without a call
    ("x = {}", "a dict {...}"),
    ("x = {'a': 1}", "a dict {...}"),
    ("x = {a: 1 for a in y}", "a dict comprehension"),
    ("x = set()", "set"),
    ("x = {1, 2}", "a set {...}"),
    ("x = {a for a in y}", "a set comprehension"),
    ("x = frozenset(y)", "frozenset"),
    ("x = sorted(y)", "sorted"),
    ("y.sort()", ".sort"),
    ("y.sort(key=len)", ".sort"),
    ("import os", "import os"),
    ("import core.stack, heapq", "import heapq"),
    ("import collections.abc", "import collections.abc"),
    ("from collections import deque", "import from collections"),
    ("from bisect import insort", "import from bisect"),
    ("from ui.theme import Colors", "import from ui.theme"),
    ("import coreTools", "import coreTools"),        # only the start of the name is right
    ("from urllib.parse import unquote", "import from urllib.parse"),
])
def testEveryForbiddenThingIsFound(code, what):
    # In line 3 and inside a function, so the line number is checked too
    text = "# a comment\ndef work(y):\n    " + code + "\n"
    assert findProblems(text, "features/made.py") == [(3, what)]


def testAllForbiddenThingsInOneText():
    text = "import os\nx = {}\ny = {1}\nz = sorted(x)\nz.sort()\nfrom heapq import heappush\n"
    assert [line for line, what in findProblems(text, "core/made.py")] == [1, 2, 3, 4, 5, 6]


def testAllowedCodeIsNotReported():
    # These words are only a part of a name, a text or a comment
    text = ("from core.hashMap import HashMap\nfrom services import fileSystem\nfrom . import stack\n"
            "import algorithms.mergeSort\n"
            "items = [n for n in range(3)]     # like sorted(items) or a dict\n"
            "settings = 'set() and dict()'\nmergeSort(items, None)\nitems.append(1)\n")
    assert findProblems(text, "features/made.py") == []


def testTheExceptionIsOnlyForUnquoteInLinkFinder():
    line = "from urllib.parse import unquote\n"
    assert findProblems(line, allowedImport[0]) == []
    assert findProblems(line, "features/organizer.py") == [(1, "import from urllib.parse")]
    assert findProblems("from urllib.parse import quote\n", allowedImport[0]) == [(1, "import from urllib.parse")]
    assert findProblems("import urllib.parse\n", allowedImport[0]) == [(1, "import urllib.parse")]


def testUnquoteIsStillOnlyUsedForLinks():
    # One import and one call, inside cleanTarget
    tree = ast.parse(readCode(allowedImport[0]))
    uses = [part for part in ast.walk(tree) if isinstance(part, ast.Name) and part.id == "unquote"]
    functions = [part for part in tree.body if isinstance(part, ast.FunctionDef) and part.name == "cleanTarget"]
    assert len(uses) == 1 and len(functions) == 1
    assert uses[0] in list(ast.walk(functions[0]))
