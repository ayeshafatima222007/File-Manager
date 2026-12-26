import time
import pytest

from algorithms.linkFinder import cleanTarget, markdownLinks, pythonImports, webLinks


# ---------------- pythonImports ----------------
@pytest.mark.parametrize("line, names", [
    ("import helper", ["helper"]),
    ("import a, b as c", ["a", "b"]),
    ("import a as x, b", ["a", "b"]),
    ("import helper.tools", ["helper"]),
    ("import helper.tools as t, other", ["helper", "other"]),
    ("from helper import x", ["helper"]),
    ("from helper import x, y as z", ["helper"]),
    ("from helper import *", ["helper"]),
    ("from helper.tools import x", ["helper"]),
    ("from .helper import x", ["helper"]),
    ("from .helper.tools import x", ["helper"]),
    ("from . import a, b", ["a", "b"]),
    ("from . import a as x, b", ["a", "b"]),
    ("from . import (a, b)", ["a", "b"]),
    ("from . import *", []),
    ("import helper  # import other", ["helper"]),
    ("from . import a, b# c", ["a", "b"]),
    ("    import helper", ["helper"]),
    ("\timport\thelper", ["helper"]),
    ("import a; import b", ["a", "b"]),
    ("import a,b,a", ["a", "b"])])
def testPythonImports(line, names):
    assert pythonImports(line) == names


@pytest.mark.parametrize("line", [
    "", "import", "from", "from helper", "from . import", "# import helper", "important helper", "x = 'import'",
    "from ..helper import x", "from .. import helper", "importhelper", "print(helper)", "import 5, *"])
def testNoPythonImport(line):
    assert pythonImports(line) == []


def testImportWithTheNamesOnTheNextLines():
    assert pythonImports("from helper import (\n    a,\n    b)\nimport other") == ["helper", "other"]


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def testImportsInTheOrderOfTheText(newline):
    text = newline.join(["import z", "from m import q", "def f():", "    import a", "import z"])
    assert pythonImports(text) == ["z", "m", "a"]


# ---------------- webLinks ----------------
@pytest.mark.parametrize("text, targets", [
    ('<img src="a.png">', ["a.png"]),
    ("<a href='b.html'>", ["b.html"]),
    ('<A HREF="B.html"><IMG Src="c.png">', ["B.html", "c.png"]),
    ('<a href = "b.html">', ["b.html"]),
    ('<a href\n=\n\t"b.html">', ["b.html"]),
    ('<a\nhref="b.html">', ["b.html"]),
    ('<a class="x"href="b.html">', ["b.html"]),
    ("<a href=\"it's.html\">", ["it's.html"]),
    ('<a href="b%20c.html?x=1#top">', ["b%20c.html?x=1#top"]),
    ('<a href="z.html"><a href="a.html"><a href="z.html">', ["z.html", "a.html"]),
    ('src="a.png"', ["a.png"])])
def testWebLinks(text, targets):
    assert webLinks(text) == targets


def testATextInQuotesHidesNoLink():
    # The text of alt looks like a link, so there is one too many, but the real one is not missing
    assert webLinks('<img alt="it is src=" src="real.png">') == [" src=", "real.png"]


@pytest.mark.parametrize("text", [
    "", '<img data-src="a.png">', '<img data-href="a.png">', '<use xlink:href="a.svg">', '<x mysrc="a.png">',
    '<x srcset="a.png">', "<a href=a.html>", '<a href="">', '<a href="a.html>', "src", "=", 'src=', "href='",
    '<!-- <a href="a.html"> -->', '<!--\n<img src="a.png">\n-->', '<img src2="a.png">'])
def testNoWebLink(text):
    assert webLinks(text) == []


def testLinksAroundComments():
    text = '<a href="a.html"><!-- <a href="b.html"> --><a href="c.html"><!-- x --><a href="d.html">'
    assert webLinks(text) == ["a.html", "c.html", "d.html"]
    assert webLinks('<!--><a href="a.html"><!-- x -->') == ["a.html"]
    assert webLinks('<img<!-- x -->src="a.png">') == ["a.png"]


def testACommentThatNeverEndsHidesNothing():
    assert webLinks('<!-- <a href="a.html">') == ["a.html"]


# ---------------- markdownLinks ----------------
@pytest.mark.parametrize("text, targets", [
    ("See [helper](helper.py).", ["helper.py"]),
    ("![photo](a.png)", ["a.png"]),
    ('[a](a.md "A title") [b](b.md \'title\')', ["a.md", "b.md"]),
    ("[a](<my notes.md>)", ["my notes.md"]),
    ('[a](<my notes.md> "title")', ["my notes.md"]),
    ("[a]( a.md )", ["a.md"]),
    ("[a](report_(1).md)", ["report_(1).md"]),
    ("[![photo](a.png)](b.md)", ["a.png", "b.md"]),
    ("[a](a.md)[b](b.md)[a](a.md)", ["a.md", "b.md"]),
    ("[a](a.md#part) [b](https://x.org/a.md)", ["a.md#part", "https://x.org/a.md"]),
    ("[a](a.md)\n<img src='b.png'>\n[c](c.md)", ["a.md", "b.png", "c.md"]),
    ("[a](a.md) <!-- [b](b.md) --> [c](c.md)", ["a.md", "c.md"])])
def testMarkdownLinks(text, targets):
    assert markdownLinks(text) == targets


@pytest.mark.parametrize("text", ["", "[a]", "(a.md)", "[a] (a.md)", "[a]()", "[a](<>)", "[a](<a.md\n)", "[a]("])
def testNoMarkdownLink(text):
    assert markdownLinks(text) == []


# ---------------- cleanTarget ----------------
@pytest.mark.parametrize("target, path", [
    ("a.md", "a.md"), ("./a.md", "./a.md"), ("../x/a.md", "../x/a.md"), ("a.md#part", "a.md"),
    ("a.md?x=1", "a.md"), ("a.md?x=1#part", "a.md"), ("a.md#part?x", "a.md"), ("my%20notes.md", "my notes.md"),
    ("%C3%BCber.md", "\u00fcber.md"), ("C%23.md", "C#.md"), ("100%.md", "100%.md"), ("x\\a.md", "x/a.md"),
    ("..\\a.md", "../a.md"), (" a.md\n", "a.md"), ("x/a:b.md", "x/a:b.md")])
def testCleanTarget(target, path):
    assert cleanTarget(target) == path


@pytest.mark.parametrize("target", [
    "", "#part", "?x=1", "https://x.org/a.md", "HTTP://x.org", "mailto:a@b.c", "data:image/png;base64,AA", "C:/a.md",
    "C:\\a.md", "c:a.md", "/a.md", "\\a.md", "//x.org/a.md", "\\\\server\\a.md", "%2Fa.md", "javascript:go()"])
def testNotARelativePath(target):
    assert cleanTarget(target) == ""


# ---------------- strange texts ----------------
@pytest.mark.parametrize("part", ["](", "](<", "src='", 'src="', "src=' src=\"", "= ", "<!--", "[a](b", "import a,"])
def testAStrangeTextDoesNotFreeze(part):
    # With O(n^2) this would take many minutes
    text = part * (300_000 // len(part))
    start = time.perf_counter()
    for find in [pythonImports, webLinks, markdownLinks]:
        find(text)
    assert time.perf_counter() - start < 10
