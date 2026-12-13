"""Compatibility import path for code written against Poneglyph 0.2.

The strict catalog now lives in poneglyph.library; this module re-exports the
names older integrations and tests import from poneglyph.skills.
"""

from poneglyph.library import (  # noqa: F401
    BUNDLED_SKILLS,
    MAX_SKILLS,
    SKILL_ROOT_ENV,
    Skill,
    SkillCatalog,
    SkillError,
    load_skill_catalog,
    validate_skill_roots,
)
from poneglyph.search import STEM_CACHE_SIZE as _STEM_CACHE_SIZE  # noqa: F401
from poneglyph.search import _Field  # noqa: F401
from poneglyph.search import stem as _stem  # noqa: F401

__all__ = [
    "BUNDLED_SKILLS", "MAX_SKILLS", "SKILL_ROOT_ENV", "Skill", "SkillCatalog", "SkillError",
    "load_skill_catalog", "validate_skill_roots",
]
