import pytest
from core.tree import TreeNode


def makeSmallTree():
    # root
    #   docs/
    #     a.pdf
    #   b.txt
    root = TreeNode("root", isFolder=True)
    docs = TreeNode("docs", isFolder=True)
    a = TreeNode("a.pdf", size=5)
    b = TreeNode("b.txt", size=10)
    root.addChild(docs)
    docs.addChild(a)
    root.addChild(b)
    return root, docs, a, b


def testNewNodeDefaults():
    n = TreeNode("x")
    assert n.name == "x"
    assert not n.isFolder
    assert n.parent is None
    assert n.children == []
    assert n.isRoot()


def testAddChildSetsParent():
    root, docs, a, b = makeSmallTree()
    assert docs.parent is root
    assert a.parent is docs
    assert root.children == [docs, b]
    assert not docs.isRoot()


def testFileCannotHaveChildren():
    f = TreeNode("a.pdf")
    with pytest.raises(ValueError):
        f.addChild(TreeNode("b"))


def testFindChild():
    root, docs, a, b = makeSmallTree()
    assert root.findChild("docs") is docs
    assert root.findChild("b.txt") is b
    assert root.findChild("missing") is None
    assert docs.findChild("a.pdf") is a


def testPath():
    root, docs, a, b = makeSmallTree()
    assert root.path() == "root"
    assert docs.path() == "root/docs"
    assert a.path() == "root/docs/a.pdf"


def testPathWithFullPathAsRootName():
    root = TreeNode("C:/DSA/sample", isFolder=True)
    f = TreeNode("a.txt")
    root.addChild(f)
    assert f.path() == "C:/DSA/sample/a.txt"


def testPathWithDriveRootHasNoDoubleSlash():
    root = TreeNode("C:/", isFolder=True)
    docs = TreeNode("docs", isFolder=True)
    f = TreeNode("a.txt")
    g = TreeNode("b.txt")
    root.addChild(f)
    root.addChild(docs)
    docs.addChild(g)
    assert root.path() == "C:/"
    assert f.path() == "C:/a.txt"
    assert g.path() == "C:/docs/b.txt"


def testRemoveChild():
    root, docs, a, b = makeSmallTree()
    assert root.removeChild(b) is True
    assert root.children == [docs]
    assert b.parent is None
    assert root.removeChild(b) is False


def testRemoveChildRemovesTheRightOneWhenNamesMatch():
    root = TreeNode("root", isFolder=True)
    one = TreeNode("same.txt")
    two = TreeNode("same.txt")
    root.addChild(one)
    root.addChild(two)
    root.removeChild(two)
    assert root.children == [one]
