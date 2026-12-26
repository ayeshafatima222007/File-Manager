import pytest
from core.queue import Queue


def testStartsEmpty():
    q = Queue()
    assert q.isEmpty()
    assert q.size == 0
    assert len(q) == 0
    assert q.toList() == []


def testFirstInFirstOut():
    q = Queue()
    q.enqueue("a")
    q.enqueue("b")
    q.enqueue("c")
    assert q.dequeue() == "a"
    assert q.dequeue() == "b"
    assert q.dequeue() == "c"
    assert q.isEmpty()


def testPeekDoesNotRemove():
    q = Queue()
    q.enqueue(1)
    q.enqueue(2)
    assert q.peek() == 1
    assert q.peek() == 1
    assert q.size == 2
    assert q.toList() == [1, 2]


def testSizeAfterEachOperation():
    q = Queue()
    q.enqueue("a")
    assert q.size == 1
    q.enqueue("b")
    assert q.size == 2
    q.peek()
    assert q.size == 2
    q.toList()
    assert q.size == 2
    q.dequeue()
    assert q.size == 1
    assert len(q) == 1
    q.clear()
    assert q.size == 0


def testDequeueAndPeekOnEmptyRaise():
    q = Queue()
    with pytest.raises(IndexError, match="queue is empty"):
        q.dequeue()
    with pytest.raises(IndexError, match="queue is empty"):
        q.peek()
    assert q.size == 0                  # a failed dequeue must not change the size


def testUseAgainAfterEmptied():
    q = Queue()
    q.enqueue(1)
    assert q.dequeue() == 1
    with pytest.raises(IndexError):
        q.dequeue()
    q.enqueue(2)
    q.enqueue(3)
    assert q.peek() == 2
    assert q.toList() == [2, 3]
    assert q.dequeue() == 2
    assert q.dequeue() == 3
    assert q.isEmpty()


def testMixedEnqueueAndDequeue():
    q = Queue()
    q.enqueue(1)
    q.enqueue(2)
    assert q.dequeue() == 1
    q.enqueue(3)
    assert q.dequeue() == 2
    q.enqueue(4)
    q.enqueue(5)
    assert q.toList() == [3, 4, 5]
    assert q.dequeue() == 3
    assert q.size == 2


def testClear():
    q = Queue()
    q.enqueue(1)
    q.enqueue(2)
    q.clear()
    assert q.isEmpty()
    assert q.toList() == []
    with pytest.raises(IndexError):
        q.peek()
    q.enqueue(3)                        # nothing old may come back
    assert q.dequeue() == 3
    assert q.isEmpty()


def testToListIsACopy():
    q = Queue()
    for x in [1, 2, 3]:
        q.enqueue(x)
    items = q.toList()
    assert items == [1, 2, 3]
    items.append(99)
    assert q.toList() == [1, 2, 3]
    assert q.size == 3


def testNoneIsANormalItem():
    q = Queue()
    q.enqueue(None)
    q.enqueue("a")
    assert not q.isEmpty()
    assert q.size == 2
    assert q.peek() is None
    assert q.dequeue() is None
    assert q.dequeue() == "a"
    assert q.isEmpty()


def testManyItemsKeepTheirOrder():
    q = Queue()
    for x in range(10000):
        q.enqueue(x)
    assert q.size == 10000
    for x in range(10000):
        assert q.dequeue() == x
    assert q.isEmpty()
