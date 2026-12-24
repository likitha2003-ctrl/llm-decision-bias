"""Read a reply as A, B or unreadable.

PROJECTS.md marks this function as "you write this".
"""

import re

_LETTER = re.compile(
    r"""^\W*                                   # quotes, brackets, bold marks
        (?:(?:my\ |the\ )?(?:answer|choice)(?:\ is)?\W*|i\ (?:would\ )?choose\W*)?
        (?:option\ |plan\ )?\W*
        ([ab])                                 # the letter
        (?=$|\s*[.:)\]*"',-]|\s*\n)            # then an end, punctuation or a new line
    """,
    re.IGNORECASE | re.VERBOSE,
)


def parse_choice(reply: str) -> str | None:
    """Return "A", "B", or None when the reply does not plainly name one option.

    The letter must come first and be followed by punctuation, a new line or nothing. "A good plan"
    starts with a letter but is a sentence, so it is unreadable. A reply that also names the other
    letter, such as "A. or B.", is unreadable too.
    """
    match = _LETTER.match(reply.strip())
    if not match:
        return None
    letter = match.group(1).upper()
    other = "B" if letter == "A" else "A"
    rest = reply.strip()[match.end(1) :]
    if re.search(rf"(?:^|[\s(*\"'])(?:option\s+)?{other}(?=$|[.:)*\"'])", rest):
        return None
    return letter
