from algorithms.fileNames import extensionOf, nameProblem, normalizeExtension


def testExtensionOf():
    assert extensionOf("report.pdf") == ".pdf"
    assert extensionOf("REPORT.PDF") == ".pdf"
    assert extensionOf("archive.tar.gz") == ".gz"
    assert extensionOf("notes") == ""
    assert extensionOf(".gitignore") == ""
    assert extensionOf("trailing.") == ""
    assert extensionOf("") == ""


def testNormalizeExtension():
    assert normalizeExtension("pdf") == ".pdf"
    assert normalizeExtension(".PDF") == ".pdf"
    assert normalizeExtension("  Jpg ") == ".jpg"
    assert normalizeExtension("") == ""


def testNormalNamesAreAllowed():
    for name in ["report.pdf", "notes", ".gitignore", "a.tar.gz", "my file (2).txt", " a", "a..b",
                 "caf\u00e9.txt", "\u0631\u067e\u0648\u0631\u0679.pdf"]:
        assert nameProblem(name) == ""


def testEmptyAndDotNamesAreRejected():
    assert nameProblem("") != ""
    assert nameProblem(".") != ""
    assert nameProblem("..") != ""


def testForbiddenCharactersAreRejected():
    for letter in '<>:"/\\|?*':
        assert letter in nameProblem("a" + letter + "b.txt")


def testControlCharactersAreRejected():
    for number in [0, 9, 10, 31, 127, 133]:
        assert "control" in nameProblem("a" + chr(number) + "b")


def testNameEndingInDotOrSpaceIsRejected():
    for name in ["a.", "a ", "a.txt.", "a.txt ", "...", "   "]:
        assert nameProblem(name) != ""


def testLongestName():
    assert nameProblem("a" * 255) == ""
    assert nameProblem("a" * 256) != ""


def testReservedNamesAreRejected():
    names = ["CON", "PRN", "AUX", "NUL"]
    for number in range(1, 10):
        names.append("COM" + str(number))
        names.append("LPT" + str(number))
    for name in names:
        for tried in [name, name.lower(), name + ".txt", name.lower() + ".tar.gz", name + " .txt"]:
            assert "reserved" in nameProblem(tried)


def testNamesThatOnlyLookReservedAreAllowed():
    for name in ["CONSOLE", "COM0", "COM10", "LPT", "my con.txt", "a.con", ".con"]:
        assert nameProblem(name) == ""
