# LRU cache: a short list that drops whatever was used least recently.
# LRU means "least recently used".
#
# Two structures work together:
#   a doubly linked list keeps the ORDER, newest at the head and oldest at the tail
#   a hash map finds any entry at once, so we never walk the list to look for one
# So every operation is O(1).

from core.hashMap import HashMap
from core.linkedList import DoublyLinkedList


class CacheEntry:
    def __init__(self, key, value):
        self.key = key
        self.value = value


class LRUCache:
    def __init__(self, capacity):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.order = DoublyLinkedList()      # newest first
        self.nodes = HashMap()               # key -> its node in the list
        self.size = 0

    # ---------------- using the cache ----------------
    def access(self, key, value):
        # Use key: put it at the front. If it is new and the cache is full, the oldest
        # entry is dropped. Returns the dropped key, or None. O(1)
        if self.nodes.contains(key):
            node = self.nodes.get(key)
            node.value.value = value
            self.order.moveToFront(node)
            return None
        node = self.order.addFront(CacheEntry(key, value))
        self.nodes.put(key, node)
        self.size += 1
        if self.size > self.capacity:
            return self.evictLeastRecent()
        return None

    def get(self, key, default=None):
        # The value for key. Counts as a use, so it moves to the front. O(1)
        node = self.nodes.get(key)
        if node is None:
            return default
        self.order.moveToFront(node)
        return node.value.value

    def peek(self, key, default=None):
        # The value for key without counting as a use. O(1)
        node = self.nodes.get(key)
        if node is None:
            return default
        return node.value.value

    def contains(self, key):
        return self.nodes.contains(key)

    # ---------------- removing ----------------
    def remove(self, key):
        # Take key out (for example when its file was deleted). True if it was there. O(1)
        node = self.nodes.get(key)
        if node is None:
            return False
        self.order.removeNode(node)
        self.nodes.remove(key)
        self.size -= 1
        return True

    def evictLeastRecent(self):
        # Drop the oldest entry and return its key. O(1)
        if self.size == 0:
            raise IndexError("cache is empty")
        entry = self.order.removeBack()
        self.nodes.remove(entry.key)
        self.size -= 1
        return entry.key

    def clear(self):
        self.order = DoublyLinkedList()
        self.nodes = HashMap()
        self.size = 0

    # ---------------- reading everything ----------------
    def getAll(self):
        # All values, newest first. O(n)
        result = []
        node = self.order.head
        while node is not None:
            result.append(node.value.value)
            node = node.next
        return result

    def keys(self):
        # All keys, newest first. O(n)
        result = []
        node = self.order.head
        while node is not None:
            result.append(node.value.key)
            node = node.next
        return result

    def isEmpty(self):
        return self.size == 0

    def __len__(self):
        return self.size
