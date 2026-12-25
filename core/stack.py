# Stack: a pile of plates. Last in, first out (LIFO).
# Used for Back/Forward in the explorer and for Undo.


class Stack:
    def __init__(self):
        self.items = []      # the end of the list is the top of the stack
        self.size = 0        # how many items

    def push(self, item):
        # Put item on top. O(1)
        self.items.append(item)
        self.size += 1

    def pop(self):
        # Remove and return the top item. O(1)
        if self.isEmpty():
            raise IndexError("stack is empty")
        self.size -= 1
        return self.items.pop()

    def peek(self):
        # Look at the top item without removing it. O(1)
        if self.isEmpty():
            raise IndexError("stack is empty")
        return self.items[self.size - 1]

    def isEmpty(self):
        return self.size == 0

    def clear(self):
        # Used when a new folder is opened: the Forward pile is emptied
        self.items = []
        self.size = 0

    def itemsTopFirst(self):
        # Copy of the items, newest first (for showing history). O(n)
        result = []
        i = self.size - 1
        while i >= 0:
            result.append(self.items[i])
            i -= 1
        return result

    def __len__(self):
        return self.size
