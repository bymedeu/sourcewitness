"""Run only inside a dedicated systemd delegated service with CPU/memory caps."""

import json
import os
import sys
import tempfile
from pathlib import Path

from sourcewitness.adapters import command, parse_diagnostics
from sourcewitness.execution import Boundary, run_trusted


def main():
    rel = Path("/proc/self/cgroup").read_text().strip().split("::")[-1]
    parent = Path("/sys/fs/cgroup") / rel.lstrip("/")
    supervisor = parent / "supervisor"
    supervisor.mkdir(exist_ok=True)
    (supervisor / "cgroup.procs").write_text(str(os.getpid()))
    (parent / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    boundary = Boundary(parent)
    results = {}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = root / "sample.cpp"
        source.write_text("int main() { int *p = nullptr; return *p; }\n")
        result = run_trusted(command("clang-analyzer", source), boundary)
        parsed = parse_diagnostics(result["output"], root)
        results["static_analysis"] = {
            "status": result["status"],
            "diagnostics": len(parsed),
            "output": result["output"].replace(temp, "<workspace>"),
        }
        assert result["status"] == "completed" and parsed, result
        source.write_text("int main() { return 0; }\n")
        clean = run_trusted(command("clang-analyzer", source), boundary)
        assert clean["status"] == "completed" and not parse_diagnostics(
            clean["output"], root
        ), clean
        results["correct_control"] = {"status": "completed", "diagnostics": 0}
        source.write_text("int main( {\n")
        broken = run_trusted(command("warnings", source), boundary)
        assert broken["status"] == "failed", broken
        results["failed_build"] = {"status": "failed", "accurately_reported": True}
        build_dir = root / "build"
        fixture = Path(__file__).resolve().parents[1] / "examples/sample"
        for argv in (
            ["cmake", "-S", str(fixture), "-B", str(build_dir)],
            ["cmake", "--build", str(build_dir), "--parallel", "1"],
            [
                "ctest",
                "--test-dir",
                str(build_dir),
                "--parallel",
                "1",
                "--output-on-failure",
            ],
        ):
            built = run_trusted(argv, boundary, output_limit=16 * 1024**2)
            assert built["status"] == "completed", built
        results["cmake_ctest"] = "passed"
        binary = root / "sample"
        source.write_text(
            "#include <cstdlib>\nint main(int argc, char**) { int* p=new int[1]; p[argc]=4; int value=p[argc]; delete[] p; return value; }\n"
        )
        built = run_trusted(
            [
                "clang++",
                "-O0",
                "-g",
                "-fsanitize=address",
                str(source),
                "-o",
                str(binary),
            ],
            boundary,
            output_limit=16 * 1024**2,
        )
        assert built["status"] == "completed", built
        result = run_trusted([str(binary)], boundary)
        results["sanitizer"] = {
            "status": result["status"],
            "detected": "heap-buffer-overflow" in result["output"],
        }
        assert results["sanitizer"]["detected"], result
        fuzz = root / "fuzz.cpp"
        fuzz.write_text(
            '#include <cstddef>\n#include <cstdint>\n#include <cstdlib>\nextern "C" int LLVMFuzzerTestOneInput(const uint8_t* d, size_t n) { if(n && d[0]==42) std::abort(); return 0; }\n'
        )
        fuzzbin = root / "fuzzer"
        built = run_trusted(
            ["clang++", "-fsanitize=fuzzer,address", str(fuzz), "-o", str(fuzzbin)],
            boundary,
            output_limit=16 * 1024**2,
        )
        assert built["status"] == "completed", built
        seed = root / "seed"
        seed.write_bytes(b"*")
        result = run_trusted([str(fuzzbin), str(seed), "-runs=1"], boundary)
        results["fuzz_reproduction"] = {
            "status": result["status"],
            "detected": "deadly signal" in result["output"],
        }
        assert results["fuzz_reproduction"]["detected"], result
        result = run_trusted(
            [sys.executable, "-c", "import time; time.sleep(20)"], boundary, timeout=1
        )
        results["timeout"] = {"status": result["status"]}
        assert result["status"] == "timeout"
        before = (boundary.path / "cpu.stat").read_text()
        result = run_trusted(
            [
                sys.executable,
                "-c",
                'import subprocess,sys,time; p=[subprocess.Popen([sys.executable,"-c","while True: pass"]) for _ in range(3)]; time.sleep(3)',
            ],
            boundary,
            timeout=5,
        )
        after = (boundary.path / "cpu.stat").read_text()

        def stat(text):
            return {k: int(v) for k, v in (line.split() for line in text.splitlines())}

        delta = (stat(after)["usage_usec"] - stat(before)["usage_usec"]) / 1e6
        quota, period = map(int, (boundary.path / "cpu.max").read_text().split())
        allowed = quota / period * result["wall_seconds"]
        results["aggregate_cpu"] = {
            "cpu_seconds": delta,
            "wall_seconds": result["wall_seconds"],
            "quota_cpu_equivalents": quota / period,
            "maximum_cpu_seconds_with_tolerance": allowed + 0.3,
            "throttled_periods": stat(after).get("nr_throttled", 0)
            - stat(before).get("nr_throttled", 0),
        }
        assert delta <= allowed + 0.3, results["aggregate_cpu"]
        assert not (boundary.path / "cgroup.procs").read_text().strip(), (
            "descendants remain"
        )
        results["process_cleanup"] = "passed"
        benchmark = root / "bench.cpp"
        benchmark.write_text(
            '#include <chrono>\n#include <iostream>\nint main(){ volatile unsigned long long sum=0; auto start=std::chrono::steady_clock::now(); for(unsigned i=0;i<1000000;++i) sum=sum+i; auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count(); std::cout << ns << " " << sum << "\\n";}\n'
        )
        benchbin = root / "bench"
        built = run_trusted(
            ["clang++", "-std=c++17", "-O2", str(benchmark), "-o", str(benchbin)],
            boundary,
            output_limit=16 * 1024**2,
        )
        assert built["status"] == "completed", built
        samples = []
        for _ in range(5):
            sample = run_trusted([str(benchbin)], boundary)
            assert sample["status"] == "completed", sample
            ns, checksum = map(int, sample["output"].split())
            assert checksum == 499999500000
            samples.append(ns)
        results["benchmark"] = {
            "description": "volatile integer accumulation; synthetic smoke test, no optimization comparison",
            "iterations": 1000000,
            "samples_ns": samples,
            "compiler": "Clang 23.1.1",
            "flags": ["-std=c++17", "-O2"],
            "cpu_quota": (boundary.path / "cpu.max").read_text().strip(),
            "warmup": "none; smoke test only",
            "repetitions": 5,
        }
    print(json.dumps(results, indent=2))
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
