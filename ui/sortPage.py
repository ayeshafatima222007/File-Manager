# Feature 6: all six sorts on the same numbers, and how long each one takes.
# The numbers are made up, so no folder has to be open and no file is touched.
# It only shows data and calls the functions in features/.

from PyQt6.QtWidgets import (QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from features.organizer import compareSortPerformance, makeNumbers, mostNumbers
from ui.widgets import (MarkDelegate, ShareBarDelegate, fillRow, makeCard, makeChoices, makeTable,
                        makeTableCard, markRow, shareRole)

barColumn = 2

# The orders of makeNumbers, and what the result shows. The text does not look at the measured times
orders = [
    ("random", "Random numbers: the O(n^2) sorts compare far more pairs, so they fall behind as the list grows."),
    ("sorted", "Sorted numbers: bubble sort and insertion sort need only one pass, O(n), so they can win here."),
    ("reversed", "Reversed numbers: this is the worst case for bubble sort and insertion sort, O(n^2)."),
]


class SortPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.results = []                            # SortResult of the last comparison, fastest first
        self.countBox = QSpinBox()
        self.countBox.setRange(10, mostNumbers)
        self.countBox.setSingleStep(500)
        self.countBox.setGroupSeparatorShown(True)
        self.countBox.setValue(2000)
        self.orderChoices = makeChoices(self, ["Random", "Sorted", "Reversed"])
        self.compareButton = QPushButton("Compare")
        self.resultLabel = QLabel("Press Compare to run all six sorts on the same numbers.")
        self.resultLabel.setObjectName("rowName")
        self.explainLabel = QLabel("")
        self.explainLabel.setWordWrap(True)
        self.table = makeTable(["SORT", "TIME", "BAR", "SLOWER", "COMPLEXITY", "ORDER"],
                               [(0, 98), (1, 88), (2, 60), (3, 70), (5, 88)])
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionMode(self.table.SelectionMode.NoSelection)      # nothing to do with one row
        self.table.setItemDelegate(MarkDelegate(self.table))
        self.table.setItemDelegateForColumn(barColumn, ShareBarDelegate(self.table, window))
        self.table.setWordWrap(True)                 # a long complexity takes two lines in a small window
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.setMinimumHeight(317)             # all six rows, also in the smallest window
        self.buildLayout()
        self.compareButton.clicked.connect(self.compareClicked)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        title = QLabel("Sort comparison")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        top = makeCard()
        inside = QVBoxLayout(top)
        inside.setContentsMargins(14, 12, 14, 10)
        hint = QLabel("This sorts made-up numbers that look like file sizes. It never touches your files.")
        hint.setObjectName("muted")
        inside.addWidget(hint)
        row = QHBoxLayout()
        row.addWidget(QLabel("Numbers"))
        row.addWidget(self.countBox)
        for button in self.orderChoices.buttons():
            row.addWidget(button)
        row.addStretch()
        row.addWidget(self.compareButton)
        inside.addLayout(row)
        layout.addWidget(top)

        card = makeTableCard("RESULT", "Fastest first. A full bar is the slowest sort.", self.table, [])
        card.layout().insertWidget(1, self.resultLabel)
        card.layout().addWidget(self.explainLabel)
        layout.addWidget(card, 1)

    # ---------------- showing ----------------
    def refresh(self):
        # The result has nothing to do with the files, so it stays. Only the colours can be new
        self.fillTable()

    def fillTable(self):
        self.table.setRowCount(len(self.results))
        if len(self.results) == 0:
            return
        fastest = self.results[0].seconds
        slowest = self.results[-1].seconds
        for row in range(len(self.results)):
            result = self.results[row]
            time = format(result.seconds * 1000, ",.2f") + " ms"
            order = "same" if result.sameOrder else "DIFFERENT"
            fillRow(self.table, row, [result.name, time, "", slowerText(result.seconds, fastest),
                                      result.complexity, order], 1)
            share = result.seconds / slowest if slowest > 0 else 0.0       # a coarse clock can give 0
            self.table.item(row, barColumn).setData(shareRole, share)
            if not result.sameOrder:
                markRow(self.table, row, self.window.colors.dangerSoft)

    # ---------------- the user acts ----------------
    def compareClicked(self):
        try:
            count = self.countBox.value()
            order, explanation = orders[self.orderChoices.checkedId()]

            def compared(results):
                self.results = results
                self.resultLabel.setText(format(count, ",") + " numbers, " + order)
                self.explainLabel.setText(explanation)
                self.fillTable()

            self.window.runInBackground("Comparing the six sorts ...",
                                        lambda: compareSortPerformance(makeNumbers(count, order)), compared)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))


def slowerText(seconds, fastest):
    # How many times as long as the fastest sort. Not known if the clock gave 0 for that one
    if fastest <= 0:
        return "-"
    return format(seconds / fastest, ",.1f") + " x"
