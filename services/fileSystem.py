# File system service: the place that talks to the disk through os.
# It reads a real folder and builds our own tree from it. After that, all work
# is done by our own structures.
# It also moves, makes and deletes real files. Nothing here ever overwrites a file.

import errno
import os
import shutil
import stat
import subprocess
import sys
import time

from core.tree import TreeNode


def cleanPath(path):
    # Full path with forward slashes, no trailing slash.
    # A drive root keeps it ("C:/"), because "C:" means the current folder on that drive
    full = os.path.abspath(path).replace("\\", "/")
    if len(full) > 1 and full.endswith("/") and not full.endswith(":/"):
        full = full[:len(full) - 1]
    return full


# The app's own folder: the bin and the saved data. Worked out from where this file is.
# Always read it when it is needed, never copy it, so the tests can replace it
appDataFolder = cleanPath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "appData"))

# A larger file is not read as text: it would be slow and fill the memory
largestText = 5 * 1024 * 1024        # bytes


def currentTime():
    # The time now, in seconds since 1970, like the modified dates of the files
    return time.time()


def preciseTime():
    # A precise clock in seconds, to measure how long something takes. It is not a date:
    # only the difference between two calls means something
    return time.perf_counter()


def monthOf(modified):
    # The month of a file date, in local time, like "2026-12".
    # An empty text if the system cannot convert the date
    try:
        date = time.localtime(modified)
    except (OSError, OverflowError, ValueError):
        return ""
    return format(date.tm_year, "04d") + "-" + format(date.tm_mon, "02d")


# ---------------- comparing paths ----------------
def truePath(path):
    # The true place of path with every link followed, ready to compare.
    # normcase makes capital letters equal on Windows only
    return os.path.normcase(os.path.realpath(path)).replace("\\", "/")


def realPlace(path):
    # Like truePath, but if path itself is a link, this is where the link is, not its target
    full = cleanPath(path)
    parent = truePath(os.path.dirname(full))
    if not parent.endswith("/"):
        parent = parent + "/"
    return parent + os.path.normcase(os.path.basename(full))


def isInside(path, folder):
    # True if path is somewhere inside folder, but is not folder itself.
    # Both must come from truePath or realPlace
    if not folder.endswith("/"):
        folder = folder + "/"
    return path.startswith(folder) and path != folder


def partsInside(path, folder):
    # The names that lead from folder down to path, spelled as they are on the disk.
    # An empty list if path is not inside folder. path must exist
    if not isInside(truePath(path), truePath(folder)):
        return []
    full = os.path.realpath(path).replace("\\", "/")
    top = os.path.realpath(folder).replace("\\", "/")
    return full[len(top):].strip("/").split("/")


def isAppData(path):
    # True if path is the app's own folder. The names are compared first because it is
    # cheap: the disk is asked only for a folder that is also called appData
    if os.path.normcase(os.path.basename(path)) != os.path.normcase(os.path.basename(appDataFolder)):
        return False
    return truePath(path) == truePath(appDataFolder)


# ---------------- scanning ----------------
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
    if truePath(full) == truePath(appDataFolder) or isInside(truePath(full), truePath(appDataFolder)):
        raise ValueError(full + " belongs to the app and cannot be scanned")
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
                if isAppData(childPath):
                    continue                         # deleted files must not show in a scan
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


def readNode(path):
    # Read one file or folder, with everything inside it. Returns (node, skipped) like
    # scanFolder, but the node has only its last name, ready to be put in a tree. O(n)
    full = cleanPath(path)
    if isLinkPath(full):
        raise OSError(full + " is a shortcut, and shortcuts are not followed")
    info = os.stat(full)
    name = os.path.basename(full)
    skipped = []
    if not os.path.isdir(full):
        return TreeNode(name, size=info.st_size, modified=info.st_mtime), skipped
    node = TreeNode(name, isFolder=True, modified=info.st_mtime)
    fillFolder(node, full, skipped)
    return node, skipped


def readText(path):
    # The text of a file. Only reads it, never runs it. O(n) for n bytes
    # UTF-8, or UTF-16 if the file starts with the mark (BOM) of UTF-16.
    # Bytes that cannot be decoded become the sign U+FFFD, so a strange file cannot crash us
    with open(path, "rb") as f:
        data = f.read(largestText + 1)               # one byte more shows that it is too large
    if len(data) > largestText:
        raise ValueError(path + " is larger than 5 MB")
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    return data.decode("utf-8-sig", errors="replace")        # -sig drops the BOM if there is one


def openInSystem(path):
    # Open a file with the program the computer normally uses for it (for the window to use)
    if hasattr(os, "startfile"):
        os.startfile(path)                           # Windows
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=True)   # macOS
    else:
        subprocess.run(["xdg-open", path], check=True)   # Linux


# ---------------- moving and renaming ----------------
class CopyStayedError(OSError):
    # A folder was copied to another drive completely, but the original could not be fully
    # deleted. The copy is then the only complete one, so the caller must not forget it
    pass


def pathExists(path):
    # True if anything has this name, even a link whose target is gone
    return os.path.lexists(cleanPath(path))


def freePath(path, isFolder=None):
    # path itself if nothing has this name, or the first free one of
    # report (1).pdf, report (2).pdf and so on. O(k) for k names that are taken.
    # A folder gets the number at the end: "v1.2" -> "v1.2 (1)". isFolder says what will be
    # put there. Without it, we look at what is there now
    full = cleanPath(path)
    if not os.path.lexists(full):
        return full
    if isFolder is None:
        isFolder = isRealFolder(full)
    start, extension = full, ""
    if not isFolder:
        start, extension = os.path.splitext(full)
    number = 1
    while os.path.lexists(start + " (" + str(number) + ")" + extension):
        number += 1
    return start + " (" + str(number) + ")" + extension


def movePath(oldPath, newPath):
    # Move or rename a file or a folder. Never overwrites.
    # Same drive: O(1), only the name record changes. Other drive: O(bytes), it is copied
    old = cleanPath(oldPath)
    new = cleanPath(newPath)
    if not os.path.lexists(old):
        raise FileNotFoundError(old + " does not exist")
    if isRealFolder(old) and isInside(realPlace(new), realPlace(old)):
        raise ValueError("cannot move " + old + " into itself")
    if not os.path.isdir(os.path.dirname(new)):
        raise FileNotFoundError("the folder " + os.path.dirname(new) + " does not exist")
    if os.path.lexists(new) and not isCaseChange(old, new):
        raise FileExistsError(new + " already exists")
    try:
        os.rename(old, new)
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise                                    # for example a locked file
        moveByCopy(old, new)


def isCaseChange(old, new):
    # True if both are the same file and only capital letters differ (a.txt, A.txt).
    # The disk is asked too, because a Windows folder can be set to keep both names apart
    if old == new or realPlace(old) != realPlace(new):
        return False
    return os.path.samestat(os.lstat(old), os.lstat(new))


def moveByCopy(old, new):
    # Move to another drive: copy everything first, and only then delete the original
    if containsJunction(old):
        # Python would copy what is behind the junction, so we stop before changing anything
        raise OSError("cannot move " + old + " to another drive: it contains a folder shortcut")
    isFolder = isRealFolder(old)
    copyTo(old, new)
    try:
        removeAll(old)
    except OSError as error:
        if not os.path.lexists(old):
            return                                   # it is gone after all, so the move is done
        if isFolder:
            # part of the original may be gone, so the copy is the only complete one
            raise CopyStayedError("copied to " + new + ", but the original " + old
                                  + " could not be fully deleted: " + str(error)) from error
        undoCopy(new, error)
        raise


def copyTo(old, new):
    # Copy with the modified dates. Links are copied as links. O(bytes)
    # The new name is created first, in a way that fails if it is taken. After that it is
    # ours, so the copy cannot overwrite and the clean-up cannot delete another file
    if isLinkPath(old):
        os.symlink(os.readlink(old), new, target_is_directory=os.path.isdir(old))
        return
    isFolder = os.path.isdir(old)
    if isFolder:
        os.mkdir(new)
    else:
        open(new, "xb").close()
    try:
        if isFolder:
            shutil.copytree(old, new, symlinks=True, dirs_exist_ok=True)
        else:
            shutil.copy2(old, new)
    except BaseException as error:                   # also when the program is stopped
        undoCopy(new, error)
        raise


def undoCopy(new, reason):
    # Remove a copy we made. If even that fails, say so, because it stays on the disk
    try:
        if os.path.lexists(new):
            removeAll(new)
    except OSError as error:
        raise OSError("the move failed, and its copy " + new + " could not be removed: "
                      + str(error)) from reason


# ---------------- links ----------------
def isJunction(path):
    return hasattr(os.path, "isjunction") and os.path.isjunction(path)


def isLinkPath(path):
    # The same question as isLink, but for a path
    return os.path.islink(path) or isJunction(path)


def isRealFolder(path):
    return os.path.isdir(path) and not isLinkPath(path)


def containsJunction(path):
    # True if path is a junction (a Windows folder shortcut) or has one inside. O(n)
    if isJunction(path):
        return True
    if not isRealFolder(path):
        return False
    for name in os.listdir(path):
        if containsJunction(path + "/" + name):
            return True
    return False


# ---------------- folders ----------------
def namesIn(path):
    # The names directly inside a folder, in no special order. Empty if there is no such folder
    try:
        return os.listdir(cleanPath(path))
    except FileNotFoundError:
        return []


def makeFolder(path):
    # Create one folder. True if we created it, False if it was already a folder
    full = cleanPath(path)
    try:
        os.mkdir(full)
    except OSError:
        if os.path.isdir(full):
            return False
        raise
    return True


def removeEmptyFolder(path):
    # Remove a folder only if it is empty. True if removed.
    # False if it has contents, is missing, or is not a real folder
    full = cleanPath(path)
    if not isRealFolder(full) or len(os.listdir(full)) > 0:
        return False
    os.rmdir(full)                                   # refuses by itself if a file just arrived
    return True


# ---------------- the bin ----------------
def binPath(binId, name):
    # Where a deleted item is kept: appData/bin/<binId>_<name>.
    # The ID keeps two deleted files with the same name apart
    itemName = str(binId) + "_" + name
    if "/" in itemName or "\\" in itemName:
        raise ValueError("a bin name cannot contain a slash: " + itemName)
    folder = cleanPath(appDataFolder) + "/bin"
    os.makedirs(folder, exist_ok=True)
    return folder + "/" + itemName


def listBin():
    # The names of the items in appData/bin, in no special order. Changes nothing on the disk
    try:
        return os.listdir(cleanPath(appDataFolder) + "/bin")
    except FileNotFoundError:
        return []                                    # nothing was ever deleted


def deleteForever(path):
    # Delete a file or a folder permanently. Works only inside appData/bin. O(n)
    full = cleanPath(path)
    binFolder = truePath(appDataFolder) + "/" + os.path.normcase("bin")
    # realPlace: the item is in the bin. truePath: it does not lead out of the bin
    if not isInside(realPlace(full), binFolder) or not isInside(truePath(full), binFolder):
        raise ValueError(full + " is not inside the bin")
    if not os.path.lexists(full):
        raise FileNotFoundError(full + " does not exist")
    removeAll(full)


def removeAll(path):
    # Delete path and everything in it. Post-order: contents first, then the folder. O(n)
    # A link is deleted itself, its target is never touched.
    # No check here: deleteForever and moveByCopy decide what may be deleted
    if not isRealFolder(path):
        removeOne(path, os.remove)
        return
    for name in os.listdir(path):
        removeAll(path + "/" + name)
    removeOne(path, os.rmdir)


def removeOne(path, remove):
    # remove is os.remove or os.rmdir. Windows refuses a read-only item,
    # so we take the mark off and try once more
    try:
        remove(path)
        return
    except PermissionError:
        mode = os.lstat(path).st_mode
        if isLinkPath(path) or mode & stat.S_IWRITE:
            raise                                    # not read-only, so it is another problem
    os.chmod(path, stat.S_IMODE(mode) | stat.S_IWRITE)
    try:
        remove(path)
    except OSError:
        os.chmod(path, stat.S_IMODE(mode))           # still there: put the mark back
        raise
