"""harfiyen - Turkish diacritics restoration tool ("cok guzel" -> "çok güzel")."""
from .core import Harfiyen, decode_bytes, key_of

__all__ = ['Harfiyen', 'restore', 'analyze', 'repair', 'tidy', 'decode_bytes', 'key_of']
_default = None


def _engine():
    global _default
    if _default is None:
        _default = Harfiyen()
    return _default


def restore(text, force=False, circumflex=False):
    """Restore Turkish letters. Sentences already typed with Turkish letters are left alone unless force=True;
    circumflex=True also writes â î û where careful writers do (hâlâ, kâğıt)."""
    return _engine().restore(text, force, circumflex)


def analyze(text, force=False, circumflex=False):
    """Like restore, but also returns the list of changed / unsure words."""
    return _engine().analyze(text, force, circumflex)


def repair(text):
    """Put back letters garbled by a wrong code page ("yanlýþ" -> "yanlış"). Returns (text, characters repaired)."""
    return _engine().repair(text)


def tidy(text):
    """After restore: de/da written apart or joined, apostrophe after names. Returns (text, changed or unsure places)."""
    return _engine().tidy(text)
