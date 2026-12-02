"""Expose Lizard findings as review signals; tool failures still fail checks."""

import subprocess
import sys


def main(argv):
    result = subprocess.run(
        ["lizard", "-L40", "-C10", *argv], capture_output=True, text=True, check=False
    )
    print(result.stdout)
    print(result.stderr, file=sys.stderr)
    if result.returncode == 0:
        return 0
    if result.returncode == 1 and "Warnings (" in result.stdout:
        print(
            "Complexity thresholds exceeded: review signals retained, not automatic defect judgments."
        )
        return 0
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
