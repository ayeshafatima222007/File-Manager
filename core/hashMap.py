# Hash map: labelled lockers. Give a key, jump almost straight to its locker.
# We use chaining: each locker (bucket) holds a small list of entries, so two keys
# that land in the same locker can live together.
# Keys must be strings or whole numbers.


class Entry:
    def __init__(self, key, value):
        self.key = key
        self.value = value


class HashMap:
    LOAD_LIMIT = 0.75        # resize when size / capacity goes above this

    def __init__(self, capacity=8):
        if capacity < 1:
            capacity = 1
        self.capacity = capacity
        self.size = 0                       # how many entries
        self.buckets = self.makeBuckets(capacity)

    # ---------------- the hash function ----------------
    def hashKey(self, key):
        # Turn a key into a whole number. Same key always gives the same number
        if isinstance(key, str):
            h = 0
            for ch in key:
                h = (h * 31 + ord(ch)) % 1000000007
            return h
        if isinstance(key, int):
            return abs(key) % 1000000007
        raise TypeError("keys must be strings or whole numbers")

    def indexFor(self, key):
        # Which locker this key belongs in
        return self.hashKey(key) % self.capacity

    # ---------------- adding and changing ----------------
    def put(self, key, value):
        # Add the key, or replace its value if it exists. O(1) on average
        bucket = self.buckets[self.indexFor(key)]
        for entry in bucket:
            if entry.key == key:
                entry.value = value
                return
        bucket.append(Entry(key, value))
        self.size += 1
        if self.size / self.capacity > self.LOAD_LIMIT:
            self.resize()

    # ---------------- reading ----------------
    def get(self, key, default=None):
        # Value for key, or default if it is missing. O(1) on average
        bucket = self.buckets[self.indexFor(key)]
        for entry in bucket:
            if entry.key == key:
                return entry.value
        return default

    def contains(self, key):
        bucket = self.buckets[self.indexFor(key)]
        for entry in bucket:
            if entry.key == key:
                return True
        return False

    # ---------------- removing ----------------
    def remove(self, key):
        # Remove the key. Returns True if it was there, False if not. O(1) on average
        bucket = self.buckets[self.indexFor(key)]
        for i in range(len(bucket)):
            if bucket[i].key == key:
                # swap the last entry into this place, then drop the last one
                bucket[i] = bucket[len(bucket) - 1]
                bucket.pop()
                self.size -= 1
                return True
        return False

    def clear(self):
        self.buckets = self.makeBuckets(self.capacity)
        self.size = 0

    # ---------------- going through everything ----------------
    def keys(self):
        result = []
        for bucket in self.buckets:
            for entry in bucket:
                result.append(entry.key)
        return result

    def values(self):
        result = []
        for bucket in self.buckets:
            for entry in bucket:
                result.append(entry.value)
        return result

    def items(self):
        # List of (key, value) pairs
        result = []
        for bucket in self.buckets:
            for entry in bucket:
                result.append((entry.key, entry.value))
        return result

    def isEmpty(self):
        return self.size == 0

    def __len__(self):
        return self.size

    # ---------------- inside work ----------------
    def makeBuckets(self, count):
        buckets = []
        for _ in range(count):
            buckets.append([])
        return buckets

    def resize(self):
        # Double the lockers and place every entry again. O(n), but rare
        oldBuckets = self.buckets
        self.capacity = self.capacity * 2
        self.buckets = self.makeBuckets(self.capacity)
        for bucket in oldBuckets:
            for entry in bucket:
                # the index depends on capacity, so every entry must be re-placed
                self.buckets[self.indexFor(entry.key)].append(entry)
