"""Restore only the pinned runtime data. No project credentials are needed."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ASSET = "WeiWei-Pet-Windows-Portable.zip"
PREFIX = "WeiWei-Pet/skins/silk/"


def sha256(file):
    with file.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def restore(archive, destination, files):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as folder, ZipFile(archive) as zf:
        stage = Path(folder) / "silk"
        stage.mkdir()
        for name, item in files.items():
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name):
                raise ValueError("Unexpected media name")
            member = zf.getinfo(PREFIX + name)
            if member.file_size != item["size"]:
                raise ValueError(f"Wrong file size for {name}")
            target = stage / name
            with zf.open(member) as src, target.open("xb") as out:
                shutil.copyfileobj(src, out)
            if sha256(target) != item["sha256"]:
                raise ValueError(f"Checksum mismatch for {name}")
        if destination.exists():
            raise FileExistsError(f"Back up and move the existing directory first: {destination}")
        stage.rename(destination)


def repository():
    url = subprocess.check_output(
        ["git", "remote", "get-url", "origin"], cwd=ROOT, text=True
    ).strip()
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:)([A-Za-z0-9-]+/WeiWei-Pet)(?:\.git)?/?",
        url, re.I,
    )
    if not match:
        raise ValueError("Use --repository OWNER/WeiWei-Pet or --from-zip FILE")
    return match[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--from-zip", type=Path)
    group.add_argument("--repository")
    args = parser.parse_args()
    data = json.loads((ROOT / "media-manifest.json").read_text("utf8"))
    version, files = data["version"], data["files"]
    output = ROOT / "skins" / "silk"
    if output.exists():
        if all((output / k).is_file() and sha256(output / k) == v["sha256"] for k, v in files.items()):
            print(f"Verified {len(files)} installed media files.")
            return
        raise SystemExit("Existing media differ. Back them up and move skins/silk before restoring.")
    if args.from_zip:
        restore(args.from_zip, output, files)
    else:
        repo = args.repository or repository()
        if not re.fullmatch(r"[A-Za-z0-9-]+/WeiWei-Pet", repo, re.I):
            raise ValueError("Invalid GitHub repository")
        if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", version):
            raise ValueError("Invalid media version")
        url = f"https://github.com/{repo}/releases/download/{version}/{ASSET}"
        with TemporaryDirectory() as folder:
            zpath = Path(folder) / ASSET
            with urlopen(Request(url, headers={"User-Agent": "WeiWei-Pet-Restore"}), timeout=100) as src:
                with zpath.open("xb") as out:
                    shutil.copyfileobj(src, out)
            restore(zpath, output, files)
    print(f"Restored and verified {len(files)} media files for {version}.")


if __name__ == "__main__":
    main()
