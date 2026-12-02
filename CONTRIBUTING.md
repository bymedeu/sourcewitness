# Contributing

Use Python 3.11+ and an isolated virtual environment. Install the project with `python -m pip install .`.
Run the commands in AGENTS.md. Keep patches focused and include meaningful regression tests.
Never run untrusted target code as part of ordinary tests. Real compiler/resource tests belong in the delegated
systemd service documented in docs/resources.md. No paid model access is required for ordinary CI.
Report compatibility with versions and real outcomes, not provider names alone. Original contributions are Apache-2.0.
