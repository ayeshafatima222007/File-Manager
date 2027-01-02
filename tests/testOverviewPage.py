# The Overview page, its drawings, and the folder tree and page buttons at the left.

from tests.testWindow import app, files, makeFile, scan, waitIdle, window

import time

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest

from features.fileActions import deleteFile


def folderNames(tree):
    top = tree.topLevelItem(0)
    return [top.child(i).text(0) for i in range(top.childCount())]


def testItShowsTheNumbersOfTheOpenFolder(window, app, files):
    scan(window, app, files)
    page = window.overviewPage
    assert window.stack.currentWidget() is page
    assert page.filesLabel.text() == "8"
    assert page.typeLabel.text().startswith("Documents")
    assert [page.table.item(r, 0).text() for r in range(page.table.rowCount())] == ["Documents", "Images"]
    assert page.table.item(1, 1).text() == "60 B" and page.table.item(1, 3).text() == "1"
    window.goToFolder(window.state.explorer.root.findChild("deep"))
    assert page.filesLabel.text() == "1" and page.largestLabel.fullText == "60 B · c.jpg"
    assert page.pathLabel.fullText == files + "/deep"
    assert window.stack.currentWidget() is page      # the Overview stays open


def testBeforeAScanAndInAnEmptyFolder(window, app, tmp_path):
    page = window.overviewPage
    assert page.filesLabel.text() == "-" and not page.freeButton.isEnabled()
    page.grab()
    (tmp_path / "empty").mkdir()
    scan(window, app, str(tmp_path / "empty"))
    page.grab()
    assert page.filesLabel.text() == "0" and page.table.rowCount() == 0
    assert page.petals.kindAt(QPointF(10, 10)) is None and page.blocks.partAt(QPointF(10, 10)) is None


def testTheLimeBoxFindsAndThenShowsTheCopies(window, app, files):
    scan(window, app, files)
    page = window.overviewPage
    assert page.freeLabel.text() == "?"
    page.freeButton.click()
    waitIdle(window, app)
    assert "100" in page.freeLabel.text() and page.freeText.text().startswith("1 extra copy")
    assert page.strip.share > 0
    page.freeButton.click()
    assert window.stack.currentWidget() is window.spacePage
    window.showPage(page)
    deleteFile(window.state, window.state.explorer.root.findChild("copy1.txt"))
    window.refresh()
    assert page.freeText.text() == "No duplicate files found."


def testAClickOnAPetalListsTheFiles(window, app, files):
    scan(window, app, files)
    window.show()
    page = window.overviewPage
    petals = page.petals
    centre, hole, biggest, outer = petals.rings()
    up = centre + QPointF(0, -(hole + outer) / 2)
    down = centre + QPointF(0, (hole + outer) / 2)
    assert petals.kindAt(up).kind == "Documents" and petals.kindAt(down).kind == "Images"
    assert petals.kindAt(centre) is None
    QTest.mouseClick(petals, Qt.MouseButton.LeftButton, pos=down.toPoint())
    explorer = window.explorerPage
    assert window.stack.currentWidget() is explorer
    assert [node.name for node in explorer.nodes] == ["c.jpg"]
    assert not explorer.kindButton.isHidden()
    explorer.kindButton.click()
    assert len(explorer.nodes) == len(window.state.explorer.root.children)
    assert explorer.kindButton.isHidden()


def testASearchAndAnotherFolderEndTheListOfOneType(window, app, files):
    scan(window, app, files)
    explorer = window.explorerPage
    explorer.searchBox.setText("rep")
    explorer.showKind("Images")
    assert explorer.searchBox.text() == "" and len(explorer.nodes) == 1
    explorer.searchBox.setText("rep")
    assert explorer.kind == "" and len(explorer.nodes) == 2
    explorer.showKind("Images")
    window.goToFolder(window.state.explorer.root.findChild("docs"))
    assert explorer.kind == "" and [node.name for node in explorer.nodes] == ["b.pdf"]


def testTheAreaOfABlockIsTheSize(window, app, files):
    scan(window, app, files)
    blocks = window.overviewPage.blocks
    blocks.resize(1000, 400)
    areas = blocks.areas()
    assert [part.name for part, area in areas] == ["Files in this folder", "deep", "docs"]
    for part, area in areas:
        whole = (area.width() + 4) * (area.height() + 4)                     # with the gap
        assert abs(whole / 400000 - part.size / blocks.total) < 0.001
    opened = []
    blocks.folderClicked.connect(opened.append)
    for part, area in areas:
        QTest.mouseClick(blocks, Qt.MouseButton.LeftButton, pos=area.center().toPoint())
        break
    assert opened == []                              # the files themselves are no folder
    QTest.mouseClick(blocks, Qt.MouseButton.LeftButton, pos=areas[1][1].center().toPoint())
    assert window.state.explorer.current.name == "deep"


def testTinyFoldersAreInTheTableButHaveNoBlock(window, app, files):
    makeFile(files, "big/a.zip", "z" * 5000)
    makeFile(files, "tiny/b.txt", "b")
    scan(window, app, files)
    page = window.overviewPage
    page.blocks.resize(400, 220)
    table = page.folderTable
    names = [table.item(r, 0).text() for r in range(table.rowCount())]
    assert names == ["big", "Files in this folder", "deep", "docs", "tiny"]
    assert table.item(4, 1).text() == "1 B" and table.item(4, 3).text() == "1"
    shown = page.blocks.areas()
    assert [part.name for part, area in shown] == ["big", "Files in this folder", "deep"]
    for part, area in shown:
        assert area.width() > 0 and area.height() > 0
    table.cellClicked.emit(1, 0)                     # the files themselves are no folder
    assert window.state.explorer.current is window.state.explorer.root
    table.cellClicked.emit(4, 0)
    assert window.state.explorer.current.name == "tiny"


def testTheFolderTreeOpensFolders(window, app, files):
    makeFile(files, "docs/old/x.txt", "x")
    scan(window, app, files)
    tree = window.folderTree
    assert folderNames(tree) == ["deep", "docs"]
    docs = tree.topLevelItem(0).child(1)
    assert docs.childCount() == 0                    # filled when it is opened
    docs.setExpanded(True)
    assert docs.child(0).text(0) == "old"
    tree.itemClicked.emit(docs, 0)
    app.processEvents()
    assert window.state.explorer.current.name == "docs" and window.backAction.isEnabled()
    assert tree.currentItem().text(0) == "docs" and tree.currentItem().isExpanded()
    window.goBack()
    assert tree.currentItem() is tree.topLevelItem(0)


def testTheTreeForgetsADeletedFolder(window, app, files):
    scan(window, app, files)
    tree = window.folderTree
    tree.topLevelItem(0).child(1).setExpanded(True)
    deleteFile(window.state, window.state.explorer.root.findChild("docs"))
    window.refresh()
    assert folderNames(tree) == ["deep"] and len(tree.opened) == 1


def testFromAPageWithoutTheOpenFolderTheExplorerOpens(window, app, files):
    scan(window, app, files)
    window.showPage(window.sortPage)
    window.goToFolder(window.state.explorer.root.findChild("docs"))
    assert window.stack.currentWidget() is window.explorerPage


def testThePictureButtonsAndTheTabsGoTogether(window):
    assert window.rail.titles == [window.nav.item(row).text() for row in range(window.nav.count())]
    window.rail.group.button(3).click()
    assert window.nav.currentRow() == 3 and window.stack.currentIndex() == 3
    window.nav.setCurrentRow(5)
    assert window.rail.group.checkedId() == 5


def testEveryTabIsVisibleInTheSmallestWindow(window, app):
    window.show()
    window.resize(window.minimumSizeHint())
    app.processEvents()
    last = window.nav.visualItemRect(window.nav.item(window.nav.count() - 1))
    assert last.right() <= window.nav.viewport().width()


def testTheSideButtonsFollowTheirActions(window, app, files):
    assert not window.rescanButton.isEnabled() and window.chooseButton.isEnabled()
    scan(window, app, files)
    assert window.rescanButton.isEnabled()
    window.rescanButton.click()
    waitIdle(window, app)
    assert window.overviewPage.filesLabel.text() == "8"


def testTheLeftSideIsOffDuringWork(window, app, files):
    scan(window, app, files)
    docs = window.state.explorer.root.findChild("docs")
    window.runInBackground("Working", lambda: time.sleep(0.1), lambda result: None)
    assert not window.sidebar.isEnabled() and not window.rail.isEnabled()
    window.goToFolder(docs)
    assert window.state.explorer.current is window.state.explorer.root
    waitIdle(window, app)
    assert window.sidebar.isEnabled() and window.rail.isEnabled()


def testBothThemesPaint(window, app, files):
    scan(window, app, files)
    window.show()
    light = window.overviewPage.petals.grab().toImage()
    window.applyTheme(True)
    app.processEvents()
    assert window.overviewPage.petals.grab().toImage() != light
