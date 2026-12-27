# Feature 8: the Cleanup Advisor. The user says how much space is needed, reviews the suggested
# files, and the ticked ones go to the bin. Suggesting changes nothing.
# It only shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

from features.cleanupAdvisor import acceptSuggestions, checkChosen, checkUsers, hasOtherCopy, suggestCleanup
from features.explorer import formatSize, isInside
from features.organizer import countText
from features.safeDelete import parentPath
from ui.deleteFlow import makeRoom
from ui.display import colorOf, dotIcon, kindOf
from ui.widgets import ShortLabel, TickDelegate, fillRow, makeCard, makeTable, makeTableCard

megabyte = 1024 * 1024
tickColumn, nameColumn, folderColumn, sizeColumn = 0, 1, 2, 3


class AdvisorPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.plan = None                             # the CleanupPlan that is shown, or None
        self.ticks = []                              # True or False for every suggestion of the plan
        self.wasDropped = False                      # True if there was a plan, but it is not right any more
        self.targetBox = QSpinBox()
        self.targetBox.setRange(1, 1000000)
        self.targetBox.setSingleStep(10)
        self.targetBox.setGroupSeparatorShown(True)
        self.targetBox.setSuffix(" MB")
        self.targetBox.setValue(100)
        self.suggestButton = QPushButton("Get suggestions")
        self.sizeLabel = QLabel("-")                 # the big number: the size of the ticked files
        self.sizeLabel.setObjectName("bigValue")
        self.countLabel = ShortLabel()
        self.targetLabel = ShortLabel()              # if the target was reached, or what to do now
        self.targetLabel.setObjectName("rowName")
        self.table = makeTable(["", "FILE", "FOLDER", "SIZE", "SCORE", "WHY"],
                               [(0, 38), (3, 74), (4, 58), (5, 165)])
        for column in [nameColumn, folderColumn]:    # these two share the free room
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        self.table.setWordWrap(True)                 # the reasons can take two lines
        self.table.verticalHeader().setDefaultSectionSize(50)
        self.table.setItemDelegateForColumn(tickColumn, TickDelegate(self.table))
        self.skippedTable = makeTable(["FILE", "WHY IT STAYS"], [])
        self.skippedTable.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.skippedTable.setMinimumHeight(74)       # one row, so three notes fit in the smallest window too
        for table in [self.table, self.skippedTable]:
            table.setSelectionMode(table.SelectionMode.NoSelection)            # the ticks choose, not a selection
            table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.notesLabel = QLabel("")
        self.notesLabel.setObjectName("problem")
        self.tickAllButton = QPushButton("Tick all")
        self.tickAllButton.setObjectName("quiet")
        self.untickAllButton = QPushButton("Untick all")
        self.untickAllButton.setObjectName("quiet")
        self.moveButton = QPushButton("Move to the bin")
        self.moveButton.setObjectName("danger")
        self.buildLayout()
        self.suggestButton.clicked.connect(self.suggestClicked)
        self.table.itemChanged.connect(self.tickChanged)
        self.tickAllButton.clicked.connect(lambda: self.setAllTicks(True))
        self.untickAllButton.clicked.connect(lambda: self.setAllTicks(False))
        self.moveButton.clicked.connect(self.moveClicked)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        title = QLabel("Cleanup Advisor")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        callout = makeCard("callout")                # the yellow box
        inside = QVBoxLayout(callout)
        inside.setContentsMargins(20, 10, 20, 8)
        inside.setSpacing(4)
        question = QHBoxLayout()
        question.addWidget(QLabel("How much space do you need?"))
        question.addWidget(self.targetBox)
        question.addStretch()
        question.addWidget(self.suggestButton)
        inside.addLayout(question)
        answer = QHBoxLayout()
        answer.setSpacing(18)
        answer.addWidget(self.sizeLabel)
        words = QVBoxLayout()
        words.setSpacing(0)
        words.addStretch()
        words.addWidget(self.targetLabel)
        words.addWidget(self.countLabel)
        words.addStretch()
        answer.addLayout(words, 1)
        inside.addLayout(answer)
        layout.addWidget(callout)

        card = makeTableCard("SUGGESTIONS", "They go to the bin. The space is free only after the bin is emptied.",
                             self.table, [self.tickAllButton, self.untickAllButton, self.moveButton])
        card.layout().insertWidget(2, self.notesLabel)                         # between the table and the buttons
        layout.addWidget(card, 3)
        layout.addWidget(makeTableCard("KEPT ON PURPOSE", "Good candidates that must stay.",
                                       self.skippedTable, []), 2)

    # ---------------- showing ----------------
    def refresh(self):
        # It also runs after a failed job and after the theme button. Then the list that the user has
        # reviewed must not be lost, so the plan is dropped only if it does not fit the tree any more
        self.suggestButton.setEnabled(self.window.state.explorer.root is not None)
        if self.plan is not None and not self.planFits():
            self.dropPlan()
        self.showPlan()

    def planFits(self):
        # True if every suggested file is still in the open tree, at the same path. O(s * depth).
        # A plan without files has no ticks to lose, and an Undo can make it wrong, so it never stays
        for suggestion in self.plan.suggestions:
            node = suggestion.node
            if not isInside(node, self.window.state.explorer.root) or node.path() != suggestion.path:
                return False
        return len(self.plan.suggestions) > 0

    def dropPlan(self):
        self.plan = None
        self.ticks = []
        self.wasDropped = True

    def showPlan(self):
        # Fill the page from self.plan and self.ticks
        plan = self.plan
        self.fillTable([] if plan is None else plan.suggestions)
        self.fillSkipped([] if plan is None else plan.skipped)
        notes = [] if plan is None else plan.notes
        self.notesLabel.setText("\n".join(notes))
        self.notesLabel.setVisible(len(notes) > 0)
        self.targetLabel.showText(self.targetText())
        self.showTicked()

    def targetText(self):
        if self.window.state.explorer.root is None:
            return "Choose a folder first."
        if self.plan is None:
            return "Press Get suggestions again." if self.wasDropped else "Press Get suggestions to see what can go."
        if len(self.plan.suggestions) == 0:
            return "Nothing to suggest: no file here can go."
        if self.plan.isReached:
            return "Target reached: found " + formatSize(self.plan.total) + "."
        return "Target not reached: found only " + formatSize(self.plan.total) + "."

    def showTicked(self):
        # Everything that follows the ticks: the big number, the count and the buttons
        chosen = self.chosen()
        if self.plan is None:
            self.sizeLabel.setText("-")
            self.countLabel.showText("")
        else:
            self.sizeLabel.setText(formatSize(sizeOf(chosen)))
            self.countLabel.showText(str(len(chosen)) + " of " + countText(len(self.ticks))
                                     + " ticked · you asked for " + formatSize(self.plan.targetSize))
        self.tickAllButton.setEnabled(len(chosen) < len(self.ticks))
        self.untickAllButton.setEnabled(len(chosen) > 0)
        self.moveButton.setEnabled(len(chosen) > 0)
        self.moveButton.setText("Move " + countText(len(chosen)) + " to the bin" if len(chosen) > 0
                                else "Move to the bin")

    def fillTable(self, suggestions):
        # Setting a tick sends itemChanged, as if the user had clicked. So no signals while we fill
        self.table.blockSignals(True)
        self.table.setRowCount(len(suggestions))
        for row in range(len(suggestions)):
            suggestion = suggestions[row]
            node = suggestion.node
            folder = parentPath(suggestion.path)
            fillRow(self.table, row, ["", node.name, self.shortFolder(folder), formatSize(suggestion.size),
                                      str(suggestion.score), ", ".join(suggestion.reasons)], sizeColumn)
            self.table.item(row, folderColumn).setToolTip(folder)
            self.table.item(row, nameColumn).setIcon(dotIcon(colorOf(kindOf(node), self.window.colors.isDark)))
            self.table.item(row, tickColumn).setCheckState(tickState(self.ticks[row]))
        self.table.blockSignals(False)

    def shortFolder(self, folder):
        # The folder below the open one, like "Videos". The full path would be cut off in the table
        rootPath = self.window.state.explorer.root.path()
        if folder == rootPath:
            return "(top folder)"
        return folder[len(rootPath):].lstrip("/")    # a drive root such as C:/ already ends with a slash

    def fillSkipped(self, skipped):
        self.skippedTable.setRowCount(len(skipped))
        for row in range(len(skipped)):
            node, reason = skipped[row]
            fillRow(self.skippedTable, row, [node.name, reason], -1)
            nameCell = self.skippedTable.item(row, 0)
            nameCell.setIcon(dotIcon(colorOf(kindOf(node), self.window.colors.isDark)))
            nameCell.setToolTip(node.path())         # two files can have the same name

    # ---------------- the ticks ----------------
    def chosen(self):
        # The ticked suggestions, in the order of the plan
        result = []
        for i in range(len(self.ticks)):
            if self.ticks[i]:
                result.append(self.plan.suggestions[i])
        return result

    def tickChanged(self, item):
        # The user clicked a tick box
        if item.column() == tickColumn:
            self.ticks[item.row()] = item.checkState() == Qt.CheckState.Checked
            self.showTicked()

    def setAllTicks(self, isOn):
        self.ticks = [isOn] * len(self.ticks)
        self.showPlan()

    # ---------------- getting suggestions ----------------
    def suggestClicked(self):
        try:
            self.getSuggestions(self.targetBox.value() * megabyte)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def getSuggestions(self, targetSize):
        # targetSize is in bytes
        state = self.window.state
        if state.explorer.root is None:
            self.window.showError("Choose a folder first.")
            return
        self.window.runInBackground("Looking for files that can go ...",
                                    lambda: suggestCleanup(state, targetSize), self.suggested)

    def suggested(self, plan):
        self.plan = plan
        self.ticks = [True] * len(plan.suggestions)
        self.wasDropped = False
        self.showPlan()
        self.table.scrollToTop()
        self.skippedTable.scrollToTop()

    # ---------------- accepting: check, ask, make room, move ----------------
    # The order matters. makeRoom deletes old items forever, so everything that can refuse
    # the cleanup comes before it
    def moveClicked(self):
        # Step 1: check in the background. If the backend refuses, the window shows the reason,
        # and refresh() keeps the plan and the ticks
        try:
            chosen = self.chosen()
            if len(chosen) == 0:
                self.window.showError("Tick at least one file first.")
                return
            state = self.window.state
            plan = self.plan

            def check():
                checkUsers(state, chosen, checkChosen(state, plan, chosen))
                for suggestion in chosen:            # the other copy can be gone since the plan was made
                    if suggestion.group is not None and not hasOtherCopy(state, suggestion):
                        raise ValueError(suggestion.node.name + " is the last copy now, so it must stay. "
                                         "Untick it or ask for new suggestions")

            self.window.runInBackground("Checking " + countText(len(chosen)) + " ...", check,
                                        lambda result: self.checked(plan, chosen))
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def checked(self, plan, chosen):
        # Step 2: ask. Step 3: make room, which asks by itself if old items must go
        if self.askToMove(chosen):
            makeRoom(self.window, len(chosen), lambda: self.moveNow(plan, chosen))

    def askToMove(self, chosen):
        items = []
        for suggestion in chosen:
            items.append((suggestion.node.name, parentPath(suggestion.path), formatSize(suggestion.size)))
        what = "Move " + countText(len(chosen)) + " to the bin"
        message = "Together " + formatSize(sizeOf(chosen)) + ". One Undo brings all of it back. " \
                  "The space is free only after the bin is emptied."
        return self.window.askUser(what, message, items, [], what)

    def moveNow(self, plan, chosen):
        # Step 4: only after yes, and when the bin has room
        state = self.window.state
        self.window.runInBackground("Moving " + countText(len(chosen)) + " to the bin ...",
                                    lambda: acceptSuggestions(state, plan, chosen), self.moved)

    def moved(self, result):
        self.dropPlan()                              # a plan works once
        self.window.refresh()
        text = "Moved " + countText(result.moved) + " (" + formatSize(result.movedSize) + ") to the bin."
        if result.moved > 0:
            text += " One Undo brings all of it back."
        self.window.statusBar().showMessage(text, 10000)
        if len(result.problems) > 0:
            lines = []
            for path, reason in result.problems:
                lines.append(path + "   " + reason)
            self.window.showLines("Files that could not be moved", lines)


# ---------------- small helpers ----------------
def sizeOf(suggestions):
    total = 0
    for suggestion in suggestions:
        total += suggestion.size
    return total


def tickState(isOn):
    return Qt.CheckState.Checked if isOn else Qt.CheckState.Unchecked
