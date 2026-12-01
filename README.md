# Cannoli OS builder

> [!IMPORTANT]
> Retired on 2026-12-01. Firebreak roots an Echo Dot 5 with nothing to build now
> and makes the rooted system image itself, on the computer, so the bundle this
> tree assembles is used by no route. The three artifacts it published for
> Firebreak, the adb daemon, the SELinux policy tool and the UBI helper, moved
> with their scripts to
> [twrp_device_amazon_cannoli](https://github.com/Gamer92000/twrp_device_amazon_cannoli),
> which publishes them from its releases beside the recovery. This repository is
> kept for the record: its `prepare` and `build` are the earlier route, and
> nothing is to be published from here.

Build rooted stock Fire OS **NS6575/8349** for the Echo Dot (5th Generation),
codename Cannoli, and assemble a format-1 bundle for
[Firebreak](https://github.com/Gamer92000/firebreak).
This is an offline stock-image repacker, not an AOSP ROM build. It never
connects to or flashes a device.

TWRP is built separately in
[twrp_device_amazon_cannoli](https://github.com/Gamer92000/twrp_device_amazon_cannoli).
Neither builder needs a Firebreak checkout or Python package.

## Supported device

| Device | Codename | Stock build | Installation |
| --- | --- | --- | --- |
| Echo Dot (5th Generation) | cannoli | NS6575/8349 | [Firebreak guide][install] |

Recovery source and installation tooling are kept separate, following
[R0rt1z2's Echo projects](CONVENTIONS.md). This repository repacks stock
Fire OS rather than building LineageOS, so it keeps its builder name and layout.

## Build on x86-64 Linux

Use Python 3.10 or later. Run commands from this repository root. Allow
about 6 GB here, 26 GB for the separate TWRP source tree and 4 GB for the
ADB daemon's.

```sh
sudo apt install python3 unzip squashfs-tools qemu-user util-linux adb
python3 -m cannoli_os.prepare "$PWD/work/inputs"
```

The firmware entry point is [FTVDB's Cannoli 8349 record][firmware]. The
preparer resolves its matching download link and verifies the OTA SHA-256
before extraction. It fails if the record is unavailable or ambiguous; it
has no hardcoded CDN fallback. To use a previously downloaded OTA, add
`--ota /absolute/path/to/update.bin`; the same hash is required. Cached files
are verified too. Extracted images, NDK r21e, Magisk v30.7 and the extracted
Google emulator ADB daemon have pinned hashes. The emulator archive itself
is not pinned; its selected daemon must match before use. `--adbd` takes
that daemon, or the one this repository builds ("Build the ADB daemon").

Build and package recovery using the TWRP repository's README. Its output
directory must contain `recovery.json` and `boot_b.img`.

```sh
RECOVERY=/absolute/path/to/twrp_device_amazon_cannoli/work/recovery
PORT=/absolute/path/to/echo-dot-assist
sudo python3 -m cannoli_os.build \
  --images "$PWD/work/inputs/images" \
  --recovery "$RECOVERY" \
  --adbd "$PWD/work/inputs/adbd" \
  --policy "$PWD/work/inputs/magiskpolicy32" \
  --ndk "$PWD/work/inputs/android-ndk-r21e" \
  --port "$PORT" \
  --output "$PWD/work/bundle"
```

Use a new output directory. Root is needed to preserve SquashFS ownership
and SELinux labels. The recovery manifest must match the build, image size
and SHA-256; a mismatched or damaged recovery is rejected before repacking
the OS. Neither builder takes a USB serial: one bundle serves every unit,
and Firebreak reads the serial from the Dot it installs.

`--port` bakes the Echo Dot Assist port in, so the image boots headless
instead of rooted stock. The bake installs **every file of the port's own
update bundle** into `/system/hassmic` — the same set a pushed update
installs — so build that bundle from the tree you are baking, right before
the firmware build:

```sh
cd /absolute/path/to/echo-dot-assist
NDK=/absolute/path/to/cannoli-os-builder/work/inputs/android-ndk-r21e \
  DEVICE=cannoli STUBS=1 make all
DEVICE=cannoli scripts/bundle.sh secrets/update.key "$(DEVICE=cannoli make -s version)"
```

`STUBS=1` builds without unpacking the firmware into that checkout (the
binaries come out byte-identical; CI builds that way), and `NDK=` reuses
the toolchain the preparer downloaded above. `make kernel-tools
DEVICE=cannoli` first adds the Wi-Fi motion kernel module to the bundle.

A stale `build/cannoli/hassmic.bundle` bakes a stale port; the builder
cannot tell. `hassmic.rc` from the bundle diverts to `/init.hassmic.rc`,
the update key and the SELinux policy come from the port checkout.

The policy patch runs the staged ARM `magiskpolicy` under `qemu-arm`. Sudo's
`secure_path` hides a user-local binary, so on a host without the distro's
`qemu-user`/`qemu-user-static` package pass a static build explicitly:

```sh
  --qemu /absolute/path/to/qemu-arm
```

The bundle contains `access`, `select-a`, `select-b`, `uboot_a`, `uboot_b`,
`boot_a`, `boot_b`, `system_a`, and `ubivol` images plus `bundle.json`.
The builder checks the format, image set, hashes, sizes, magic bytes and
stock A boot image against Firebreak's format-1 contract.

Follow [Firebreak's Cannoli installation guide][install] to install it:

```sh
uv run firebreak unlock --device cannoli \
  --bundle /absolute/path/to/cannoli-os-builder/work/bundle \
  --backup /absolute/path/to/backups/cannoli-original
```

Run that last command from the Firebreak checkout. Rooted A has a root USB
ADB shell that asks for no key, as on every other Echo Dot Assist model; its
network listener stays off, and the port's firewall gate governs adb over
Wi-Fi. SELinux stays enforcing with a permissive root domain. OTA service
autostart is disabled. TWRP B has an unauthenticated root USB shell.
The installer replaces B before taking its A backup; follow its restore
limitations. Do not use generic recovery wipes or ZIP flashing on Cannoli NAND.

## Build the ADB daemon

The daemon is not Amazon's, and the one to publish is not Google's either: it
is AOSP android-7.1.1_r58's `system/core/adb`, built here from 29
commit-pinned projects. `adbd/build.sh` syncs them into a lean tree (near
4 GB; the host needs Google's `repo` launcher, JDK 8 and a 32-bit loader),
applies one patch and builds the static ARM32 executable. The patch leaves
out adb's remount and verity services, which an Echo does not use and which
are what link Android 7.1's LGPL Reed-Solomon library; what remains is AOSP
code under permissive licences (RELEASING.md, "The ADB daemon").

```sh
ADBD_TREE="$PWD/work/adbd" JOBS=8 bash adbd/build.sh
python3 -m cannoli_os.adbd_prebuilt \
  --tree "$PWD/work/adbd" \
  --output "$PWD/work/adbd-prebuilt"
```

Use a new output directory. The same sources give the same daemon, so the
archive is named for it, `adbd-<hash>.zip`: the daemon, a `NOTICE.txt` made
from the notice files of everything linked into it, and an `adbd.json`, with
`SHA256SUMS` beside it. It prints the name, size and SHA-256 to pin in
Firebreak. [RELEASING.md](RELEASING.md) has the procedure.

## The policy tool to publish

Rooted A's system image is made by firebreak itself, on the computer, from the
stock image of the pinned OTA (bboe/firebreak#202), with the same edits
`cannoli_os.system` makes here. The one program the Echo runs for that in TWRP
is `magiskpolicy`, which patches the SELinux policy there, and TWRP has none:
topjohnwu's `magiskpolicy` v30.7, which `cannoli_os.prepare` extracts from his
APK. `cannoli_os.tools_prebuilt` packs it for firebreak to fetch:

```sh
python3 -m cannoli_os.tools_prebuilt \
  --policy "$PWD/work/inputs/magiskpolicy32" \
  --output "$PWD/work/tools-prebuilt"
```

Use a new output directory. `cannoli-tools-<hash>.zip` holds the program, a
`NOTICE.txt` with its licence and where its source is, and `tools.json`, with
`SHA256SUMS` beside it. The same APK gives the same archive. It is under the
GPL; [RELEASING.md](RELEASING.md) says what a release of it has to carry.

## Source layout and checks

- `cannoli_os/`: input preparation, stock-image patching, bundle assembly and
  the daemon's archive to publish.
- `adbd/`: the ADB daemon's pinned manifest, patch, source check and build script.
- `licenses/`: the licence texts of what the archives to publish carry.
- `cannoli_os/patches/`: checked U-Boot preimages and resulting payload hashes.
- `cannoli_os/uboot_buttons.S`: source for the Volume Up recovery hook.
- `tests/`: OTA extraction, firmware resolution, ADB patch and artifact contract checks.

```sh
uv run --with pytest python -m pytest -q
uvx ruff check .
uvx ruff format --check .
bash -n adbd/build.sh
```

See [repository conventions](CONVENTIONS.md), [release process](RELEASING.md),
[source provenance](NOTICE.md)
and [validation](VALIDATION.md). Firmware, toolchains and generated bundles
are excluded from Git. Build artifacts are not automatically published.

[firmware]: https://ftvdb.com/echo/firmware/com.amazon.cannoli.android.os/0bf96b3cd8fca30fdd12f61208e44d76-13323246980-fire-os-6-5-7-5-ns6575-8349-2026-10-27/
[install]: https://github.com/Gamer92000/firebreak/blob/main/docs/cannoli.md
