"""Week registry: each module declares the features that earn that week's commits."""

import importlib

WEEK_RANGE = range(5, 14)


def _module(week):
    try:
        return importlib.import_module(f"{__name__}.week{week:02d}")
    except ModuleNotFoundError:
        return None


def features_for(week):
    """The ordered features declared for a week, or [] when the week is not implemented yet."""
    module = _module(week)
    return list(getattr(module, "FEATURES", [])) if module else []


def known_weeks():
    return [week for week in WEEK_RANGE if _module(week) is not None]
