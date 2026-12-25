# Heap: a pile that always keeps the most important item on top.
# We give it a rule, higherPriority(a, b), that says whether a belongs above b.
#   min-heap (smallest on top):  lambda a, b: a < b
#   max-heap (biggest on top):   lambda a, b: a > b
# So the same class works as a min-heap, a max-heap or a priority queue.
#
# It is stored in a plain list as a "complete binary tree":
#   the item at position i has its parent at (i - 1) // 2
#   and its children at 2 * i + 1 and 2 * i + 2


class Heap:
    def __init__(self, higherPriority):
        self.higherPriority = higherPriority
        self.items = []
        self.size = 0

    # ---------------- adding ----------------
    def push(self, item):
        # Put item at the end, then let it float up to its place. O(log n)
        self.items.append(item)
        self.size += 1
        self.siftUp(self.size - 1)

    # ---------------- reading and removing ----------------
    def peek(self):
        # The top item, without removing it. O(1)
        if self.size == 0:
            raise IndexError("heap is empty")
        return self.items[0]

    def pop(self):
        # Remove and return the top item. O(log n)
        if self.size == 0:
            raise IndexError("heap is empty")
        top = self.items[0]
        last = self.items.pop()
        self.size -= 1
        if self.size > 0:
            self.items[0] = last         # the last item takes the top place...
            self.siftDown(0)             # ...then sinks to where it belongs
        return top

    def replaceTop(self, item):
        # Remove the top and add item in one step. O(log n)
        if self.size == 0:
            raise IndexError("heap is empty")
        top = self.items[0]
        self.items[0] = item
        self.siftDown(0)
        return top

    def isEmpty(self):
        return self.size == 0

    def clear(self):
        self.items = []
        self.size = 0

    def toList(self):
        # The items in heap order (not sorted). For checking and debugging
        result = []
        for item in self.items:
            result.append(item)
        return result

    def __len__(self):
        return self.size

    # ---------------- inside work ----------------
    def siftUp(self, i):
        # While the item is more important than its parent, swap them
        while i > 0:
            parent = (i - 1) // 2
            if self.higherPriority(self.items[i], self.items[parent]):
                self.swap(i, parent)
                i = parent
            else:
                return

    def siftDown(self, i):
        # While a child is more important than the item, swap with the more important child
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            best = i
            if left < self.size and self.higherPriority(self.items[left], self.items[best]):
                best = left
            if right < self.size and self.higherPriority(self.items[right], self.items[best]):
                best = right
            if best == i:
                return
            self.swap(i, best)
            i = best

    def swap(self, i, j):
        temp = self.items[i]
        self.items[i] = self.items[j]
        self.items[j] = temp

    def isValid(self):
        # Checks the heap rule: no child is more important than its parent (for tests)
        for i in range(1, self.size):
            parent = (i - 1) // 2
            if self.higherPriority(self.items[i], self.items[parent]):
                return False
        return True
