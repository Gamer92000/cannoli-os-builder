# Validation

Validated on x86-64 Linux on 2026-11-13 during extraction from Firebreak PR #1.

- The OS preparer downloaded the 8349 OTA through the live FTVDB record and
  verified its SHA-256, all extracted stock images, NDK, Magisk policy tool
  and emulator ADB daemon. This used a new input directory.
- The TWRP preparer independently extracted and verified the boot image from
  a local copy of that pinned OTA.
- `build.sh` verified all 226 source-project HEADs against the pinned manifest
  and compiled the recovery ramdisk and headless graphics library into a
  fresh `OUT_DIR`. It reused the existing synced source checkout and cached
  Python 2.7 toolchain; a new network sync was not exercised.
- Recovery packaging produced `boot_b.img` and its serial/hash manifest.
  The OS builder accepted that artifact and built the full nine-image bundle
  with a synthetic validation serial, using the documented root build command.
- Firebreak's actual `load_bundle` accepted the finished format-1 bundle.
- Recovery and all five loader images matched the original builder byte for
  byte when given the same freshly compiled inputs and serial. The OS patch
  implementation is AST-identical to the PR head apart from import paths.
- Python 3.10 tests passed: 52 in the OS builder and 46 in the TWRP builder.
  Ruff checks/formatting and TWRP shell syntax checks passed.
- Firebreak's Linux Python 3.9.25 suite passed 1,372 tests, with four platform
  skips and the Apple-specific floor test deselected. All 57 covered runtime
  modules exceeded 90% line coverage (minimum 92.59%). Lint and package builds
  passed. The exact Apple Python 3.9.6 check belongs to Firebreak's macOS CI.

This validates the repository split and artifact handoff. No device was
flashed during this extraction. Prior hardware validation belongs to the
original Firebreak PR; this does not extend that hardware coverage or certify
generic TWRP operations on Cannoli NAND.

## R0rt1z2 layout follow-up

The recovery device tree was moved to the repository root to follow
R0rt1z2's Echo trees. All six device configuration files remain byte-identical
to the preceding commit and to the files staged by the revised build wrapper.
The wrapper completed an incremental recovery build from the same pinned
sources, packaging passed, and the OS builder accepted the resulting recovery
manifest and image. Recovery tests (46), lint and shell syntax passed.
Firebreak's documentation lint passed after updating the repository links.
No device was flashed for this layout change.

## Keyless ADB follow-up

2026-11-18: the OS builder stopped baking a host ADB key into `/adb_keys`
and now sets `ro.adb.secure=0` instead of `1`, giving rooted A the keyless
root shell every other Echo Dot Assist model has; its network listener stays
off, and the port's firewall gate governs adb over Wi-Fi. The `--adb-key`
build argument is gone. Builder tests (65) and lint pass. The OS patch is no
longer AST-identical to the PR head, and no bundle has been built or flashed
with this change yet.

## No-serial follow-up

2026-11-30: the build takes no `--serial`, `bundle.json` carries none, and a
recovery the TWRP builder packaged for any serial, or for none, is accepted
on its build, size and hash. Builder tests (67) and lint pass. No bundle has
been built with this change.

## UBI helper follow-up

2026-11-30: `ubivol.c` was compiled again with the NDK r21e the preparer
downloads, as the build does (`armv7a-linux-androideabi24-clang -O2
-static`, then `llvm-strip`). The result is the 2026-11-20 bundle's
`ubivol.img` byte for byte, `8b9aa06a…1eff` and 406,036 bytes, so the
helper can be published once and pinned; RELEASING.md says how. Firebreak's
own reader also read the nine images `cannoli-upgrade` writes out of the
pinned OTA, the same bytes `payload_dump.py` gives.

## ADB daemon follow-up

2026-11-30: asked whether Google's emulator daemon may be published, the
finding was that Google's terms allow it but one of its licences makes it the
wrong thing to publish. Google's SDK terms pass a component under an
open-source licence on under that licence, and Google's own notices file
names the daemon Apache-2.0. But Android 7.1.1's `adbd` statically links
`libfec_rs`, Phil Karn's Reed-Solomon code under the LGPL, through
`libfs_mgr` and `libfec`; for a build of Google's we have neither the
objects to relink nor its exact sources.

So the daemon is built here, from 29 commit-pinned projects of AOSP
android-7.1.1_r58, on Arch with 32 cores:

- Without the patch, the build gives 728,964 bytes, Google's daemon's size,
  and differs from it in 32 bytes: the 16-byte build ID, 12 bytes of the
  version string (`2aca93e0f2c5-android` for the public tag's commit,
  `780dc1656556-android` for Google's) and a 4-byte checksum. Every section
  has the same size; of 7,290 strings in each, 7,289 are shared. Google's
  emulator daemon is the public tag's code.
- With `adbd/patches/system-core-adb-no-verity.patch` it gives 679,524 bytes,
  `8c38b2eb…47e4`. Of 2,164 text strings, every one is in the unpatched
  build; the 240 the unpatched build has and this lacks are the verity, ECC,
  remount and fstab handling. A link map shows 520 archive members from 15
  archives and no shared object; `libfec`, `libfec_rs` and `libfs_mgr` are
  not linked, and `external/fec` is not in the tree. The binary names no
  account or machine.
- With `out/` removed the build gave the same bytes. `adbd/build.sh`, run
  from the committed repository into an empty directory, verified the 29
  revisions, synced 3.6 GB and gave the same bytes again; packing from
  either tree gave the same `adbd-8c38b2eb.zip`, 423,866 bytes, `d1cf42b1…`.
- Builder tests (78) and lint pass. Android 7.1's build needed JDK 8, a
  32-bit loader for its Python 2.7.5, and a no-op for `relocation_packer`
  from the SDK-sized `prebuilts/misc`, which it runs over shared libraries
  the daemon does not embed.

No device was flashed: this daemon has not run on a Dot. What has run is
Google's, the same code with the remount and verity services this one lacks.

## Repack tools follow-up

2026-11-30: for the repack on the Echo that bboe/firebreak#202 asks for,
`repack-tools/build.sh` cross-builds squashfs-tools 4.7.5 with zstd 1.6.0 for
ARM32 with NDK r21e. Bionic gives a static executable no `pthread_cancel`, which
mksquashfs calls on its writer thread after the last block and then exits
without joining; `pthread_cancel.c` stands in with a no-op, and the recovery
restore that would join cancelled threads is never taken (`-no-recovery`). From
two directories the build gave the same bytes: `mksquashfs` `ef87c737…`,
1,346,480 bytes, `unsquashfs` `169da9ed…`, 1,178,288 bytes. Under `qemu-arm`:

- `unsquashfs -s` reads the stock 8349 system image as the host's tool does:
  zstd, level 19, 128 KB blocks. Extracting it gives the same 2,746 files with
  the same content as the host's `unsquashfs`. Run as a user it applies the
  umask; on the Echo it runs as root and sets the stock modes.
- `mksquashfs`, given that tree with the OS builder's options, gives an image
  byte-identical to the host's `mksquashfs` from the same tree and options:
  119,918,592 bytes, under the 131,088,384 the `system_a` volume holds.
- With `-mem`, which both tools take: `unsquashfs -mem 32M` peaks at 72 MB and
  `mksquashfs -mem 64M` at 109 MB, against 340 MB and 254 MB with the defaults
  (512 MB and a quarter of RAM), and the image stays byte-identical.

Firebreak's own edit functions, on the stock files, give the same bytes as this
tree's `cannoli_os.system` for all seven edited files, and the rc file and rules
match; `magiskpolicy` under `qemu-arm`, given the stock `sepolicy` and
`root.rules`, gives the `sepolicy` of a bundle this tree built, byte for byte.
`cannoli-tools-9f70a2f9.zip` packs the three tools with their licences:
1,401,865 bytes, `222b8f32…`. Builder tests (86) and lint pass. No device was
flashed: the repack has not run on an Echo.

## Built again after a lost cache

On the evening of 2026-11-30 the staged copies of both archives and the tree
`adbd` was built from were gone from the cache, with the NDK `prepare` had
downloaded. Both were built once more from what the repositories name, and
gave the same bytes: the tools from the two tarballs with the NDK r21e of
echo-dot-assist's `toolchain/` (`mksquashfs` `ef87c737…`, `unsquashfs`
`169da9ed…`, the archive `222b8f32…`), `magiskpolicy` taken from the pinned
Magisk v30.7 APK (`e0d32d21…`); and the daemon from a new checkout of the 29
projects (`repo sync` of 3.6 GB, two minutes here; the build twelve seconds)
with Temurin 8 as the JDK (`1.8.0_514`): `adbd` `8c38b2eb…`, the archive
`d1cf42b1…`. So each is now from three builds.

## The policy tool alone

2026-12-01: firebreak makes the rooted image on the computer now, and the Echo
runs `magiskpolicy` in recovery for the policy alone, so `mksquashfs` and
`unsquashfs` left the tools archive with their build. `cannoli-tools-0ff82b74.zip`
holds `magiskpolicy` `e5fafc1f…`, 256,104 bytes, the bytes of
`cannoli-tools-9f70a2f9.zip` (taken from that archive after it was checked
against its pin), with its notice: 163,912 bytes, `7a637662…`, the same from two
packings. Builder tests (84) and lint pass. No device was flashed.
