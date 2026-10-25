"""Build an allowlisted LOCAL TEST archive; no install, publish, or client build."""
import argparse
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.1.0-beta"
ADDON = "GuildLevelTracker"
ARCHIVE = "WoWForeverLevelTracker-Addon-v" + VERSION + ".zip"
FILES = ("GuildLevelTracker.toc", "Tracker.lua", "README-BETA.md")


def build(output_dir):
    source = ROOT / "addon" / ADDON
    payloads = {}
    for name in FILES:
        path = source / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Expected regular allowlisted addon file: " + name)
        payloads[ADDON + "/" + name] = path.read_bytes()
    toc = payloads[ADDON + "/GuildLevelTracker.toc"].decode("utf-8")
    if "## SavedVariables: GuildLevelTrackerDB" not in toc:
        raise ValueError("SavedVariables contract mismatch")
    references = [line.strip() for line in toc.splitlines()
                  if line.strip() and not line.startswith("#")]
    if references != ["Tracker.lua"]:
        raise ValueError("Unexpected manifest references")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    archive = output_dir / ARCHIVE
    manifest = output_dir / "SHA256SUMS.txt"
    if archive.exists() or manifest.exists():
        raise FileExistsError("Refusing to overwrite an existing archive or manifest")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_STORED) as bundle:
        for name, content in sorted(payloads.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, content)
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    with manifest.open("x", encoding="ascii") as stream:
        stream.write(checksum + "  " + ARCHIVE + "\n")
    return archive, checksum


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New output directory; existing files are never overwritten")
    parser.add_argument("--test-archive", action="store_true",
                        help="Acknowledge unverified Interface/API; not a live-ready release")
    args = parser.parse_args()
    if not args.test_archive:
        parser.error("Only --test-archive is supported; live compatibility is unresolved")
    output = args.output or ROOT / "dist" / ("v" + VERSION)
    archive, checksum = build(output)
    print("LOCAL TEST ONLY: Interface/API unverified; Windows client ZIP not built.")
    print(archive)
    print("SHA256:", checksum)


if __name__ == "__main__":
    main()
