# The theme button: the colours of the whole window, and the choice in settings.json.
# systemIsDark is replaced, so the tests give the same result on every computer.

from tests.testWindow import app, files, makeFile, scan, waitIdle, window

import os

import pytest
from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtWidgets import QStyleOptionViewItem

import ui.mainWindow
from core.hashMap import HashMap
from features.fileActions import deleteFile
from services import fileSystem
from services.storage import loadData, saveData
from ui.display import colorOf
from ui.mainWindow import MainWindow
from ui.theme import Colors, styleSheet
from ui.widgets import shareRole


@pytest.fixture(autouse=True)
def lightComputer(app, monkeypatch):
    monkeypatch.setattr(ui.mainWindow, "systemIsDark", lambda: False)
    yield
    if hasattr(app.styleHints(), "setColorScheme"):
        app.styleHints().setColorScheme(Qt.ColorScheme.Unknown)      # for the other test files


def clickTheme(w, app):
    w.toolbar.widgetForAction(w.themeAction).click()
    waitIdle(w, app)


def restart(app):
    # A second window with the same appDataFolder. Its boxes are only remembered
    w = MainWindow()
    w.errors = []
    w.lines = []
    w.showError = lambda text: w.errors.append(text)
    w.showLines = lambda title, lines: w.lines.append(lines)
    w.startUp()
    return w


def dotColor(icon):
    return icon.pixmap(14, 14).toImage().pixelColor(7, 7).name()


def barColor(table, column):
    # Let the real delegate paint a full bar, and look at its colour
    table.item(0, column).setData(shareRole, 1.0)
    image = QImage(110, 36, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.white)
    option = QStyleOptionViewItem()
    option.rect = QRect(0, 0, 110, 36)
    painter = QPainter(image)
    table.itemDelegateForColumn(column).paint(painter, option, table.model().index(0, column))
    painter.end()
    return image.pixelColor(50, 17).name()


def checkColours(w, isDark):
    colors = Colors(isDark)
    folder = colorOf("Folder", isDark)
    document = colorOf("Documents", isDark)
    assert w.colors.isDark == isDark
    assert w.styleSheet() == styleSheet(colors)
    explorerDots = []
    for row in range(w.explorerPage.table.rowCount()):
        explorerDots.append(dotColor(w.explorerPage.table.item(row, 0).icon()))
    assert folder in explorerDots and document in explorerDots
    assert dotColor(w.recentList.item(0).icon()) == document
    assert dotColor(w.binPage.binTable.item(0, 0).icon()) == document
    assert dotColor(w.spacePage.dupTree.topLevelItem(0).child(0).icon(0)) == document
    assert barColor(w.explorerPage.table, 3) == colors.accent
    assert barColor(w.spacePage.biggestTable, 2) == colors.accent


def testAClickChangesTheWholeWindowAndASecondClickChangesItBack(window, app, files):
    scan(window, app, files)
    root = window.state.explorer.root
    window.openNode(root.findChild("a.txt"))
    deleteFile(window.state, root.findChild("notes.pdf"))
    window.refresh()
    window.spacePage.findClicked()
    waitIdle(window, app)
    checkColours(window, False)
    assert window.themeAction.text() == "Dark theme"
    clickTheme(window, app)
    checkColours(window, True)
    assert window.themeAction.text() == "Light theme"
    clickTheme(window, app)
    checkColours(window, False)
    assert window.themeAction.text() == "Dark theme"
    assert window.errors == [] and window.lines == []


def testTheChoiceIsThereAfterARestart(window, app):
    clickTheme(window, app)
    data, problem = loadData("settings.json")
    assert problem == "" and data.items() == [("theme", "dark")]
    second = restart(app)
    assert second.colors.isDark and second.themeAction.text() == "Light theme"
    clickTheme(second, app)
    second.close()
    third = restart(app)
    assert not third.colors.isDark
    third.close()


def testASavedLightThemeOnADarkComputer(window, app, monkeypatch):
    monkeypatch.setattr(ui.mainWindow, "systemIsDark", lambda: True)
    settings = HashMap()
    settings.put("theme", "light")
    saveData("settings.json", settings)
    second = restart(app)
    assert not second.colors.isDark
    second.close()


@pytest.mark.parametrize("isDark", [False, True])
@pytest.mark.parametrize("text", [None, "", "not json", "[]", "7", "null", "{}", '{"theme": "blue"}',
                                  '{"theme": 1}', '{"theme": ["dark"]}', '{"theme": {"dark": 1}}'])
def testWithoutAGoodChoiceTheComputerDecides(window, app, monkeypatch, text, isDark):
    monkeypatch.setattr(ui.mainWindow, "systemIsDark", lambda: isDark)
    if text is not None:
        makeFile(fileSystem.appDataFolder, "settings.json", text)
    second = restart(app)
    assert second.colors.isDark == isDark
    assert second.errors == [] and second.lines == []
    assert second.state.bin.loaded and second.state.history.loaded
    second.close()


def testALockedFileGivesTheThemeOfTheComputer(window, app):
    os.makedirs(fileSystem.appDataFolder + "/settings.json")     # a folder cannot be opened as a file
    with pytest.raises(OSError):
        loadData("settings.json")
    second = restart(app)
    assert not second.colors.isDark and second.errors == []
    assert "saved theme could not be used" in second.statusBar().currentMessage()
    second.close()


def testIfSavingFailsTheThemeStillChanges(window, app):
    os.makedirs(fileSystem.appDataFolder + "/settings.json")
    clickTheme(window, app)
    assert window.colors.isDark
    assert "not saved" in window.statusBar().currentMessage()
    assert window.errors == []


def testAnOldQtWithoutSetColorSchemeStillWorks(window, app, monkeypatch):
    class OldApplication:
        @staticmethod
        def styleHints():
            return object()
    monkeypatch.setattr(ui.mainWindow, "QApplication", OldApplication)
    clickTheme(window, app)
    assert window.colors.isDark and window.errors == []


def testQtIsToldTheTheme(window, app, monkeypatch):
    schemes = []

    class Hints:
        def setColorScheme(self, scheme):
            schemes.append(scheme)

    class NewApplication:
        @staticmethod
        def styleHints():
            return Hints()
    monkeypatch.setattr(ui.mainWindow, "QApplication", NewApplication)
    clickTheme(window, app)
    clickTheme(window, app)
    assert schemes == [Qt.ColorScheme.Dark, Qt.ColorScheme.Light]


def testTheButtonIsThereOnEveryPageAtTheRightEnd(window, app):
    window.show()
    window.resize(window.minimumSizeHint())
    button = window.toolbar.widgetForAction(window.themeAction)
    for row in range(window.nav.count()):
        window.nav.setCurrentRow(row)
        app.processEvents()
        assert button.isVisible() and button.isEnabled()
        assert button.geometry().right() > window.toolbar.width() - 30


def brightness(color):
    # The relative luminance of the web contrast rules (WCAG)
    total = 0
    for start, weight in [(1, 0.2126), (3, 0.7152), (5, 0.0722)]:
        part = int(color[start:start + 2], 16) / 255
        part = part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4
        total += weight * part
    return total


@pytest.mark.parametrize("isDark, text", [(True, "#161214"), (False, "#ffffff")])
def testTheTextOnTheRedButtonIsEasyToRead(isDark, text):
    colors = Colors(isDark)
    assert colors.dangerText == text
    values = sorted([brightness(colors.dangerText), brightness(colors.danger)])
    assert (values[1] + 0.05) / (values[0] + 0.05) >= 4.5


@pytest.mark.parametrize("isDark", [False, True])
def testEveryTextColourIsEasyToReadOnItsBackground(isDark):
    c = Colors(isDark)
    pairs = [(c.text, c.page), (c.text, c.accentSoft), (c.textSoft, c.side), (c.textMuted, c.card), (c.textMuted, c.page),
             (c.textMuted, c.side), (c.accent, c.accentSoft), (c.accentText, c.accent), (c.buttonText, c.button),
             (c.calloutText, c.callout), (c.calloutSoft, c.callout), (c.danger, c.card)]
    for text, background in pairs:
        values = sorted([brightness(text), brightness(background)])
        assert (values[1] + 0.05) / (values[0] + 0.05) >= 4.5, (text, background)
