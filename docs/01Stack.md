# Stack (`core/stack.py`)

## In one sentence
A pile of plates: the last one placed is the first one taken (LIFO).

## How it works
The end of the Python list is the top of the pile.

```
push 1, push 2, push 3        pop        pop
[1]    [1,2]    [1,2,3]      -> 3  [1,2]  -> 2  [1]
                 top = 3
```

## Operations
| Operation | Speed | What it does |
|---|---|---|
| push | O(1) | add on top |
| pop | O(1) | remove and return the top |
| peek | O(1) | look at the top, do not remove |
| isEmpty / size | O(1) | |

Pop and peek on an empty stack raise an error, so the caller must check `isEmpty()` first.

## Where we use it
- **Back / Forward (Feature 1):** two stacks.
  - Open a folder: push the old one on Back, clear Forward.
  - Back: push current on Forward, pop Back.
  - Forward: push current on Back, pop Forward.
- **Undo (Feature 5):** every action is pushed; Undo pops the latest and does the opposite.

## Viva questions
- *Why a stack for Back?* The most recent folder is the first one to go back to. That is LIFO.
- *Why clear Forward when you open a new folder?* The old forward path no longer makes sense, like a web browser.
- *Why is undo a stack?* The last action done must be the first one undone.
