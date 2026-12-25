import pytest
from core.hashMap import HashMap


def testStartsEmpty():
    m = HashMap()
    assert m.isEmpty()
    assert m.size == 0
    assert m.get("x") is None


def testPutAndGet():
    m = HashMap()
    m.put("report", 1)
    m.put("photo", 2)
    assert m.get("report") == 1
    assert m.get("photo") == 2
    assert m.size == 2


def testPutSameKeyReplacesValueWithoutGrowing():
    m = HashMap()
    m.put("a", 1)
    m.put("a", 99)
    assert m.get("a") == 99
    assert m.size == 1


def testGetDefaultForMissingKey():
    m = HashMap()
    assert m.get("nope", "fallback") == "fallback"


def testContains():
    m = HashMap()
    m.put(".pdf", [])
    assert m.contains(".pdf")
    assert not m.contains(".jpg")


def testValueCanBeNoneAndStillFound():
    m = HashMap()
    m.put("k", None)
    assert m.contains("k")
    assert m.size == 1


def testRemoveExistingAndMissing():
    m = HashMap()
    m.put("a", 1)
    m.put("b", 2)
    assert m.remove("a") is True
    assert not m.contains("a")
    assert m.contains("b")
    assert m.size == 1
    assert m.remove("a") is False


def testIntegerKeysAndNegativeKeys():
    m = HashMap()
    m.put(5, "five")
    m.put(-5, "minus five")
    m.put(0, "zero")
    assert m.get(5) == "five"
    assert m.get(-5) == "minus five"
    assert m.get(0) == "zero"


def testBadKeyTypeRaises():
    m = HashMap()
    with pytest.raises(TypeError):
        m.put([1, 2], "x")
    with pytest.raises(TypeError):
        m.put(3.5, "x")


def testHashIsTheSameEveryTime():
    m = HashMap()
    assert m.hashKey("ab") == 3105          # 97 * 31 + 98
    assert m.hashKey("ab") == m.hashKey("ab")


def testTwoDifferentKeysCanCollideAndBothSurvive():
    # "Aa" and "BB" have the same hash with the times-31 formula
    m = HashMap()
    assert m.hashKey("Aa") == m.hashKey("BB")
    m.put("Aa", 1)
    m.put("BB", 2)
    assert m.get("Aa") == 1
    assert m.get("BB") == 2
    m.remove("Aa")
    assert m.get("BB") == 2


def testEverythingInOneBucketStillWorks():
    m = HashMap(capacity=1)
    m.LOAD_LIMIT = 1000000          # stop resizing, force all keys into one bucket
    for i in range(20):
        m.put("key" + str(i), i)
    assert m.capacity == 1
    for i in range(20):
        assert m.get("key" + str(i)) == i
    assert m.size == 20


def testResizeDoublesCapacityAndKeepsEverything():
    m = HashMap(capacity=4)
    for i in range(1000):
        m.put("file" + str(i), i)
    assert m.size == 1000
    assert m.capacity > 4
    for i in range(1000):
        assert m.get("file" + str(i)) == i


def testLoadFactorStaysAtOrBelowLimit():
    m = HashMap(capacity=2)
    for i in range(500):
        m.put(i, i)
        assert m.size / m.capacity <= HashMap.LOAD_LIMIT


def testRemoveManyThenRestStillFound():
    m = HashMap()
    for i in range(200):
        m.put(i, i * 2)
    for i in range(0, 200, 2):
        assert m.remove(i)
    assert m.size == 100
    for i in range(200):
        assert m.contains(i) == (i % 2 == 1)


def testKeysValuesItems():
    m = HashMap()
    m.put("a", 1)
    m.put("b", 2)
    m.put("c", 3)
    assert len(m.keys()) == 3
    assert sorted(m.keys()) == ["a", "b", "c"]
    assert sorted(m.values()) == [1, 2, 3]
    assert sorted(m.items()) == [("a", 1), ("b", 2), ("c", 3)]


def testClearAndLen():
    m = HashMap()
    m.put("a", 1)
    m.put("b", 2)
    assert len(m) == 2
    m.clear()
    assert len(m) == 0 and m.isEmpty()
    assert not m.contains("a")


def testGroupFilesByExtensionLikeFeature2():
    # extension -> list of names; the value is a list we keep adding to
    m = HashMap()
    for name in ["a.pdf", "b.jpg", "c.pdf"]:
        ext = name[name.index("."):]
        if not m.contains(ext):
            m.put(ext, [])
        m.get(ext).append(name)
    assert m.get(".pdf") == ["a.pdf", "c.pdf"]
    assert m.get(".jpg") == ["b.jpg"]
