# Queue: a line at a shop. First in, first out (FIFO).
# We will use it for BFS and for Kahn's topological sort in Feature 7.
# It is built on our doubly linked list: head is the front, tail is the back.

from core.linkedList import DoublyLinkedList


class Queue:
    def __init__(self):
        self.items = DoublyLinkedList()      # front of the queue is the head of the list
        self.size = 0                        # how many items

    def enqueue(self, item):
        # Add item at the back. O(1)
        self.items.addBack(item)
        self.size += 1

    def dequeue(self):
        # Remove and return the front item. O(1)
        if self.isEmpty():
            raise IndexError("queue is empty")
        self.size -= 1
        return self.items.removeFront()

    def peek(self):
        # Look at the front item without removing it. O(1)
        if self.isEmpty():
            raise IndexError("queue is empty")
        return self.items.head.value

    def isEmpty(self):
        return self.size == 0

    def clear(self):
        # Forget every item. O(1)
        self.items.clear()
        self.size = 0

    def toList(self):
        # Copy of the items, front to back. O(n)
        return self.items.toList()

    def __len__(self):
        return self.size
