"""Optional development validation against the published JSON Schemas."""

import json
import tempfile
import tomllib
from pathlib import Path

import jsonschema

from sourcewitness.config import Config
from sourcewitness.findings import normalize
from sourcewitness.scan import create

root = Path(__file__).resolve().parents[1]
for path in (root / "schemas").glob("*.json"):
    schema = json.loads(path.read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
config_schema = json.loads((root / "schemas/config-v1.schema.json").read_text())
for profile in (root / "src/sourcewitness/data/profiles").glob("*.toml"):
    jsonschema.validate(tomllib.loads(profile.read_text()), config_schema)
data = Config().to_dict()
data["objectives"] = list(data["objectives"])
jsonschema.validate(data, config_schema)
finding = normalize(
    {
        "title": "Example",
        "category": "correctness",
        "root_cause": "example contract",
        "description": "Validation fixture, not a reported defect.",
    }
)
jsonschema.validate(
    finding, json.loads((root / "schemas/finding-v1.schema.json").read_text())
)
scan_schema = json.loads((root / "schemas/scan-v1.schema.json").read_text())
jsonschema.validate(create(root / "examples" / "sample"), scan_schema)
with tempfile.TemporaryDirectory() as temp:
    tree = Path(temp)
    (tree / "unit.cc").write_text("int unit() { return 0; }\n", encoding="utf-8")
    (tree / "compile_commands.json").write_text(
        json.dumps(
            [
                {
                    "directory": str(tree),
                    "file": "unit.cc",
                    "command": "clang++ -c unit.cc",
                }
            ]
        ),
        encoding="utf-8",
    )
    jsonschema.validate(create(tree), scan_schema)
print("Configuration, finding and scan schemas validated")
