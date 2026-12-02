# SourceWitness engineering contract

Develop with one agent unless the owner explicitly changes that requirement. Simulated workers are allowed.
Keep this repository free of private context and confidential target materials.
Use Python 3.11+ and minimal dependencies. Semantic review must never be confused with deterministic inventory.
Default investigations are Deep, repository-wide and audit-only. Do not modify audit targets implicitly.
Tool execution must fail closed without verified aggregate resource limits. cgroups are not a security sandbox.
Keep tested, experimental, documented-only and unavailable capabilities distinct.
Run `PYTHONPATH=src python3 -m unittest discover -s tests -v` and `python3 scripts/validate_skills.py`.
Use `ruff check src tests scripts` and `ruff format --check src tests scripts` when Ruff is installed.
Update real compatibility and acceptance evidence after changes; never infer external compatibility from mocks.
