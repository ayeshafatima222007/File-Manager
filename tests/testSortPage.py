# The page "Sort comparison". No test says which sort is faster than another: times change.

from tests.testWindow import app, files, scan, waitIdle, window

import pytest
from PyQt6.QtCore import Qt

import ui.sortPage
from features.organizer import SortResult, mostNumbers
from tests.testBinPage import texts
from tests.testDeleteFlow import pathsBelow
from tests.testTheme import barColor, clickTheme, lightComputer
from ui.sortPage import slowerText
from ui.theme import Colors
from ui.widgets import shareRole

names = ["Bubble sort", "Insertion sort", "Merge sort", "Quick sort", "Radix sort", "Selection sort"]


def compare(w, app, count, place=0):
    page = w.sortPage
    page.countBox.setValue(count)
    page.orderChoices.button(place).click()
    page.compareButton.click()
    waitIdle(w, app)


def shares(page):
    return [page.table.item(row, 2).data(shareRole) for row in range(page.table.rowCount())]


def useResults(monkeypatch, *results):
    # results are (name, seconds, sameOrder)
    made = [SortResult(name, seconds, "O(n)", same) for name, seconds, same in results]
    monkeypatch.setattr(ui.sortPage, "compareSortPerformance", lambda numbers: made)


def background(page, row, column):
    brush = page.table.item(row, column).data(Qt.ItemDataRole.BackgroundRole)
    return None if brush is None else brush.color().name()


def testBeforeTheFirstComparison(window):
    page = window.sortPage
    assert page.countBox.value() == 2000
    assert (page.countBox.minimum(), page.countBox.maximum()) == (10, mostNumbers)
    assert page.compareButton.isEnabled() and page.table.rowCount() == 0          # no folder is open
    assert page.explainLabel.text() == ""


@pytest.mark.parametrize("count, place, order", [(10, 0, "random"), (11, 1, "sorted"), (300, 2, "reversed"),
                                                 (mostNumbers, 0, "random")])
def testSixRowsFastestFirst(window, app, count, place, order):
    compare(window, app, count, place)
    page = window.sortPage
    rows = texts(page.table)
    assert window.errors == []
    assert sorted(row[0] for row in rows) == names
    assert [row[5] for row in rows] == ["same"] * 6
    seconds = [result.seconds for result in page.results]
    assert seconds == sorted(seconds)
    assert [row[0] for row in rows] == [result.name for result in page.results]
    assert [row[4] for row in rows] == [result.complexity for result in page.results]
    assert shares(page) == sorted(shares(page)) and shares(page)[-1] == 1.0
    assert page.resultLabel.text() == format(count, ",") + " numbers, " + order


@pytest.mark.parametrize("place, words", [(0, ["Random", "far more pairs"]), (1, ["Sorted", "one pass, O(n)"]),
                                          (2, ["Reversed", "worst case"])])
def testTheLineFitsTheOrderAndNotTheTimes(window, app, monkeypatch, place, words):
    useResults(monkeypatch, ("Selection sort", 0.001, True), ("Bubble sort", 0.002, True))
    compare(window, app, 50, place)
    for word in words:
        assert word in window.sortPage.explainLabel.text()


def testTheResultKeepsItsOwnCountAndOrder(window, app):
    compare(window, app, 20)
    page = window.sortPage
    page.countBox.setValue(400)
    page.orderChoices.button(2).click()
    assert page.resultLabel.text() == "20 numbers, random" and "Random" in page.explainLabel.text()


def testTheTimesAreShown(window, app, monkeypatch):
    useResults(monkeypatch, ("A", 0.002, True), ("B", 0.005, True), ("C", 2.0, True))
    compare(window, app, 10)
    rows = texts(window.sortPage.table)
    assert [row[1] for row in rows] == ["2.00 ms", "5.00 ms", "2,000.00 ms"]
    assert [row[3] for row in rows] == ["1.0 x", "2.5 x", "1,000.0 x"]
    assert shares(window.sortPage) == [0.001, 0.0025, 1.0]


@pytest.mark.parametrize("times, slower, bars", [((0.0, 0.0), ["-", "-"], [0.0, 0.0]),
                                                 ((0.0, 0.5), ["-", "-"], [0.0, 1.0])])
def testATimeOfZero(window, app, monkeypatch, times, slower, bars):
    useResults(monkeypatch, ("A", times[0], True), ("B", times[1], True))
    compare(window, app, 10)
    assert window.errors == []
    assert [row[3] for row in texts(window.sortPage.table)] == slower
    assert shares(window.sortPage) == bars
    assert slowerText(0.0, 0.0) == "-"


def testAWrongSortIsMarkedInBothThemes(window, app, monkeypatch):
    useResults(monkeypatch, ("Good", 0.001, True), ("Broken", 0.002, False))
    compare(window, app, 10)
    page = window.sortPage
    for isDark in [False, True, False]:
        if window.colors.isDark != isDark:
            clickTheme(window, app)
        assert [row[5] for row in texts(page.table)] == ["same", "DIFFERENT"]
        for column in range(6):
            assert background(page, 0, column) is None
            assert background(page, 1, column) == Colors(isDark).dangerSoft
        assert barColor(page.table, 2) == Colors(isDark).accent


def testTheResultStays(window, app, files):
    compare(window, app, 30, 1)
    page = window.sortPage
    before = (texts(page.table), shares(page), page.resultLabel.text(), page.explainLabel.text())
    window.refresh()
    scan(window, app, files)
    clickTheme(window, app)
    assert (texts(page.table), shares(page), page.resultLabel.text(), page.explainLabel.text()) == before


def testNoFileIsTouched(window, app, files):
    scan(window, app, files)
    before = pathsBelow(files)
    compare(window, app, 10)
    assert pathsBelow(files) == before
    assert not window.undoAction.isEnabled() and window.statusBar().currentMessage() == ""


def testAnErrorIsShownAndTheOldResultStays(window, app, monkeypatch):
    compare(window, app, 10)

    def fail(numbers):
        raise ValueError("cannot compare")
    monkeypatch.setattr(ui.sortPage, "compareSortPerformance", fail)
    compare(window, app, 20)
    assert window.errors == ["cannot compare"]
    assert window.sortPage.resultLabel.text() == "10 numbers, random" and window.sortPage.table.rowCount() == 6


def testAllSixRowsAreVisibleInTheSmallestWindow(window, app):
    window.show()
    window.nav.setCurrentRow(window.stack.indexOf(window.sortPage))
    compare(window, app, 10)
    window.resize(window.minimumSizeHint())
    app.processEvents()
    assert window.sortPage.table.verticalScrollBar().maximum() == 0
