#!/usr/bin/env python3
"""Validate every skill under skills/ against the Skill Library conventions.

Checks, per skill:
  * required files exist (skill.md, metadata.yaml)
  * metadata.yaml parses and carries the required keys
  * any Python helper in scripts/ compiles

Run locally:   python tools/validate-skills.py
Used by CI:    .github/workflows/validate.yml

Requires PyYAML (repo tooling only -- skill helper scripts stay stdlib-only).
"""

import py_compile
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("error: PyYAML is required -- run 'pip install pyyaml'", file=sys.stderr)
    sys.exit(2)

REQUIRED_FILES = ("skill.md", "metadata.yaml")
REQUIRED_META_KEYS = ("name", "version", "description")


def validate_skill(skill_dir):
    """Return a list of human-readable problem strings (empty == valid)."""
    problems = []
    name = skill_dir.name

    for fname in REQUIRED_FILES:
        if not (skill_dir / fname).is_file():
            problems.append("%s: missing required file %s" % (name, fname))

    meta_path = skill_dir / "metadata.yaml"
    if meta_path.is_file():
        try:
            meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError as exc:
            problems.append("%s: metadata.yaml does not parse: %s" % (name, exc))
            meta = {}
        if not isinstance(meta, dict):
            problems.append("%s: metadata.yaml is not a mapping" % name)
            meta = {}
        for key in REQUIRED_META_KEYS:
            if not meta.get(key):
                problems.append("%s: metadata.yaml missing '%s'" % (name, key))

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for py in sorted(scripts_dir.glob("*.py")):
            try:
                py_compile.compile(str(py), doraise=True)
            except py_compile.PyCompileError as exc:
                problems.append("%s: %s fails to compile: %s" % (name, py.name, exc))

    return problems


def main():
    root = Path(__file__).resolve().parent.parent
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        print("error: no skills/ directory found", file=sys.stderr)
        return 1

    skills = sorted(p for p in skills_dir.iterdir() if p.is_dir())
    if not skills:
        print("error: skills/ contains no skills", file=sys.stderr)
        return 1

    all_problems = []
    for skill in skills:
        problems = validate_skill(skill)
        all_problems.extend(problems)
        print(("FAIL  " if problems else "ok    ") + skill.name)

    print()
    if all_problems:
        print("%d problem(s) found:" % len(all_problems))
        for p in all_problems:
            print("  - " + p)
        return 1

    print("all %d skill(s) valid" % len(skills))
    return 0


if __name__ == "__main__":
    sys.exit(main())
