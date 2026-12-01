# Release process

Retired: nothing is published from this repository. The adb daemon, the policy
tool and the UBI helper are twrp_device_amazon_cannoli's to publish now
(README.md), and no bundle is released. What follows is the record.

Building does not publish sources, create
a GitHub release or post to XDA. The model for eventual publication is
R0rt1z2's separation of device sources, downloadable artifacts and
[device-specific installation threads](https://github.com/R0rt1z2/amonet/tree/mt8163-echo-show).

When preparing a public source release, identify the exact source commit
and pinned manifest, supported device and stock build, build commands,
known limitations and validation results. Link the matching recovery source,
OS source, Firebreak installer and FTVDB stock record. Retain existing
licenses and credits. Record changes against the preceding release.

If downloadable artifacts are later released, attach them to the matching
GitHub release with their sizes and SHA-256 checksums; keep them out of Git.
Publish only artifacts intentionally built for distribution. Recovery images
take no serial and OS bundles embed no host ADB key, but both still contain
Amazon's code, so a maintainer's local build is not a generic release image.

## The UBI helper to publish

`ubivol.img` is the one build output of this tree that Firebreak is to
fetch as it fetches boot-root.zip: from a fixed URL, pinned by SHA-256 and
size. It is `cannoli_os/ubivol.c`, compiled by the build with NDK r21e and
stripped: this repository's own BSD-2-Clause code, a static ARM32
executable with nothing of Amazon's in it. The same source and the same NDK
give the same bytes: `8b9aa06a…1eff`, 406,036 bytes, from the 2026-11-20
bundle and from a rebuild on 2026-11-30.

1. Take `ubivol.img` from a bundle built by this tree, or compile it with
   the two commands `cannoli_os.build` runs.
2. Create a GitHub release on this repository tagged with the hash,
   `ubivol-8b9aa06a`, and attach the file and a `SHA256SUMS`.
3. Put its name, size and SHA-256, and the release URL, in Firebreak's
   Cannoli route. A file is never replaced under the same name: changed
   source gives another hash, so another release and other pins.

## The ADB daemon to publish

Rooted A needs a daemon that runs as root and asks for no key, which stock
Fire OS's user build does not. Bundles so far took the daemon out of Google's
Android 7.1.1 emulator image, which `cannoli_os.prepare` still fetches. That
is AOSP `system/core/adb`: built here from the public tag, it differs from
Google's in 32 bytes, the build ID and the commit hash in its version string.
Google's SDK terms let a component under an open-source licence be passed on
under that licence. But a static Android 7.1.1 daemon links `external/fec`,
Phil Karn's Reed-Solomon code under the LGPL, through its verity services; of
Google's build we could offer neither the objects to relink against a changed
library nor its exact sources. So the daemon to publish is built here, without
the remount and verity services and so without that library: `adbd/build.sh`,
then `python3 -m cannoli_os.adbd_prebuilt` (README.md, "Build the ADB
daemon"). It is AOSP code under Apache-2.0 and BSD-style licences, with GCC's
runtime library under its exception; the archive's `NOTICE.txt` holds the
notice file of every project linked in.

1. Build and pack. The same sources give the same bytes: the daemon
   `8c38b2eb…`, 679,524 bytes, and `adbd-8c38b2eb.zip`, 423,866 bytes,
   `d1cf42b1…`, from two trees.
2. Run it on a Dot before the first release, or say in the release notes that
   nobody has: what has run so far is Google's daemon, the same code with two
   services this one lacks.
3. Create a GitHub release on this repository tagged with the daemon's hash,
   `adbd-8c38b2eb`, and attach the archive and its `SHA256SUMS`.
4. Put the archive's name, size and SHA-256, and the release URL, in
   Firebreak's Cannoli route. It is never replaced under the same name: other
   bytes get another name, release and pins.

This is the maintainers' reading of those licences and terms, not legal advice.

## The policy tool to publish

Firebreak makes the Echo's rooted system image on the computer, and the one
program the Echo runs for that in TWRP is `magiskpolicy`, which TWRP lacks:
topjohnwu's, unmodified from his Magisk v30.7, in one archive made by
`python3 -m cannoli_os.tools_prebuilt` (README.md, "The policy tool to
publish"). It is under the GPL, version 3; `NOTICE.txt` in the archive carries
the licence's full text and where Magisk's source is. A release of the binary
has to offer its corresponding source from the same place.

1. Pack. The same APK gives the same bytes: `magiskpolicy` `e5fafc1f…`,
   256,104 bytes; `cannoli-tools-0ff82b74.zip`, 163,912 bytes, `7a637662…`,
   the same from two packings.
2. Create a GitHub release on this repository tagged with the archive's hash,
   `tools-0ff82b74`, and attach the archive and its `SHA256SUMS`.
3. Name the Magisk tag, `v30.7`, in the release notes, with its repository.
4. Put the archive's name, size and SHA-256, and the release URL, in
   Firebreak's Cannoli route. It is never replaced under the same name: other
   bytes get another name, release and pins.

Until 2026-12-01 the archive held `mksquashfs` and `unsquashfs` too, this tree's
build of squashfs-tools for a repack on the Echo that ran on no Dot. Both left
it with their build, and `tools-9f70a2f9` is superseded by `tools-0ff82b74`.

The same reading of that licence applies as above, and the same reservation:
this is not legal advice.

An eventual XDA opening post should identify Cannoli/NS6575/8349, point to
those exact sources and downloads, and link the installation and restore
guide. Include what works, untested operations, changes and credits. The
current guide documents the replacement of B before backup and the limits
of restoring A. Link the real thread from the supported-device table once
one is published; until then the Firebreak guide is the installation entry.

This describes future publication. No XDA thread or binary release is
claimed by the current source repositories.
