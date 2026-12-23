"""Shared helpers for reading Paradox script blocks."""

def strip_comments(content):
    return "\n".join(line.split("#", 1)[0] for line in content.splitlines())

def find_matching_brace(text, open_index):
    depth = 0
    for i in range(open_index, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1

