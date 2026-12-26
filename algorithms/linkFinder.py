# Finds links in the text of a file: imports in Python, src and href in HTML, and links in Markdown.
# These functions only get a text and give back a list of targets, exactly as they are written.
# They know nothing about the disk, so they cannot say if a target exists.
# Each one goes through the text from front to back, so all are O(n) for n characters.

from urllib.parse import unquote         # only turns %20 and so on into characters

from algorithms.mergeSort import mergeSort
from core.hashMap import HashMap

linkNames = ["src", "href"]


class FoundLink:
    def __init__(self, position, target):
        self.position = position         # where it is in the text
        self.target = target


def withoutRepeats(targets):
    # Each target once, in the same order. Empty ones are dropped. O(k) for k targets
    seen = HashMap()
    result = []
    for target in targets:
        if target != "" and not seen.contains(target):
            seen.put(target, True)
            result.append(target)
    return result


# ---------------- Python ----------------
def pythonImports(text):
    # The module names from simple import lines. O(n)
    names = []
    for line in text.splitlines():
        line = line.split("#")[0]                            # drop the comment
        line = line.replace("(", " ").replace(")", " ")      # from . import (a, b)
        for statement in line.split(";"):                    # import a; import b
            for name in importedNames(statement):
                names.append(name)
    return withoutRepeats(names)


def importedNames(statement):
    # The module names of one statement, or an empty list if it is not an import
    words = statement.split()
    if len(words) >= 2 and words[0] == "import":
        return namesInList(statement.strip()[len("import"):])       # import a, b as c
    # 3 words are enough: after "from helper import (" the names can be on the next lines
    if len(words) >= 3 and words[0] == "from" and words[2] == "import":
        module = words[1]
        if module == ".":                                    # from . import a, b
            return namesInList(statement.split("import", 1)[1])
        if module.startswith(".."):
            return []                                        # this is the folder above, not ours
        if module.startswith("."):                           # from .helper import x
            module = module[1:]
        return namesInList(module)                           # from helper import x
    return []


def namesInList(text):
    # "helper.tools as t, b" -> helper, b
    names = []
    for part in text.split(","):
        words = part.split()
        if len(words) == 0:
            continue
        name = words[0].split(".")[0]                        # only the first part counts
        if name.isidentifier():                              # not * or other signs
            names.append(name)
    return names


# ---------------- HTML ----------------
def webLinks(text):
    # The values of src and href. O(n)
    return targetsOf(findWebLinks(withoutComments(text)))


def withoutComments(text):
    # The text without <!-- ... -->. A comment that never ends is kept: a warning too many is
    # better than a missing one. O(n)
    parts = []
    position = 0
    while True:
        start = text.find("<!--", position)
        # + 2, because <!--> is a complete, empty comment
        end = text.find("-->", start + 2) if start >= 0 else -1
        if end < 0:
            parts.append(text[position:])
            return "".join(parts)
        parts.append(text[position:start] + " ")             # the space keeps the words apart
        position = end + len("-->")


def findWebLinks(text):
    # Go from one = to the next. Look at the name before it and the quotes after it
    found = []
    equals = text.find("=")
    while equals >= 0:
        if isLinkName(text, equals):
            start = equals + 1
            while start < len(text) and text[start].isspace():
                start += 1
            if start < len(text) and (text[start] == '"' or text[start] == "'"):
                end = text.find(text[start], start + 1)      # the same kind of quote closes it
                if end >= 0:
                    found.append(FoundLink(start, text[start + 1:end]))
        equals = text.find("=", equals + 1)
    return found


def isLinkName(text, equals):
    # True if the name before this = is exactly src or href, in any capital letters
    end = equals
    while end > 0 and text[end - 1].isspace():
        end -= 1
    for name in linkNames:
        start = end - len(name)
        if start >= 0 and text[start:end].lower() == name:
            # data-src and xlink:href only end with it, so look at the letter before
            return start == 0 or not isNameLetter(text[start - 1])
    return False


def isNameLetter(letter):
    return letter.isalnum() or letter in "-_:."


# ---------------- Markdown ----------------
def markdownLinks(text):
    # The targets of [text](target) and ![text](target), and the web links, in the order of
    # the text. O(n + k log k) for k links, because of the sort by position
    text = withoutComments(text)
    found = findMarkdownLinks(text) + findWebLinks(text)
    return targetsOf(mergeSort(found, positionOf))


def findMarkdownLinks(text):
    # Go from one ]( to the next, and read the target behind it
    found = []
    position = text.find("](")
    while position >= 0:
        start = position + 2
        while start < len(text) and text[start].isspace():
            start += 1
        if start < len(text) and text[start] == "<":
            start += 1
            end = endOfAngleTarget(text, start)
            isGood = end < len(text) and text[end] == ">"
        else:
            end = endOfPlainTarget(text, start)
            isGood = True
        if isGood:
            found.append(FoundLink(position, text[start:end]))
        # go on behind the target, so no part of the text is read again and again
        position = text.find("](", end)
    return found


def endOfAngleTarget(text, position):
    # <target with spaces> ends at the > on the same line
    while position < len(text) and text[position] != ">" and text[position] != "\n":
        position += 1
    return position


def endOfPlainTarget(text, position):
    # Ends at a space (a title can follow) or at the closing bracket.
    # Brackets inside the target are counted: [a](report_(1).md)
    openBrackets = 0
    while position < len(text) and not text[position].isspace():
        if text[position] == "(":
            openBrackets += 1
        elif text[position] == ")":
            if openBrackets == 0:
                return position
            openBrackets -= 1
        position += 1
    return position


def positionOf(link):
    return link.position


def targetsOf(found):
    targets = []
    for link in found:
        targets.append(link.target)
    return withoutRepeats(targets)


# ---------------- from a target to a path ----------------
def cleanTarget(target):
    # The plain relative path of a web or Markdown target: "a%20b.md#top" -> "a b.md".
    # Empty text if it is not a relative path. O(n)
    path = target.strip()
    path = path.split("#")[0]
    path = path.split("?")[0]
    path = unquote(path)                 # after the two cuts, because %23 is a real # in a name
    path = path.replace("\\", "/")
    if path.startswith("/"):
        return ""
    if ":" in path.split("/")[0]:
        return ""                        # https:, mailto:, data: or a drive such as C:
    return path
