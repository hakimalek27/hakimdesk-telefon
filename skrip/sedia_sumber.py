#!/usr/bin/env python3
"""Ubah klon bersih RustDesk 1.5.5 menjadi sumber HakimDesk.

    HAKIMDESK_HOS=... HAKIMDESK_KUNCI=... python3 -I sedia_sumber.py <folder sumber>

Berhenti jika commit tidak sepadan, folder sudah diubah, tampalan tidak masuk
dengan tepat, atau hos/kunci tidak sah. Hos dan kunci tidak pernah dipaparkan.
"""
import base64
import binascii
import os
import pathlib
import re
import shutil
import subprocess
import sys

AKAR = pathlib.Path(__file__).resolve().parent.parent
COMMIT = {
    ".": "c8fcee54fa301850cbe22190e0c2dc38ba4f67bf",
    "libs/hbb_common": "4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae",
}
TAMPALAN = {".": "rustdesk", "libs/hbb_common": "hbb_common"}
PAKEJ_ASAL, PAKEJ = "com.carriez.flutter_hbb", "my.wehdah.hakimdesk"
HOS_AWAM = "rs-ny.rustdesk.com"
KUNCI_AWAM = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="


class Gagal(Exception):
    pass


def semak_hos(hos):
    label = r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?"
    if not re.fullmatch(r"(%s\.)+[a-z]{2,}" % label, hos or ""):
        raise Gagal("HAKIMDESK_HOS bukan nama hos yang sah")
    if hos == "rustdesk.com" or hos.endswith(".rustdesk.com"):
        raise Gagal("HAKIMDESK_HOS ialah pelayan awam RustDesk")
    return hos


def semak_kunci(kunci):
    try:
        mentah = base64.b64decode(kunci or "", validate=True)
    except (binascii.Error, ValueError):
        mentah = b""
    if len(mentah) != 32 or base64.b64encode(mentah).decode() != kunci:
        raise Gagal("HAKIMDESK_KUNCI bukan base64 bagi 32 bait")
    if kunci == KUNCI_AWAM:
        raise Gagal("HAKIMDESK_KUNCI ialah kunci pelayan awam RustDesk")
    return kunci


def git(folder, *hujah):
    p = subprocess.run(["git", "-C", str(folder), *hujah], capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        raise Gagal("git %s dalam %s: %s" % (hujah[0], folder, p.stderr.strip()[:600]))
    return p.stdout.strip()


def ganti_dalam_pokok(folder, peta):
    """Ganti teks dalam semua fail teks; pulangkan bilangan gantian bagi setiap kunci."""
    kiraan = dict.fromkeys(peta, 0)
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        asal = data = p.read_bytes()
        if b"\0" in data:
            continue
        for a, b in peta.items():
            kiraan[a] += data.count(a.encode())
            data = data.replace(a.encode(), b.encode())
        if data != asal:
            p.write_bytes(data)
    return kiraan


def sedia(sumber, hos, kunci):
    hos, kunci = semak_hos(hos), semak_kunci(kunci)
    for bahagian, commit in COMMIT.items():
        if git(sumber / bahagian, "rev-parse", "HEAD") != commit:
            raise Gagal("commit %s bukan yang dipin" % bahagian)
        if git(sumber / bahagian, "status", "--porcelain", "--untracked-files=no"):
            raise Gagal("%s sudah diubah; guna klon yang bersih" % bahagian)
    for bahagian, nama in TAMPALAN.items():
        senarai = sorted((AKAR / "tampalan" / nama).glob("*.patch"))
        if not senarai:
            raise Gagal("tiada tampalan untuk " + nama)
        for t in senarai:
            git(sumber / bahagian, "apply", "--whitespace=nowarn", str(t))
            print("tampalan: %s/%s" % (nama, t.name))

    android = sumber / "flutter" / "android"
    if not ganti_dalam_pokok(android, {PAKEJ_ASAL: PAKEJ})[PAKEJ_ASAL]:
        raise Gagal("nama pakej asal tidak ditemui")
    config = sumber / "libs" / "hbb_common" / "src"
    kiraan = ganti_dalam_pokok(config, {"@@HAKIMDESK_HOS@@": hos, "@@HAKIMDESK_KUNCI@@": kunci})
    if set(kiraan.values()) != {1}:
        raise Gagal("setiap pemegang tempat mesti ada tepat sekali")

    res = android / "app" / "src" / "main" / "res"
    for p in res.glob("mipmap-*/ic_*"):
        p.unlink()
    shutil.copytree(AKAR / "ikon" / "res", res, dirs_exist_ok=True)

    # Semak hasil, bukan niat.
    for folder, corak, dilarang in (
        (sumber / "src", "*.rs", (HOS_AWAM, KUNCI_AWAM, "@@HAKIMDESK")),
        (sumber / "libs", "*.rs", (HOS_AWAM, KUNCI_AWAM, "@@HAKIMDESK")),
        (sumber / "flutter" / "lib", "*.dart", (HOS_AWAM, "@@HAKIMDESK", "scan_page.dart'")),
        (android, "*", (PAKEJ_ASAL,)),
    ):
        for p in folder.rglob(corak):
            if p.is_file():
                data = p.read_bytes()
                for d in dilarang:
                    if d.encode() in data:
                        raise Gagal("%s masih mengandungi %s" % (p.relative_to(sumber), d))
    print("sumber sedia: pakej %s, hos dan kunci terisi" % PAKEJ)


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        sedia(pathlib.Path(sys.argv[1]).resolve(), os.environ.get("HAKIMDESK_HOS"), os.environ.get("HAKIMDESK_KUNCI"))
    except Gagal as e:
        print("GAGAL: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
