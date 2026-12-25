import pytest
from core.stack import Stack


def testStartsEmpty():
    s = Stack()
    assert s.isEmpty()
    assert s.size == 0


def testLastInFirstOut():
    s = Stack()
    s.push("a")
    s.push("b")
    s.push("c")
    assert s.pop() == "c"
    assert s.pop() == "b"
    assert s.pop() == "a"
    assert s.isEmpty()


def testPeekDoesNotRemove():
    s = Stack()
    s.push(1)
    s.push(2)
    assert s.peek() == 2
    assert s.size == 2


def testPopAndPeekOnEmptyRaise():
    s = Stack()
    with pytest.raises(IndexError):
        s.pop()
    with pytest.raises(IndexError):
        s.peek()


def testClear():
    s = Stack()
    s.push(1)
    s.push(2)
    s.clear()
    assert s.isEmpty()


def testItemsTopFirst():
    s = Stack()
    for x in [1, 2, 3]:
        s.push(x)
    assert s.itemsTopFirst() == [3, 2, 1]


def testBrowserBackForward():
    # Open A, B, C. Back twice, Forward once, then open D (Forward is emptied).
    back = Stack()
    forward = Stack()
    current = "A"
    for name in ["B", "C"]:
        back.push(current)
        current = name
        forward.clear()
    assert current == "C"

    for _ in range(2):                  # Back, Back
        forward.push(current)
        current = back.pop()
    assert current == "A"

    back.push(current)                  # Forward
    current = forward.pop()
    assert current == "B"

    back.push(current)                  # open D
    current = "D"
    forward.clear()
    assert forward.isEmpty()
    assert back.peek() == "B"
