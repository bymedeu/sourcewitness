# Installation

The core requires Python 3.11+ with a functioning packaging/virtual-environment setup. It has no runtime
Python dependencies, compiler requirement, model-provider subscription or additional API-key requirement.
Portable CI tests Python 3.11 and 3.14 on Linux, Windows and macOS; intermediate versions are not separately tested.
This remains a development preview. Read compatibility.md and acceptance.md before relying on an integration.

## From the public repository

On Linux/macOS, from a new checkout:

```sh
git clone https://github.com/bymedeu/sourcewitness.git
cd sourcewitness
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/sourcewitness --version
.venv/bin/sourcewitness doctor
.venv/bin/sourcewitness list-skills
.venv/bin/sourcewitness audit examples/sample --output /tmp/sourcewitness-first-audit
```

The last command deliberately returns 3 and writes a partial investigation: deterministic inventory does
not perform agent semantic review. Use a new output location for each experiment. Existing output should
not be treated as resumable state; migration/resume is unfinished. The CMake workflow explicitly requires
a new output directory.

On Windows PowerShell, create the environment with `py -3.11 -m venv .venv` and use
`.venv\Scripts\python.exe -m pip install .` and `.venv\Scripts\sourcewitness.exe` for the same core commands.
Choose an output directory outside the checkout, such as a new directory under `$env:TEMP`.
Linux cgroup execution is unavailable on Windows/macOS; source-only operations remain usable.

If the Python installation lacks pip/venv support, select a Python packaging environment that supplies them.
The toolkit does not change global packages or compiler configuration. Building from source needs setuptools;
pip normally obtains the build backend. For offline use, prepare a wheel in an environment that already has it.

## Offline wheel

Build in a prepared packaging environment:

```sh
python -m pip wheel . --no-deps --wheel-dir dist
```

Copy that wheel to the destination and install into its virtual environment:

```sh
python -m pip install --no-index --no-deps /path/to/sourcewitness-0.1.0.dev1-py3-none-any.whl
sourcewitness list-skills
```

Activate the environment or use the full executable path. Installed deterministic inventory/reporting and
packaged skill files operate without network requests. Executing target build scripts may itself require
dependencies or network access; acquire approved dependencies separately and use only supported execution modes.

## Skills and optional tools

```sh
sourcewitness install-skills /tmp/sourcewitness-skills
```

The destination must not exist. Manually load audit-repository/SKILL.md in your existing coding agent and
ask it to audit the target. Deep, comprehensive, repository-wide and audit-only are the investigation defaults.
Host-native discovery and model effectiveness remain untested; no provider call is hidden in the CLI.

No analysis tool is installed automatically. `sourcewitness capabilities` detects executables; detection is
not evidence of an operational adapter. See tool-matrix.md for tested paths. For a trusted Linux CMake project,
follow cmake-workflow.md and resources.md to establish a shared delegated quota before executing it.
If hard enforcement is unavailable, use source-only operation; strict execution fails closed.
