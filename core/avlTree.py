# AVL tree: a binary search tree that keeps itself balanced.
# Smaller keys go left, bigger keys go right. After every insert or delete, if one
# side gets 2 levels taller than the other, we rotate to fix it. So the height
# stays about log2(n), and find, insert and delete are always O(log n).
#
# Used as the file-name index: key = lowercase file name, value = the file's tree node.
# One key can hold many values, because two folders can contain the same file name.


class AVLNode:
    def __init__(self, key, value):
        self.key = key
        self.values = [value]        # everything stored under this key
        self.left = None             # subtree of smaller keys
        self.right = None            # subtree of bigger keys
        self.height = 1              # levels from this node down to its deepest leaf


class AVLTree:
    def __init__(self):
        self.root = None
        self.size = 0                # how many values are stored (not how many keys)

    # ---------------- public operations ----------------
    def insert(self, key, value):
        # Add value under key. O(log n)
        self.root = self.insertNode(self.root, key, value)
        self.size += 1

    def find(self, key):
        # List of every value stored under key (empty list if none). O(log n)
        node = self.findNode(key)
        result = []
        if node is not None:
            for value in node.values:
                result.append(value)
        return result

    def contains(self, key):
        return self.findNode(key) is not None

    def remove(self, key, value):
        # Remove one value from key. If it was the last value, the key goes too.
        # Returns True if something was removed. O(log n)
        node = self.findNode(key)
        if node is None:
            return False
        found = False
        for i in range(len(node.values)):
            if node.values[i] == value:
                node.values.pop(i)
                found = True
                break
        if not found:
            return False
        self.size -= 1
        if len(node.values) == 0:
            self.root = self.deleteKey(self.root, key)
        return True

    def prefixSearch(self, prefix):
        # Every value whose key starts with prefix, in alphabetical order of the keys.
        # O(log n + k) for k results
        result = []
        self.collect(self.root, prefix, result)
        return result

    def keys(self):
        # All keys in alphabetical order (in-order walk)
        result = []
        self.walk(self.root, result)
        return result

    def height(self):
        return self.heightOf(self.root)

    def isEmpty(self):
        return self.root is None

    def clear(self):
        self.root = None
        self.size = 0

    def isValid(self):
        # Checks the three AVL promises: keys in order, heights right, sides within 1
        return self.check(self.root, None, None) >= 0

    # ---------------- finding ----------------
    def findNode(self, key):
        node = self.root
        while node is not None:
            if key < node.key:
                node = node.left
            elif key > node.key:
                node = node.right
            else:
                return node
        return None

    def collect(self, node, prefix, result):
        # Keys that start with prefix sit side by side in sorted order, starting at the
        # first key that is >= prefix. So we skip whole subtrees that cannot match.
        if node is None:
            return
        if node.key < prefix:
            # this key and everything to its left is too small
            self.collect(node.right, prefix, result)
            return
        self.collect(node.left, prefix, result)
        if node.key.startswith(prefix):
            for value in node.values:
                result.append(value)
            self.collect(node.right, prefix, result)
        # else: key >= prefix but does not start with it, so we are past the matches.
        # Everything to the right is bigger still, so stop here.

    def walk(self, node, result):
        if node is None:
            return
        self.walk(node.left, result)
        result.append(node.key)
        self.walk(node.right, result)

    # ---------------- inserting ----------------
    def insertNode(self, node, key, value):
        if node is None:
            return AVLNode(key, value)
        if key < node.key:
            node.left = self.insertNode(node.left, key, value)
        elif key > node.key:
            node.right = self.insertNode(node.right, key, value)
        else:
            node.values.append(value)    # same key: no change to the shape
            return node
        return self.rebalance(node)

    # ---------------- deleting ----------------
    def deleteKey(self, node, key):
        # Remove the node holding key and return the new root of this subtree
        if node is None:
            return None
        if key < node.key:
            node.left = self.deleteKey(node.left, key)
        elif key > node.key:
            node.right = self.deleteKey(node.right, key)
        else:
            if node.left is None:        # 0 or 1 child: the child takes its place
                return node.right
            if node.right is None:
                return node.left
            # 2 children: copy in the next bigger key (smallest on the right),
            # then delete that one from the right side
            successor = node.right
            while successor.left is not None:
                successor = successor.left
            node.key = successor.key
            node.values = successor.values
            node.right = self.deleteKey(node.right, successor.key)
        return self.rebalance(node)

    # ---------------- balancing ----------------
    def heightOf(self, node):
        if node is None:
            return 0
        return node.height

    def updateHeight(self, node):
        left = self.heightOf(node.left)
        right = self.heightOf(node.right)
        if left > right:
            node.height = 1 + left
        else:
            node.height = 1 + right

    def balanceOf(self, node):
        # Positive: left side is taller. Negative: right side is taller
        return self.heightOf(node.left) - self.heightOf(node.right)

    def rotateRight(self, y):
        #       y            x
        #      / \          / \
        #     x   C   ->   A   y
        #    / \              / \
        #   A   B            B   C
        x = y.left
        y.left = x.right
        x.right = y
        self.updateHeight(y)
        self.updateHeight(x)
        return x

    def rotateLeft(self, x):
        #     x                y
        #    / \              / \
        #   A   y     ->     x   C
        #      / \          / \
        #     B   C        A   B
        y = x.right
        x.right = y.left
        y.left = x
        self.updateHeight(x)
        self.updateHeight(y)
        return y

    def rebalance(self, node):
        # Fix this node if one side is 2 taller. Returns the new root of this subtree
        self.updateHeight(node)
        balance = self.balanceOf(node)
        if balance > 1:                              # left side too tall
            if self.balanceOf(node.left) < 0:        # left-right case: bend it straight first
                node.left = self.rotateLeft(node.left)
            return self.rotateRight(node)
        if balance < -1:                             # right side too tall
            if self.balanceOf(node.right) > 0:       # right-left case
                node.right = self.rotateRight(node.right)
            return self.rotateLeft(node)
        return node

    # ---------------- checking (used by tests) ----------------
    def check(self, node, low, high):
        # Returns the height if this subtree is a valid AVL tree, otherwise -1
        if node is None:
            return 0
        if low is not None and node.key <= low:
            return -1
        if high is not None and node.key >= high:
            return -1
        leftHeight = self.check(node.left, low, node.key)
        rightHeight = self.check(node.right, node.key, high)
        if leftHeight < 0 or rightHeight < 0:
            return -1
        difference = leftHeight - rightHeight
        if difference > 1 or difference < -1:
            return -1
        if leftHeight > rightHeight:
            h = 1 + leftHeight
        else:
            h = 1 + rightHeight
        if h != node.height:
            return -1
        return h
