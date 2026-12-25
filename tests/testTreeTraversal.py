from core.tree import TreeNode
from algorithms.treeTraversal import calculateFolderSize, collectFiles, countNodes


def makeFolder(name, *children):
    node = TreeNode(name, isFolder=True)
    for c in children:
        node.addChild(c)
    return node


def testFolderSizeIsSumOfChildren():
    # the example from the project document: 5 + 10 = 15
    root = makeFolder("root", TreeNode("a", size=5), TreeNode("b", size=10))
    assert calculateFolderSize(root) == 15
    assert root.size == 15


def testNestedFoldersAreAddedChildrenFirst():
    inner = makeFolder("inner", TreeNode("x", size=3), TreeNode("y", size=4))
    outer = makeFolder("outer", inner, TreeNode("z", size=10))
    root = makeFolder("root", outer, TreeNode("w", size=1))
    assert calculateFolderSize(root) == 18
    assert inner.size == 7
    assert outer.size == 17
    assert root.size == 18


def testEmptyFolderIsZero():
    root = makeFolder("root", makeFolder("empty"))
    assert calculateFolderSize(root) == 0


def testFileReturnsItsOwnSize():
    f = TreeNode("f", size=42)
    assert calculateFolderSize(f) == 42


def testRecalculateAfterRemovingAFile():
    big = TreeNode("big", size=100)
    root = makeFolder("root", big, TreeNode("small", size=1))
    assert calculateFolderSize(root) == 101
    root.removeChild(big)
    assert calculateFolderSize(root) == 1


def testRecalculatingTwiceGivesTheSameAnswer():
    root = makeFolder("root", TreeNode("a", size=5), makeFolder("d", TreeNode("b", size=6)))
    assert calculateFolderSize(root) == 11
    assert calculateFolderSize(root) == 11


def testCollectFilesIsPreOrderAndSkipsFolders():
    a = TreeNode("a")
    b = TreeNode("b")
    c = TreeNode("c")
    root = makeFolder("root", makeFolder("f1", a, makeFolder("f2", b)), c)
    assert collectFiles(root) == [a, b, c]


def testCountNodes():
    root = makeFolder("root", makeFolder("f", TreeNode("a")), TreeNode("b"))
    assert countNodes(root) == 4


def testDeepTreeWorks():
    # 300 folders inside each other
    root = makeFolder("root")
    current = root
    for i in range(300):
        nxt = makeFolder("d" + str(i))
        current.addChild(nxt)
        current = nxt
    current.addChild(TreeNode("leaf", size=7))
    assert calculateFolderSize(root) == 7
    assert countNodes(root) == 302


def testCollectNodesIncludesFoldersAndTheStartNode():
    a = TreeNode("a")
    f2 = makeFolder("f2")
    f1 = makeFolder("f1", a, f2)
    root = makeFolder("root", f1)
    from algorithms.treeTraversal import collectNodes
    assert collectNodes(root) == [root, f1, a, f2]
