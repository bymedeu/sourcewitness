"""Validate skill frontmatter, local references and independent defaults."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src/sourcewitness/data/skills"


def validate(root=ROOT):
    errors = []
    for path in sorted(root.glob("*/SKILL.md")):
        text = path.read_text()
        parts = text.split("---", 2)
        if len(parts) != 3 or parts[0].strip():
            errors.append(f"{path}: missing frontmatter")
            continue
        # Shipped frontmatter is a restricted YAML subset with scalar fields.
        metadata = dict(line.split(":", 1) for line in parts[1].strip().splitlines())
        name = metadata.get("name", "").strip()
        description = metadata.get("description", "").strip()
        if description.startswith('"'):
            description = json.loads(description)
        if (
            name != path.parent.name
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
            or len(name) > 64
        ):
            errors.append(f"{path}: invalid name")
        if not 0 < len(description) <= 1024:
            errors.append(f"{path}: invalid description")
        if "Deep" not in parts[2]:
            errors.append(f"{path}: missing Deep default")
        for target in re.findall(r"\]\(([^)]+)\)", parts[2]):
            if "://" not in target:
                reference = (path.parent / target).resolve()
                if (
                    not reference.is_relative_to(root.resolve())
                    or not reference.is_file()
                ):
                    errors.append(f"{path}: broken reference {target}")
    if not list(root.glob("*/SKILL.md")):
        errors.append("no skills")
    return errors


if __name__ == "__main__":
    errors = validate()
    print(
        json.dumps(
            {"skills": len(list(ROOT.glob("*/SKILL.md"))), "errors": errors}, indent=2
        )
    )
    raise SystemExit(bool(errors))
