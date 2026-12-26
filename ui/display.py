# Small helpers that turn tree data into text for the tables.

import time

from algorithms.fileNames import extensionOf


def typeText(node):
    if node.isFolder:
        return "Folder"
    ext = extensionOf(node.name)
    if ext == "":
        return "File"
    return ext


def dateText(node):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(node.modified))
    except (OSError, OverflowError, ValueError):
        return ""
