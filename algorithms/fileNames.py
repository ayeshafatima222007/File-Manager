# Small helpers for working with file names.


def extensionOf(name):
    # The extension in lowercase with its dot, like ".pdf". Empty text if there is none.
    # "a.tar.gz" -> ".gz"    ".gitignore" -> ""    "notes" -> ""    "a." -> ""
    dot = name.rfind(".")
    if dot <= 0 or dot == len(name) - 1:
        return ""
    return name[dot:].lower()


def normalizeExtension(text):
    # What the user typed in the type filter, made ready to look up: "PDF" -> ".pdf"
    text = text.strip().lower()
    if text == "":
        return ""
    if not text.startswith("."):
        text = "." + text
    return text
