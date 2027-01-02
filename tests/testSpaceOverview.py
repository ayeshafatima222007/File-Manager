from core.tree import TreeNode
from features.explorer import Explorer
from features.spaceOverview import filesOfKind, makeOverview, mostParts
from algorithms.treeTraversal import calculateFolderSize


def makeTree(files):
    # files: path -> size. Returns the root with all folder sizes
    root = TreeNode("C:/data", True)
    for path, size in files.items():
        folder = root
        parts = path.split("/")
        for name in parts[:-1]:
            child = folder.findChild(name)
            if child is None:
                child = TreeNode(name, True)
                folder.addChild(child)
            folder = child
        folder.addChild(TreeNode(parts[-1], False, size))
    calculateFolderSize(root)
    return root


def testTypesBiggestFirst():
    view = makeOverview(makeTree({"a.mp4": 50, "v/b.MP4": 30, "c.jpg": 90, "d.pdf": 7, "e.xyz": 1, "f.txt": 3}))
    assert [(t.kind, t.size, len(t.files)) for t in view.types] == [
        ("Images", 90, 1), ("Videos", 80, 2), ("Documents", 10, 2), ("Other", 1, 1)]
    assert (view.size, view.fileCount, view.largest.name) == (181, 6, "c.jpg")
    assert sum(t.size for t in view.types) == view.size


def testEqualTypesAreInOrderOfTheName():
    view = makeOverview(makeTree({"a.mp4": 5, "b.jpg": 5, "c.py": 5}))
    assert [t.kind for t in view.types] == ["Code", "Images", "Videos"]


def testPartsAreFoldersAndTheFilesBesideThem():
    view = makeOverview(makeTree({"big/a.zip": 100, "big/deep/b.mp4": 40, "small/c.jpg": 5, "d.pdf": 20, "no/e.txt": 0}))
    assert [(p.name, p.size, p.kind) for p in view.parts] == [
        ("big", 140, "Archives"), ("Files in this folder", 20, "Documents"), ("small", 5, "Images")]
    assert view.parts[0].node.name == "big" and view.parts[1].node is None


def testManyFoldersBecomeOneLastPart():
    view = makeOverview(makeTree({"f" + str(i) + "/a.txt": 100 - i for i in range(12)}))
    assert len(view.parts) == mostParts
    assert view.parts[-1].name == "5 smaller ones" and view.parts[-1].node is None
    assert sum(p.size for p in view.parts) == view.size


def testAnEmptyFolder():
    view = makeOverview(makeTree({}))
    assert (view.size, view.fileCount, view.types, view.largest, view.parts) == (0, 0, [], None, [])


def testFilesOfOneKind():
    root = makeTree({"a.mp4": 5, "v/b.mkv": 30, "c.jpg": 90})
    assert [f.name for f in filesOfKind(root, "Videos")] == ["b.mkv", "a.mp4"]
    assert filesOfKind(root, "Music") == []


def testGoToAnyFolderAndBack():
    root = makeTree({"a/b/c.txt": 1, "x/y.txt": 1})
    e = Explorer()
    e.root = e.current = root
    deep = root.findChild("a").findChild("b")
    assert e.goTo(deep) and e.current is deep
    assert not e.goTo(deep)                          # already open
    assert e.goTo(root.findChild("x"))
    assert e.goBack() and e.current is deep
    assert e.goBack() and e.current is root
    assert e.goForward() and e.current is deep


def testGoToRefusesAFileAndAnotherTree():
    root = makeTree({"a.txt": 1})
    e = Explorer()
    e.root = e.current = root
    assert not e.goTo(root.findChild("a.txt"))
    assert not e.goTo(makeTree({"b/c.txt": 1}).findChild("b"))
    assert e.current is root and not e.canGoBack()
