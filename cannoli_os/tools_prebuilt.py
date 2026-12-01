"""Package the tool Firebreak gives the Echo to patch its SELinux policy in recovery,
where TWRP has none, as one archive to publish.

`magiskpolicy` is topjohnwu's Magisk, taken unmodified from its APK. Firebreak makes the
rooted system image itself, on the computer, so this is the one program of the route the Echo
runs in recovery; the SquashFS tools an earlier shape had it repack with are no longer in the
archive. The tool is under the GPL, so the archive carries its licence and names where its
source is (RELEASING.md, "The policy tool").
"""

from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from cannoli_os.system import POLICY_SHA

LICENSES = Path(__file__).resolve().parent.parent / "licenses"
MAGISK = "v30.7"
MAGISK_URL = (
    "https://github.com/topjohnwu/Magisk/releases/download/v30.7/Magisk-v30.7.apk"
)
SOURCE = (
    "magiskpolicy: libmagiskpolicy.so from Magisk",
    MAGISK,
    "GPL-3.0",
    MAGISK_URL,
    "e0d32d2123532860f97123d927b1bb86c4e08e6fd8a48bfc6b5bee0afae9ebd5",
    "GPL-3.0.txt",
)
STAMP = (1980, 1, 1, 0, 0, 0)


def built(*, policy: Path, output: Path) -> dict:
    files = {"magiskpolicy": policy.read_bytes()}
    require(
        hashlib.sha256(files["magiskpolicy"]).hexdigest() == POLICY_SHA,
        "Unexpected policy executable",
    )
    manifest = {
        "files": {
            name: {"sha256": sha(data), "size": len(data)}
            for name, data in sorted(files.items())
        },
        "format": 1,
        "magisk": MAGISK,
        "product": "cannoli",
    }
    name = "cannoli-tools-" + identity(manifest["files"]) + ".zip"
    members = {
        **files,
        "NOTICE.txt": notice().encode(),
        "tools.json": (json.dumps(manifest, indent=2) + "\n").encode(),
    }
    output.mkdir(parents=True, exist_ok=False)
    archive = output / name
    with zipfile.ZipFile(archive, "w") as zipped:
        for member, data in sorted(members.items()):
            info = zipfile.ZipInfo(member, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o100755 if member in files else 0o100644) << 16
            zipped.writestr(info, data)
    digest = sha(archive.read_bytes())
    (output / "SHA256SUMS").write_text(f"{digest}  {name}\n")
    print(f"{name}  {archive.stat().st_size} bytes  sha256 {digest}")
    for member, data in sorted(files.items()):
        print(f"{member}  {len(data)} bytes  sha256 {sha(data)}")
    return manifest


def identity(files: dict) -> str:
    lines = "".join(
        f"{name}:{entry['sha256']}\n" for name, entry in sorted(files.items())
    )
    return hashlib.sha256(lines.encode()).hexdigest()[:8]


def notice() -> str:
    title, version, licence, url, digest, text = SOURCE
    return (
        "\n".join(
            [
                "Notices for the policy tool",
                "=============================",
                "",
                "Firebreak gives this one ARM32 program to the Echo Dot (5th Generation), which its",
                "recovery runs to patch the SELinux policy of the rooted system image Firebreak makes",
                "on the computer. magiskpolicy is topjohnwu's, taken unmodified from his Magisk APK,",
                "under the licence named with it below, whose full text follows.",
                "",
                f"Corresponding source of magiskpolicy: Magisk {MAGISK}, GPL-3.0,",
                "  https://github.com/topjohnwu/Magisk/tree/v30.7",
                f"  its APK: {url}",
                f"  sha256 {digest}",
                "  the file is lib/armeabi-v7a/libmagiskpolicy.so, unmodified.",
                "",
                f"[{title.strip()} {version}: {licence}]",
                (LICENSES / text).read_text().rstrip(),
                "",
            ]
        )
        + "\n"
    )


def require(condition: bool, message: str) -> None:  # ruff: ignore[boolean-type-hint-positional-argument]
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    try:
        built(policy=args.policy, output=args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"cannoli_os.tools_prebuilt: {error}\n")


if __name__ == "__main__":
    main()
