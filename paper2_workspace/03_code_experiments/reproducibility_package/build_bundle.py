"""Package every manifest-listed source and frozen input with repository paths."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[3]
PACKAGE = Path(__file__).resolve().parent
ARCHIVE = PACKAGE / "paper2_final_reproducibility_bundle_20261202.zip"
PACKAGE_FILES = (
    "README.md",
    "verification_report.md",
    "theory_to_code.md",
    "manuscript_experiment_map.csv",
    "package_manifest.json",
    "verify_and_rebuild.py",
    "build_manifest.py",
    "build_bundle.py",
    "requirements-reproduce.txt",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    manifest = json.loads((PACKAGE / "package_manifest.json").read_text(encoding="utf-8"))
    paths = {entry["path"] for entry in manifest["entries"]}
    paths.update((PACKAGE / name).relative_to(ROOT).as_posix() for name in PACKAGE_FILES)
    with zipfile.ZipFile(ARCHIVE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for relative in sorted(paths):
            source = ROOT / Path(relative)
            if not source.is_file():
                raise FileNotFoundError(source)
            info = zipfile.ZipInfo(relative, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    with zipfile.ZipFile(ARCHIVE) as bundle:
        bad = bundle.testzip()
        if bad:
            raise RuntimeError(f"archive CRC failure: {bad}")
        expected = len(paths)
        actual = len(bundle.infolist())
        if actual != expected:
            raise AssertionError(f"archive entry count differs: {actual} != {expected}")

    checksum = sha256(ARCHIVE)
    (PACKAGE / "bundle_sha256.txt").write_text(
        f"{checksum}  {ARCHIVE.name}\n", encoding="ascii", newline="\n"
    )
    print(f"created {ARCHIVE.name}: {len(paths)} files, {ARCHIVE.stat().st_size} bytes")
    print(f"SHA-256 {checksum}")


if __name__ == "__main__":
    main()
