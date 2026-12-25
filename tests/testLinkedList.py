import pytest
from core.linkedList import DoublyLinkedList


def backwards(lst):
    # Walk from the tail using prev pointers, to check both directions agree
    result = []
    node = lst.tail
    while node is not None:
        result.append(node.value)
        node = node.prev
    return result


def checkConsistent(lst):
    forward = lst.toList()
    assert backwards(lst) == forward[::-1]
    assert lst.size == len(forward)


def testStartsEmpty():
    lst = DoublyLinkedList()
    assert lst.isEmpty()
    assert lst.size == 0
    assert lst.toList() == []
    assert lst.head is None and lst.tail is None


def testAddFrontAndBack():
    lst = DoublyLinkedList()
    lst.addBack(2)
    lst.addBack(3)
    lst.addFront(1)
    assert lst.toList() == [1, 2, 3]
    checkConsistent(lst)


def testAddReturnsTheNode():
    lst = DoublyLinkedList()
    node = lst.addBack("x")
    assert node.value == "x"
    assert lst.head is node and lst.tail is node


def testRemoveFrontAndBack():
    lst = DoublyLinkedList()
    for x in [1, 2, 3, 4]:
        lst.addBack(x)
    assert lst.removeFront() == 1
    assert lst.removeBack() == 4
    assert lst.toList() == [2, 3]
    checkConsistent(lst)


def testRemoveOnEmptyRaises():
    lst = DoublyLinkedList()
    with pytest.raises(IndexError):
        lst.removeFront()
    with pytest.raises(IndexError):
        lst.removeBack()


def testRemoveMiddleNodeWithoutSearching():
    lst = DoublyLinkedList()
    lst.addBack("a")
    b = lst.addBack("b")
    lst.addBack("c")
    assert lst.removeNode(b) == "b"
    assert lst.toList() == ["a", "c"]
    checkConsistent(lst)


def testRemoveOnlyItemEmptiesList():
    lst = DoublyLinkedList()
    n = lst.addBack(1)
    lst.removeNode(n)
    assert lst.isEmpty()
    assert lst.head is None and lst.tail is None


def testRemoveHeadAndTailNodesUpdateEnds():
    lst = DoublyLinkedList()
    a = lst.addBack("a")
    lst.addBack("b")
    c = lst.addBack("c")
    lst.removeNode(a)
    assert lst.head.value == "b"
    lst.removeNode(c)
    assert lst.tail.value == "b"
    checkConsistent(lst)


def testMoveToFrontFromMiddleAndBack():
    lst = DoublyLinkedList()
    lst.addBack("A")
    b = lst.addBack("B")
    c = lst.addBack("C")
    lst.moveToFront(b)
    assert lst.toList() == ["B", "A", "C"]
    lst.moveToFront(c)
    assert lst.toList() == ["C", "B", "A"]
    checkConsistent(lst)


def testMoveHeadToFrontChangesNothing():
    lst = DoublyLinkedList()
    a = lst.addBack("A")
    lst.addBack("B")
    lst.moveToFront(a)
    assert lst.toList() == ["A", "B"]
    checkConsistent(lst)


def testMoveOnlyItemToFront():
    lst = DoublyLinkedList()
    a = lst.addBack("A")
    lst.moveToFront(a)
    assert lst.toList() == ["A"]


def testClearAndLen():
    lst = DoublyLinkedList()
    for x in range(5):
        lst.addBack(x)
    assert len(lst) == 5
    lst.clear()
    assert len(lst) == 0 and lst.isEmpty()


def testManyOperationsStayConsistent():
    lst = DoublyLinkedList()
    nodes = []
    for x in range(50):
        nodes.append(lst.addBack(x))
    for n in nodes[::3]:
        lst.removeNode(n)
    for n in nodes[1::3]:
        lst.moveToFront(n)
    checkConsistent(lst)
