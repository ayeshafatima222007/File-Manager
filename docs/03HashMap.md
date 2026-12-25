# Hash map (`core/hashMap.py`)

## In one sentence
Labelled lockers: you give a key, the map turns it into a locker number, and you go almost straight to it without checking all the others.

## The three ideas

### 1. The hash function: key -> number
```
hash("ab") = (0*31 + 97) * 31 + 98 = 3105        ('a' = 97, 'b' = 98)
```
For each letter: multiply what we have so far by 31, then add the letter's code. Same key always gives the same number. Numbers are kept below 1,000,000,007 so they stay small.

### 2. The index: number -> locker
```
index = hash % capacity          3105 % 8 = 1   ->  locker 1
```

### 3. Chaining: what if two keys want the same locker?
That is a **collision**. Each locker holds a small list, so both keys live there.
```
capacity 4
 0: [ ]
 1: [ "ab"=1 , "zz"=7 ]      <- collision: both landed here
 2: [ ]
 3: [ "cat"=5 ]
```
`"Aa"` and `"BB"` really do collide with this formula (both give 2112), and a test checks that both survive.

## Operations
| Operation | Speed | How |
|---|---|---|
| put | O(1) average | go to the locker, replace if the key exists, else add |
| get / contains | O(1) average | go to the locker, look through its few entries |
| remove | O(1) average | same, then drop the entry (last entry swaps into its place) |
| keys / values / items | O(n) | walk every locker |
| resize | O(n), but rare | see below |

"On average" because if every key landed in one locker the map would be a list and cost O(n). A good hash function and resizing keep lockers short.

## Load factor and resize
`load = size / capacity`. When it passes **0.75** the map doubles its lockers and places every entry again.

Why every entry again? The locker number is `hash % capacity`. When capacity changes, the same key can belong in a different locker, so entries cannot just be copied.

Same reasoning as the old dynamic array: the O(n) rebuild happens only after many cheap puts, so on average each put is O(1).

## Rules for use
- Keys are strings or whole numbers. Anything else raises `TypeError`.
- `get(key)` returns `None` for a missing key, so use `contains(key)` when `None` could be a real value.
- `remove(key)` returns `True` if it removed something, `False` if the key was not there.
- `size` is an attribute: write `m.size`, not `m.size()`.

## Where we use it
- Files by extension (`.pdf` -> list of files): Feature 2.
- Files grouped by size and then by hash: Feature 3 duplicates.
- LRU cache: key -> list node (Feature 4).
- Bin: ID -> list node (Feature 5).
- Organize rules: `.jpg` -> `Images` (Feature 6).
- Graph: file -> its neighbours (Features 7 and 8).

## Viva questions
- *Why did you write your own hash map and not use `dict`?* To show how it works inside. We use `hashlib` only for SHA-256 of file content.
- *How is your hash function different from SHA-256?* Ours is a tiny function that picks a locker number. SHA-256 makes a long fingerprint of file content.
- *What is a collision and how do you handle it?* Two keys in the same locker. We use chaining: each locker holds a list.
- *Why resize at 0.75?* Lockers stay short, so lookups stay fast, without wasting too much memory.
- *Why do you re-place every entry when resizing?* The locker number depends on the capacity.
- *What is the worst case?* All keys in one locker: O(n). Rare with a decent hash function and resizing.
