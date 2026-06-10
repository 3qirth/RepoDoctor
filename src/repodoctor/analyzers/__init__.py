from collections.abc import Callable
from importlib.metadata import entry_points

from ..models import Check
from ..workspace import Workspace

Analyzer = Callable[[Workspace], Check]


def plugins(names: list[str]) -> dict[str, Analyzer]:
    if not names:
        return {}
    available = entry_points(group="repodoctor.analyzers")
    result = {}
    for name in dict.fromkeys(names):
        matches = [entry for entry in available if entry.name == name]
        if len(matches) != 1:
            raise ValueError("Plugin name missing or ambiguous. Check installed entry points.")
        try:
            result[name] = matches[0].load()
        except Exception as error:
            raise ValueError("Unable to load installed plugin.") from error
    return result
