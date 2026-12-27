# Feature 6: put the files of one folder into subfolders, by type or by month.
# First a preview, which changes nothing. Files move only after the user has seen it and said yes.
# It only shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QGridLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from features.explorer import formatSize
from features.organizer import countText, organizeByDate, organizeByType, previewOrganize
from ui.display import colorOf, dotIcon, kindOf
from ui.widgets import (MarkDelegate, ShortLabel, fillRow, makeCard, makeChoices, makeTable, makeTableCard,
                        markRow)

modes = ["type", "date"]                             # of the backend, in the order of the two choices
cardsInRow = 3
namesOnCard = 3                                      # a card shows only the first file names


class OrganizePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.preview = None                          # the OrganizePreview that is shown, or None
        self.groups = []                             # its moves: one list for each target folder
        self.pathLabel = ShortLabel()
        self.pathLabel.setObjectName("rowName")
        self.modeChoices = makeChoices(self, ["By type", "By month"])
        self.previewButton = QPushButton("Show preview")
        self.messageLabel = QLabel("")               # stands in the place of the cards if there are none
        self.messageLabel.setObjectName("muted")
        self.messageLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cardArea = QScrollArea()
        self.cardArea.setWidgetResizable(True)
        self.cardArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cardArea.setMinimumHeight(138)          # one row of cards, also in the smallest window
        self.unreadLabel = QLabel("")
        self.unreadLabel.setObjectName("problem")
        self.table = makeTable(["FILE", "TARGET FOLDER", "NEW NAME", "NOTE"], [(1, 115)])
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionMode(self.table.SelectionMode.NoSelection)      # nothing to do with one row
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setItemDelegate(MarkDelegate(self.table))
        self.stayLabel = QLabel("")
        self.stayLabel.setObjectName("muted")
        self.stayButton = QPushButton("Show")
        self.stayButton.setObjectName("quiet")
        self.organizeButton = QPushButton("Organize")
        self.buildLayout()
        self.modeChoices.idToggled.connect(lambda number, isOn: self.dropPreview())
        self.previewButton.clicked.connect(self.previewClicked)
        self.stayButton.clicked.connect(self.stayClicked)
        self.organizeButton.clicked.connect(self.organizeClicked)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        title = QLabel("Organize")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        top = makeCard()
        inside = QVBoxLayout(top)
        inside.setContentsMargins(14, 12, 14, 10)
        inside.addWidget(self.pathLabel)
        hint = QLabel("Only the files directly in this folder move. Subfolders stay as they are.\n"
                      "For another folder, open it on the Explorer page.")
        hint.setObjectName("muted")
        inside.addWidget(hint)
        row = QHBoxLayout()
        for button in self.modeChoices.buttons():
            row.addWidget(button)
        row.addStretch()
        row.addWidget(self.previewButton)
        inside.addLayout(row)
        layout.addWidget(top)

        layout.addWidget(self.messageLabel, 1)
        layout.addWidget(self.cardArea, 1)
        layout.addWidget(self.unreadLabel)
        layout.addWidget(makeTableCard("EVERY MOVE", "Files move only after you say yes.", self.table,
                                       [self.stayLabel, self.stayButton, self.organizeButton]), 1)

    # ---------------- showing ----------------
    def refresh(self):
        # Something may have changed, and the preview keeps nodes of the tree. So it is dropped
        folder = self.window.state.explorer.current
        self.pathLabel.showText("No folder is open." if folder is None else folder.path())
        self.previewButton.setEnabled(folder is not None)
        self.dropPreview()

    def dropPreview(self):
        self.preview = None
        self.showPreview()

    def showPreview(self):
        # Fill the page from self.preview. It must not call window.refresh(), which drops the preview
        preview = self.preview
        moves = [] if preview is None else preview.moves
        self.groups = groupMoves(moves)
        self.fillCards()
        self.fillTable(moves)
        self.messageLabel.setText(self.messageText())
        self.messageLabel.setVisible(len(moves) == 0)
        self.cardArea.setVisible(len(moves) > 0)
        # without moves nobody asked for the links, so the list of problems can be an old one
        unread = len(self.window.state.links.problems) if len(moves) > 0 else 0
        self.unreadLabel.setText(countText(unread) + " could not be read, so warnings may be missing.")
        self.unreadLabel.setVisible(unread > 0)
        staying = 0 if preview is None else len(preview.leftOut)
        self.stayLabel.setText(countText(staying) + (" stays here" if staying == 1 else " stay here"))
        self.stayLabel.setVisible(staying > 0)
        self.stayButton.setVisible(staying > 0)
        self.organizeButton.setText("Organize" if len(moves) == 0 else "Organize " + countText(len(moves)))
        self.organizeButton.setEnabled(len(moves) > 0)

    def messageText(self):
        if self.window.state.explorer.current is None:
            return "Choose a folder first."
        if self.preview is None:
            return "Press Show preview to see where every file would go."
        return "Nothing to organize: no file directly in this folder can move."

    def fillCards(self):
        # One card for each target folder. setWidget deletes the old cards
        inside = QWidget()
        inside.setObjectName("boxInside")
        grid = QGridLayout(inside)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        for column in range(cardsInRow):
            grid.setColumnStretch(column, 1)         # all columns are equally wide
        for i in range(len(self.groups)):
            grid.addWidget(self.makeFolderCard(self.groups[i]), i // cardsInRow, i % cardsInRow)
        grid.setRowStretch(len(self.groups), 1)      # the free room goes below the last row
        self.cardArea.setWidget(inside)

    def makeFolderCard(self, moves):
        name = moves[0].folderName
        card = makeCard()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(2)
        top = QHBoxLayout()
        if self.preview.mode == "type":              # all files of this card are of one kind
            dot = QLabel()
            color = colorOf(kindOf(moves[0].node), self.window.colors.isDark)
            dot.setPixmap(dotIcon(color).pixmap(14, 14))
            top.addWidget(dot)
        nameLabel = ShortLabel(name)
        nameLabel.setObjectName("rowName")
        top.addWidget(nameLabel, 1)
        if name in self.preview.newFolders:
            newLabel = QLabel("new folder")
            newLabel.setObjectName("muted")
            top.addWidget(newLabel)
        layout.addLayout(top)
        layout.addWidget(QLabel(countText(len(moves)) + " · " + formatSize(sizeOf(moves))))
        for move in moves[:namesOnCard]:
            fileLabel = ShortLabel(move.node.name)
            fileLabel.setObjectName("muted")
            layout.addWidget(fileLabel)
        if len(moves) > namesOnCard:
            moreLabel = QLabel("and " + str(len(moves) - namesOnCard) + " more")
            moreLabel.setObjectName("muted")
            layout.addWidget(moreLabel)
        layout.addStretch()
        return card

    def fillTable(self, moves):
        colors = self.window.colors
        self.table.setRowCount(len(moves))
        for row in range(len(moves)):
            move = moves[row]
            fillRow(self.table, row, [move.node.name, move.folderName, move.newName, noteText(move)], -1)
            self.table.item(row, 0).setIcon(dotIcon(colorOf(kindOf(move.node), colors.isDark)))
            if move.warning != "":
                markRow(self.table, row, colors.dangerSoft)
                self.table.item(row, 3).setForeground(QColor(colors.danger))
            elif move.isRenamed:
                markRow(self.table, row, colors.subtle)
        self.table.scrollToTop()

    # ---------------- the user acts ----------------
    def previewClicked(self):
        try:
            state = self.window.state
            folder = state.explorer.current
            if folder is None:
                self.window.showError("Choose a folder first.")
                return
            mode = modes[self.modeChoices.checkedId()]
            self.window.runInBackground("Making the preview ...", lambda: previewOrganize(state, folder, mode),
                                        self.previewMade)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def previewMade(self, preview):
        self.preview = preview
        self.showPreview()

    def stayClicked(self):
        try:
            if self.preview is not None:
                self.window.showLines("Files that stay where they are", self.preview.leftOut)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def organizeClicked(self):
        try:
            if len(self.groups) == 0:
                self.window.showError("Make a preview first.")
                return
            if self.askToOrganize():
                self.organizeNow()
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def askToOrganize(self):
        items = []
        warnings = []
        for moves in self.groups:
            items.append((moves[0].folderName, countText(len(moves)), formatSize(sizeOf(moves))))
            for move in moves:
                if move.warning != "":
                    warnings.append(move.node.name + ": " + move.warning)
        hasWarnings = len(warnings) > 0
        if hasWarnings:
            warnings.insert(0, "Other files use these files, and their links are not corrected:")
        message = "The files move into these folders. Nothing is overwritten: if a name is taken, the file " \
                  "gets a number. One Undo takes everything back."
        return self.window.askUser("Organize " + countText(len(self.preview.moves)), message, items, warnings,
                                   "Organize anyway" if hasWarnings else "Organize", isDanger=hasWarnings)

    def organizeNow(self):
        # Only after the user said yes. The backend refuses if anything changed since the preview.
        # Then the window calls refresh(), which drops the preview, and shows the reason
        state = self.window.state
        preview = self.preview
        organize = organizeByType if preview.mode == "type" else organizeByDate
        self.window.runInBackground("Organizing " + countText(len(preview.moves)) + " ...",
                                    lambda: organize(state, preview), self.organized)

    def organized(self, result):
        self.window.refresh()
        text = "Moved " + countText(result.moved) + "."
        if result.moved > 0:
            text += " One Undo takes everything back."
        self.window.statusBar().showMessage(text, 10000)
        if len(result.problems) > 0:
            lines = []
            for path, reason in result.problems:
                lines.append(path + "   " + reason)
            self.window.showLines("Files that could not be moved", lines)


# ---------------- small helpers ----------------
def groupMoves(moves):
    # One list for each target folder. The moves of one folder stand next to each other, so
    # it is enough to look at the last list. O(n)
    groups = []
    for move in moves:
        if len(groups) == 0 or groups[-1][0].folderName != move.folderName:
            groups.append([])
        groups[-1].append(move)
    return groups


def sizeOf(moves):
    total = 0
    for move in moves:
        total += move.node.size
    return total


def noteText(move):
    # Why the user should look at this row, or an empty text
    notes = []
    if move.isRenamed:
        notes.append("name was taken")
    if move.warning != "":
        notes.append(move.warning)
    return ", ".join(notes)
