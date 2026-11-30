"""Prompt registry: every prompt the tool sends lives in `prompts/` as a file, never inline.

Prompts are study artifacts — they are versioned, cited in the weekly notes, hashed into the Week 8
freeze manifest, and recorded verbatim in the prompt log when run. `render` resolves placeholders
and returns the exact text that will be sent together with a digest of the template it came from.
"""

import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")

# The handbook requires this instruction before every project prompt (Research Practice section).
SHARED_INSTRUCTION = "shared/00-shared-instruction"


def path_for(name):
    return PROMPTS / f"{name}.md"


def load(name):
    """Return one prompt file's text. `name` is a path under prompts/ without the .md suffix."""
    path = path_for(name)
    if not path.exists():
        raise FileNotFoundError(f"no prompt file {path.relative_to(ROOT)}")
    return path.read_text()


def digest(name):
    """Stable hash of a prompt template, for the freeze manifest and run records."""
    return hashlib.sha256(load(name).encode()).hexdigest()[:16]


def render(name, *, with_shared_instruction=False, **values):
    """Resolve `{placeholders}` in a prompt template. Returns (text, provenance)."""
    template = load(name)
    missing = {key for key in PLACEHOLDER.findall(template) if key not in values}
    if missing:
        raise KeyError(f"{name}: unresolved placeholders {sorted(missing)}")
    text = PLACEHOLDER.sub(lambda match: str(values[match.group(1)]), template)
    used = [name]
    if with_shared_instruction:
        text = load(SHARED_INSTRUCTION).strip() + "\n\n---\n\n" + text
        used.insert(0, SHARED_INSTRUCTION)
    return text, {"prompts": used, "digests": {item: digest(item) for item in used}}


def names():
    """Every prompt template in the tree (README files are documentation, not prompts)."""
    return sorted(str(path.relative_to(PROMPTS).with_suffix("")) for path in PROMPTS.rglob("*.md")
                  if path.name != "README.md")


def manifest():
    """Every prompt file with its digest — the Week 8 freeze reads this."""
    return {name: digest(name) for name in names()}
