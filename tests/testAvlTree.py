import random

from core.avlTree import AVLTree


def build(*keys):
    t = AVLTree()
    for k in keys:
        t.insert(k, k.upper())
    return t


# ---------------- basics ----------------
def testStartsEmpty():
    t = AVLTree()
    assert t.isEmpty()
    assert t.size == 0
    assert t.find("a") == []
    assert t.keys() == []
    assert t.height() == 0


def testInsertAndFind():
    t = AVLTree()
    t.insert("report", 1)
    t.insert("photo", 2)
    assert t.find("report") == [1]
    assert t.find("photo") == [2]
    assert t.find("missing") == []
    assert t.contains("photo") and not t.contains("zzz")
    assert t.size == 2


def testSameKeyHoldsManyValues():
    # the same file name in two folders
    t = AVLTree()
    t.insert("notes.txt", "folderA/notes.txt")
    t.insert("notes.txt", "folderB/notes.txt")
    assert t.find("notes.txt") == ["folderA/notes.txt", "folderB/notes.txt"]
    assert t.size == 2
    assert t.keys() == ["notes.txt"]


def testFindReturnsACopy():
    t = AVLTree()
    t.insert("a", 1)
    t.find("a").append(99)
    assert t.find("a") == [1]


def testKeysComeOutAlphabetical():
    t = build("pear", "apple", "mango", "banana", "cherry")
    assert t.keys() == ["apple", "banana", "cherry", "mango", "pear"]


# ---------------- the four rotations ----------------
def testRightRotation():            # left-left: 3, 2, 1
    t = build("c", "b", "a")
    assert t.root.key == "b"
    assert t.isValid()


def testLeftRotation():             # right-right: 1, 2, 3
    t = build("a", "b", "c")
    assert t.root.key == "b"
    assert t.isValid()


def testLeftRightRotation():        # 3, 1, 2
    t = build("c", "a", "b")
    assert t.root.key == "b"
    assert t.isValid()


def testRightLeftRotation():        # 1, 3, 2
    t = build("a", "c", "b")
    assert t.root.key == "b"
    assert t.isValid()


def testSortedInsertionStaysBalanced():
    # a scan returns names in alphabetical order: the case that ruins a plain BST
    t = AVLTree()
    for i in range(1000):
        t.insert("file" + str(1000 + i), i)
    assert t.isValid()
    assert t.height() <= 15          # a plain BST would be 1000 tall
    assert t.size == 1000


def testReverseInsertionStaysBalanced():
    t = AVLTree()
    for i in range(1000, 0, -1):
        t.insert("f" + str(10000 + i), i)
    assert t.isValid()
    assert t.height() <= 15


# ---------------- prefix search ----------------
def testPrefixSearch():
    t = AVLTree()
    for name in ["report", "report_final", "reprint_notes", "reprot", "repz", "rez", "photo", "a"]:
        t.insert(name, name)
    assert t.prefixSearch("rep") == ["report", "report_final", "reprint_notes", "reprot", "repz"]
    assert t.prefixSearch("report") == ["report", "report_final"]
    assert t.prefixSearch("reprint") == ["reprint_notes"]


def testPrefixSearchNoMatch():
    t = build("apple", "banana")
    assert t.prefixSearch("zzz") == []
    assert t.prefixSearch("c") == []
    assert AVLTree().prefixSearch("a") == []


def testPrefixSearchEmptyPrefixReturnsEverythingInOrder():
    t = build("b", "c", "a")
    assert t.prefixSearch("") == ["A", "B", "C"]


def testPrefixSearchReturnsAllValuesOfAKey():
    t = AVLTree()
    t.insert("notes.txt", 1)
    t.insert("notes.txt", 2)
    t.insert("notes_old.txt", 3)
    assert t.prefixSearch("notes") == [1, 2, 3]


def testPrefixSearchOnBigTreeMatchesPlainScan():
    rng = random.Random(7)
    names = []
    t = AVLTree()
    for i in range(2000):
        name = "".join(rng.choice("abc") for _ in range(rng.randint(1, 6)))
        names.append(name)
        t.insert(name, name)
    for prefix in ["a", "ab", "abc", "ba", "cc", "cab", "abca", "x"]:
        expected = sorted([n for n in names if n.startswith(prefix)])
        assert t.prefixSearch(prefix) == expected


# ---------------- removing ----------------
def testRemoveOneOfManyValuesKeepsTheKey():
    t = AVLTree()
    t.insert("n", 1)
    t.insert("n", 2)
    assert t.remove("n", 1) is True
    assert t.find("n") == [2]
    assert t.size == 1
    assert t.isValid()


def testRemoveLastValueRemovesTheKey():
    t = build("a", "b", "c")
    assert t.remove("b", "B") is True
    assert not t.contains("b")
    assert t.keys() == ["a", "c"]
    assert t.size == 2
    assert t.isValid()


def testRemoveMissingKeyOrValue():
    t = build("a")
    assert t.remove("zzz", 1) is False
    assert t.remove("a", "wrong") is False
    assert t.size == 1


def testRemoveLeafOneChildAndTwoChildren():
    t = build("m", "f", "t", "c", "h", "p", "w", "a")
    assert t.remove("a", "A")                 # leaf
    assert t.isValid()
    assert t.remove("c", "C")                 # now a leaf again, parent may rotate
    assert t.isValid()
    assert t.remove("t", "T")                 # two children
    assert t.isValid()
    assert t.remove("m", "M")                 # the root, two children
    assert t.isValid()
    assert t.keys() == ["f", "h", "p", "w"]


def testRemoveCausingRotation():
    # removing from the short side makes the tall side too tall
    t = build("d", "b", "f", "a", "c", "e", "g", "h")
    t.remove("a", "A")
    t.remove("c", "C")
    assert t.isValid()
    assert t.keys() == ["b", "d", "e", "f", "g", "h"]


def testRemoveEverythingLeavesEmptyTree():
    names = ["k" + str(i) for i in range(100)]
    t = AVLTree()
    for n in names:
        t.insert(n, n)
    for n in names:
        assert t.remove(n, n)
        assert t.isValid()
    assert t.isEmpty()
    assert t.size == 0


# ---------------- random check against a simple model ----------------
def testRandomInsertAndRemoveMatchesAPlainList():
    rng = random.Random(42)
    t = AVLTree()
    model = []                                   # list of (key, value) pairs
    for step in range(3000):
        key = "k" + str(rng.randint(0, 60))
        if rng.random() < 0.6:
            value = step
            t.insert(key, value)
            model.append((key, value))
        elif model:
            pick = rng.choice(model)
            assert t.remove(pick[0], pick[1]) is True
            model.remove(pick)
        if step % 100 == 0:
            assert t.isValid()
    assert t.isValid()
    assert t.size == len(model)
    assert t.keys() == sorted(set(k for k, _ in model))
    for key in set(k for k, _ in model):
        expected = [v for k, v in model if k == key]
        assert sorted(t.find(key)) == sorted(expected)


def testClear():
    t = build("a", "b")
    t.clear()
    assert t.isEmpty() and t.size == 0
