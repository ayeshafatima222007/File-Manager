# File system service: the only place that talks to the disk through os.
# It reads a real folder and builds our own tree from it. After that, all work
# is done by our own structures.

import os
import subprocess
import sys

from core.tree import TreeNode


def cleanPath(path):
    # Full path with forward slashes, no trailing slash.
    # A drive root keeps it ("C:/"), because "C:" means the current folder on that drive
    full = os.path.abspath(path).replace("\\", "/")
    if len(full) > 1 and full.endswith("/") and not full.endswith(":/"):
        full = full[:len(full) - 1]
    return full


def isLink(entry):
    # Shortcuts (symbolic links and junctions) are not followed
    if entry.is_symlink():
        return True
    if hasattr(entry, "is_junction") and entry.is_junction():
        return True
    return False


def scanFolder(path):
    # Read the folder at path. Returns (root, skipped).
    # root is a TreeNode tree. skipped is a list of (path, reason) for anything
    # we could not read, so one locked file never stops the whole scan.
    full = cleanPath(path)
    if not os.path.isdir(full):
        raise NotADirectoryError(full + " is not a folder")
    root = TreeNode(full, isFolder=True, modified=os.stat(full).st_mtime)
    skipped = []
    fillFolder(root, full, skipped)
    return root, skipped


def fillFolder(node, realPath, skipped):
    # Create one child node for everything inside realPath
    try:
        entries = os.scandir(realPath)
    except OSError as error:
        skipped.append((realPath, "cannot open folder: " + str(error)))
        return
    prefix = realPath if realPath.endswith("/") else realPath + "/"
    with entries:
        for entry in entries:
            childPath = prefix + entry.name
            try:
                if isLink(entry):
                    skipped.append((childPath, "shortcut not followed"))
                    continue
                info = entry.stat(follow_symlinks=False)
                if entry.is_dir(follow_symlinks=False):
                    child = TreeNode(entry.name, isFolder=True, modified=info.st_mtime)
                    node.addChild(child)
                    fillFolder(child, childPath, skipped)
                else:
                    node.addChild(TreeNode(entry.name, size=info.st_size, modified=info.st_mtime))
            except OSError as error:
                skipped.append((childPath, "cannot read: " + str(error)))


def openInSystem(path):
    # Open a file with the program the computer normally uses for it (for the window to use)
    if hasattr(os, "startfile"):
        os.startfile(path)                           # Windows
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=True)   # macOS
    else:
        subprocess.run(["xdg-open", path], check=True)   # Linux
