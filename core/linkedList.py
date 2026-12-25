# Doubly linked list: a chain where each item knows the one before and the one after.
# Used by the LRU cache (recent files) and the bin.
# We keep pointers to both ends (head and tail), so both ends are O(1).


class Node:
    def __init__(self, value):
        self.value = value
        self.prev = None     # the node before this one (towards the head)
        self.next = None     # the node after this one (towards the tail)


class DoublyLinkedList:
    def __init__(self):
        self.head = None     # first node
        self.tail = None     # last node
        self.size = 0        # how many nodes

    # ---------------- adding ----------------
    def addFront(self, value):
        # Put a new node at the start and return it. O(1)
        node = Node(value)
        self.linkFront(node)
        return node

    def addBack(self, value):
        # Put a new node at the end and return it. O(1)
        node = Node(value)
        self.linkBack(node)
        return node

    # ---------------- removing ----------------
    def removeNode(self, node):
        # Remove a node we already hold. O(1), no searching needed
        self.unlink(node)
        return node.value

    def removeFront(self):
        # Remove and return the value at the start. O(1)
        if self.head is None:
            raise IndexError("list is empty")
        return self.removeNode(self.head)

    def removeBack(self):
        # Remove and return the value at the end. O(1)
        if self.tail is None:
            raise IndexError("list is empty")
        return self.removeNode(self.tail)

    # ---------------- moving ----------------
    def moveToFront(self, node):
        # Take a node out of the middle and put it at the start. O(1)
        if node is self.head:
            return
        self.unlink(node)
        self.linkFront(node)

    # ---------------- reading ----------------
    def toList(self):
        # All values from front to back. O(n)
        result = []
        node = self.head
        while node is not None:
            result.append(node.value)
            node = node.next
        return result

    def isEmpty(self):
        return self.size == 0

    def clear(self):
        self.head = None
        self.tail = None
        self.size = 0

    def __len__(self):
        return self.size

    # ---------------- inside work ----------------
    def linkFront(self, node):
        # Connect a free node at the start
        node.prev = None
        node.next = self.head
        if self.head is not None:
            self.head.prev = node
        else:
            self.tail = node         # list was empty: node is also the tail
        self.head = node
        self.size += 1

    def linkBack(self, node):
        # Connect a free node at the end
        node.next = None
        node.prev = self.tail
        if self.tail is not None:
            self.tail.next = node
        else:
            self.head = node         # list was empty: node is also the head
        self.tail = node
        self.size += 1

    def unlink(self, node):
        # Cut a node out and join its two neighbours together
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self.head = node.next    # node was the head
        if node.next is not None:
            node.next.prev = node.prev
        else:
            self.tail = node.prev    # node was the tail
        node.prev = None
        node.next = None
        self.size -= 1
