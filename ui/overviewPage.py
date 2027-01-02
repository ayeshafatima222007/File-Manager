# The first page: how much space the open folder uses, what can be freed, which types of files
# and which subfolders use the most. All numbers come from features/.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from features.explorer import formatSize
from features.spaceDuplicates import showRecoverableSpace
from features.spaceOverview import makeOverview
from ui.display import colorOf, dotIcon
from ui.spaceCharts import FolderBlocks, PetalChart, TickStrip, percentText
from ui.widgets import ShortLabel, fillRow, makeCard, makeTable

rowHeight = 32


def bigNumber(size, muted):
    # "206.5 MB" with a strong whole number and a softer rest, like on a fuel pump
    number, unit = formatSize(size).split(" ")
    whole, point, rest = number.partition(".")
    return whole + "<span style='color:" + muted + "'>" + point + rest + " " + unit + "</span>"


def smallTitle(text):
    label = QLabel(text)
    label.setObjectName("cardTitle")
    return label


class OverviewPage(QScrollArea):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.view = None                             # the shown Overview, or None before a scan
        self.pathLabel = ShortLabel("Choose a folder to start.")
        self.pathLabel.setObjectName("sectionTitle")
        self.sizeLabel = QLabel("-")
        self.sizeLabel.setObjectName("hugeValue")
        self.sizeLabel.setTextFormat(Qt.TextFormat.RichText)
        self.filesLabel = QLabel("-")
        self.typeLabel = QLabel("-")
        self.largestLabel = ShortLabel("-")
        self.freeLabel = QLabel("-")
        self.freeLabel.setObjectName("hugeValue")
        self.freeLabel.setTextFormat(Qt.TextFormat.RichText)
        self.freeText = QLabel("")
        self.freeButton = QPushButton("Find duplicates")
        self.strip = TickStrip(window)
        self.petals = PetalChart(window)
        self.table = self.makeShareTable("TYPE")
        self.blocks = FolderBlocks(window)
        self.folderTable = self.makeShareTable("FOLDER")
        self.buildLayout()
        self.freeButton.clicked.connect(lambda checked=False: self.freeClicked())
        self.petals.kindClicked.connect(self.openKind)
        self.table.cellClicked.connect(lambda row, column: self.openKind(self.view.types[row].kind))
        self.blocks.folderClicked.connect(self.window.goToFolder)
        self.folderTable.cellClicked.connect(lambda row, column: self.openPart(self.view.parts[row]))

    def makeShareTable(self, title):
        # A name with its size, its part of the whole, and its number of files
        table = makeTable([title, "SIZE", "%", "FILES"], [(1, 90), (2, 70), (3, 64)])
        table.setMinimumSize(340, 36)
        for column in range(1, 4):                   # the titles stand above their numbers
            table.horizontalHeaderItem(column).setTextAlignment(Qt.AlignmentFlag.AlignRight
                                                                | Qt.AlignmentFlag.AlignVCenter)
        table.verticalHeader().setDefaultSectionSize(rowHeight)
        table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        return table

    def buildLayout(self):
        inside = QWidget()
        inside.setObjectName("boxInside")
        layout = QVBoxLayout(inside)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(10)
        layout.addWidget(self.pathLabel)
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self.makeSizeCard(), 3)
        top.addWidget(self.makeFreeCard(), 2)
        layout.addLayout(top)
        layout.addWidget(self.makeChartCard("Space by file type", "Bigger petal = more space. Click to see the files.",
                                            self.petals, self.table))
        layout.addWidget(self.makeChartCard("Subfolders using the most space",
                                            "Bigger block = more space. Click to open.",
                                            self.blocks, self.folderTable))
        layout.addStretch()
        self.setWidget(inside)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inside.setMinimumWidth(700)
        self.setMinimumWidth(716)

    def makeTitledCard(self, title, hint):
        card = makeCard()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 16)
        layout.setSpacing(10)
        row = QHBoxLayout()
        name = QLabel(title)
        name.setObjectName("sectionTitle")
        help = QLabel(hint)
        help.setObjectName("muted")
        row.addWidget(name)
        row.addStretch()
        row.addWidget(help)
        layout.addLayout(row)
        return card, layout

    def makeSizeCard(self):
        card = makeCard()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(6)
        layout.addWidget(smallTitle("SPACE USED"))
        layout.addWidget(self.sizeLabel)
        line = QFrame()
        line.setObjectName("lineBelow")
        line.setFixedHeight(1)
        layout.addWidget(line)
        row = QHBoxLayout()
        row.setSpacing(24)
        for title, label, stretch in [("FILES", self.filesLabel, 0), ("TYPE USING THE MOST SPACE", self.typeLabel, 0),
                                      ("LARGEST FILE", self.largestLabel, 1)]:
            column = QVBoxLayout()
            column.setSpacing(2)
            label.setObjectName("rowName")
            column.addWidget(smallTitle(title))
            column.addWidget(label)
            row.addLayout(column, stretch)
        layout.addLayout(row)
        return card

    def makeFreeCard(self):
        card = makeCard("callout")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(6)
        small = QLabel("CAN BE FREED")
        small.setObjectName("calloutTitle")
        layout.addWidget(small)
        layout.addWidget(self.freeLabel)
        layout.addWidget(self.freeText)
        row = QHBoxLayout()
        row.addWidget(self.strip, 1)
        row.addWidget(self.freeButton)
        layout.addLayout(row)
        return card

    def makeChartCard(self, title, hint, chart, table):
        # The drawing at the left, and its numbers at the right
        card, layout = self.makeTitledCard(title, hint)
        row = QHBoxLayout()
        row.setSpacing(18)
        row.addWidget(chart, 5)
        right = QVBoxLayout()
        right.addStretch()
        right.addWidget(table)
        right.addStretch()
        row.addLayout(right, 6)
        layout.addLayout(row)
        return card

    # ---------------- showing ----------------
    def refresh(self):
        folder = self.window.state.explorer.current
        self.view = makeOverview(folder) if folder is not None else None
        self.pathLabel.showText(folder.path() if folder is not None else "Choose a folder to start.")
        types = self.view.types if self.view is not None else []
        size = self.view.size if self.view is not None else 0
        self.sizeLabel.setText(bigNumber(size, self.window.colors.textMuted) if folder is not None else "-")
        self.filesLabel.setText(str(self.view.fileCount) if self.view is not None else "-")
        if len(types) > 0:
            self.typeLabel.setText(types[0].kind + " · " + percentText(types[0].size, size))
            self.largestLabel.showText(formatSize(self.view.largest.size) + " · " + self.view.largest.name)
        else:
            self.typeLabel.setText("-")
            self.largestLabel.showText("-")
        self.petals.showTypes(types, size)
        rows = []
        for share in types:
            rows.append((share.kind, share.size, len(share.files), share.kind))
        self.fillTable(self.table, rows, size)
        parts = self.view.parts if self.view is not None else []
        rows = []
        for part in parts:
            rows.append((part.name, part.size, part.fileCount, part.kind))
        self.fillTable(self.folderTable, rows, size)
        self.blocks.showParts(parts, size)
        self.showFree()

    def fillTable(self, table, rows, whole):
        # rows is a list of (name, size, number of files, type for the colour)
        table.clearSelection()
        table.setRowCount(len(rows))
        for row in range(len(rows)):
            name, size, count, kind = rows[row]
            fillRow(table, row, [name, formatSize(size), percentText(size, whole), str(count)], -1)
            for column in range(1, 4):
                table.item(row, column).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            colors = self.window.colors
            table.item(row, 0).setIcon(dotIcon(colorOf(kind, colors.isDark) if kind != "" else colors.lineStrong))
        table.setFixedHeight(len(rows) * rowHeight + 36)

    def showFree(self):
        # The duplicates of the whole scanned folder, as the page Space and duplicates knows them
        page = self.window.spacePage
        root = self.window.state.explorer.root
        known = root is not None and page.groupsRoot is root and page.searched
        self.freeButton.setEnabled(root is not None)
        self.freeButton.setText("Show them" if known and len(page.groups) > 0 else "Find duplicates")
        if not known:
            self.freeLabel.setText("?" if root is not None else "-")
            self.freeText.setText("Not checked yet: look for extra copies." if root is not None
                                  else "Choose a folder first.")
            self.strip.setShare(0)
            return
        free = showRecoverableSpace(page.groups)
        copies = 0
        for group in page.groups:
            copies += len(group.files) - 1
        self.freeLabel.setText(bigNumber(free, self.window.colors.calloutSoft))
        if copies == 0:
            self.freeText.setText("No duplicate files found.")
        else:
            self.freeText.setText(str(copies) + (" extra copy" if copies == 1 else " extra copies")
                                  + " in the scanned folder")
        self.strip.setShare(free / root.size if root.size > 0 else 0)

    # ---------------- the user acts ----------------
    def freeClicked(self):
        page = self.window.spacePage
        if page.searched and len(page.groups) > 0:
            self.window.showPage(page)
        else:
            page.findClicked()                       # its answer comes here too

    def openPart(self, part):
        if part.node is not None:                    # the files themselves and "smaller ones" are no folder
            self.window.goToFolder(part.node)

    def openKind(self, kind):
        self.window.explorerPage.showKind(kind)
        self.window.showPage(self.window.explorerPage)
