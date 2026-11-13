"""Parsing helpers for numbered lab chat titles."""
import re


LAB_TITLE = re.compile(r'^(\d+)\.(\d+) · ')


def lab_number(title):
    match = LAB_TITLE.match(title)
    return f'{match[1]}.{match[2]}' if match else None
