# Graph: files as dots, and an arrow from a to b when "a uses b".
# A node is a text, because our hash map needs texts or whole numbers as keys.
# We keep adjacency lists in both directions, so both questions are fast:
# "what does a use?" and "what uses a?"

from core.hashMap import HashMap


class Graph:
    def __init__(self):
        self.usesMap = HashMap()         # node -> list of the nodes it uses
        self.usedByMap = HashMap()       # node -> list of the nodes that use it
        self.nodeCount = 0
        self.edgeCount = 0

    # ---------------- adding ----------------
    def addNode(self, f):
        # Nothing happens if it is already there. O(1) on average
        if self.hasNode(f):
            return
        self.usesMap.put(f, [])
        self.usedByMap.put(f, [])
        self.nodeCount += 1

    def addEdge(self, a, b):
        # "a uses b". Missing nodes are added. O(number of nodes that a uses)
        self.addNode(a)
        self.addNode(b)
        if a == b:
            return                       # a file that links to itself does not depend on another file
        usesOfA = self.usesMap.get(a)
        # look for a duplicate only here: the "used by" list of a popular file can be very long
        for node in usesOfA:
            if node == b:
                return
        usesOfA.append(b)
        self.usedByMap.get(b).append(a)
        self.edgeCount += 1

    # ---------------- removing ----------------
    def removeNode(self, f):
        # Remove f and its edges. True if it was there, False if not.
        # O(total length of the neighbour lists that f is in), at most O(V + E)
        if not self.hasNode(f):
            return False
        usesOfF = self.usesMap.get(f)
        usersOfF = self.usedByMap.get(f)
        for node in usesOfF:
            self.removeFromList(self.usedByMap.get(node), f)
        for node in usersOfF:
            self.removeFromList(self.usesMap.get(node), f)
        # an edge is never in both lists, because no node has an edge to itself
        self.edgeCount -= len(usesOfF) + len(usersOfF)
        self.usesMap.remove(f)
        self.usedByMap.remove(f)
        self.nodeCount -= 1
        return True

    # ---------------- reading ----------------
    def hasNode(self, f):
        # O(1) on average
        return self.usesMap.contains(f)

    def nodes(self):
        # All nodes, in the order of the hash map, not in the order of adding. O(V)
        return self.usesMap.keys()

    def uses(self, f):
        # Copy of the nodes that f uses. O(length of the list)
        return self.copyOfList(self.usesMap, f)

    def usedBy(self, f):
        # Copy of the nodes that use f. O(length of the list)
        return self.copyOfList(self.usedByMap, f)

    # ---------------- inside work ----------------
    def copyOfList(self, listMap, f):
        # A copy, so the caller cannot damage the graph. O(length of the list)
        if not self.hasNode(f):
            raise ValueError("not in the graph: " + str(f))
        result = []
        for node in listMap.get(f):
            result.append(node)
        return result

    def removeFromList(self, items, f):
        # Take f out and keep the order of the others. O(length of the list)
        for i in range(len(items)):
            if items[i] == f:
                items.pop(i)
                return
