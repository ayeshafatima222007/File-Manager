from algorithms.fileNames import extensionOf, normalizeExtension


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
