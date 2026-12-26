# Small helpers for working with file names.

badCharacters = '<>:"/\\|?*'
longestName = 255
# Windows keeps these for devices, with any extension: "CON", "con.txt"
reservedNames = ["CON", "PRN", "AUX", "NUL",
                 "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
                 "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"]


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


def nameProblem(name):
    # Empty text if the name is allowed, or a short reason if it is not.
    # Only looks at the text, never at the disk. O(n) for n characters
    if name == "":
        return "the name is empty"
    if name == "." or name == "..":
        return "this name has a special meaning"
    if len(name) > longestName:
        return "the name is longer than " + str(longestName) + " characters"
    for letter in name:
        if letter in badCharacters:
            return "the name cannot contain " + letter
        if ord(letter) < 32 or 127 <= ord(letter) <= 159:
            return "the name contains a control character"
    if name.endswith(".") or name.endswith(" "):
        return "the name cannot end with a dot or a space"
    # "con.tar.gz" and "con .txt" are reserved too, so look before the first dot
    base = name.split(".")[0].rstrip(" ").upper()
    if base in reservedNames:
        return base + " is a name reserved by Windows"
    return ""
