"""Exercise a freshly built archive across three independent Home Assistant processes."""

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
archive = ROOT / "dist" / "icloud-session-fix.zip"
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    shutil.copytree(
        ROOT / "tests", work / "tests", ignore=shutil.ignore_patterns("__pycache__")
    )
    shutil.copy(ROOT / "pyproject.toml", work)
    target = work / "tests/components/icloud"
    for stage in range(3):
        if stage == 1:
            with zipfile.ZipFile(archive) as z:
                assert all(
                    n.startswith("custom_components/icloud/")
                    and ".." not in Path(n).parts
                    for n in z.namelist()
                )
                z.extractall(work)
        if stage == 2:
            (work / "custom_components/icloud").rename(work / "removed")
        pkg = (
            "custom_components.icloud"
            if stage == 1
            else "homeassistant.components.icloud"
        )
        for name in ("conftest.py", "const.py", "test_roundtrip.py"):
            src = (
                ROOT / "scripts/registry_probe.py"
                if name == "test_roundtrip.py"
                else ROOT / "tests/components/icloud" / name
            )
            (target / name).write_text(
                src.read_text().replace("custom_components.icloud", pkg)
            )
        print(f"Testing {pkg} in process {stage + 1}", flush=True)
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--disable-warnings",
                "tests/components/icloud/test_roundtrip.py",
            ],
            cwd=work,
            env=dict(os.environ, STAGE=str(stage)),
            check=True,
            timeout=90,
        )
