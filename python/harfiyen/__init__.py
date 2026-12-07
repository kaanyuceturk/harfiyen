"""harfiyen - Turkish diacritics restoration tool ("cok guzel" -> "çok güzel")."""
from .core import Harfiyen, key_of

__all__ = ['Harfiyen', 'restore', 'analyze', 'key_of']
_default = None


def _engine():
    global _default
    if _default is None:
        _default = Harfiyen()
    return _default


def restore(text, force=False):
    """Restore Turkish letters. Sentences already typed with Turkish letters are left alone unless force=True."""
    return _engine().restore(text, force)


def analyze(text, force=False):
    """Like restore, but also returns the list of changed / unsure words."""
    return _engine().analyze(text, force)
