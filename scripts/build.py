"""Build the manual installation archive from a narrow list of release files."""

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
component = ROOT / "custom_components/icloud"
manifest = json.loads((component / "manifest.json").read_text())
assert manifest["domain"] == "icloud"
assert manifest["requirements"] == ["pyicloud==2026.11.1"]
target = ROOT / "dist/icloud-session-fix.zip"
target.parent.mkdir(exist_ok=True)
files = [
    *component.glob("*.py"),
    *component.glob("translations/*.json"),
    *(
        component / name
        for name in (
            "icons.json",
            "manifest.json",
            "services.yaml",
            "strings.json",
            "LICENSE.md",
            "NOTICE.md",
        )
    ),
]
with ZipFile(target, "w") as z:
    for source in sorted(files):
        if source.is_symlink() or source.resolve().parent not in (
            component,
            component / "translations",
        ):
            raise ValueError(source)
        data = source.read_bytes()
        if source.suffix == ".json":
            json.loads(data)
        if source.suffix == ".py":
            compile(data, str(source), "exec")
        if any(
            term in data
            for term in (b"/Users/", b"TARGET_ENTRY", b"local_session", b"TEST_KEY")
        ):
            raise ValueError(source)
        info = ZipInfo(source.relative_to(ROOT).as_posix(), (2026, 12, 29, 0, 0, 0))
        info.external_attr = 0o100644 << 16
        z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
digest = hashlib.sha256(target.read_bytes()).hexdigest()
target.with_suffix(".zip.sha256").write_text(f"{digest}  {target.name}\n")
print(manifest["version"], len(files), "files", digest)
