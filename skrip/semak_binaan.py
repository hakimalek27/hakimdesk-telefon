#!/usr/bin/env python3
"""Semak satu APK sebelum ia dibenarkan keluar.

Satu laluan kod untuk semua: APK rasmi (ujian merah), binaan rangka dan binaan
pengawal. AAB ditukar kepada APK universal dengan bundletool dahulu, supaya apa
yang disemak sama jenis dengan apa yang dipasang.

    python -I semak_binaan.py lihat  <apk>
    python -I semak_binaan.py semak  <apk> --profil profil/pengawal.json

Hos dan kunci awam pelayan dibaca daripada HAKIMDESK_HOS dan HAKIMDESK_KUNCI,
bukan daripada hujah, dan tidak pernah dipaparkan.

`lihat` memaparkan isi sahaja. `semak` keluar dengan kod 1 jika ada pelanggaran,
dan kod 2 jika APK tidak dapat dibaca (supaya ralat alat tidak dikira "gagal").

Python tulen, tiada pustaka luar.
"""
import argparse
import json
import os
import struct
import sys
import zipfile

SAIZ_HALAMAN = 0x4000

# Kelas rangka kerja Android yang membezakan aplikasi "dikawal" daripada
# "mengawal". R8 tidak boleh menukar nama kelas rangka kerja.
DEX_TERLARANG_TEPAT = {
    "Landroid/accessibilityservice/AccessibilityService;": "servis Accessibility",
    "Landroid/net/VpnService;": "VPN",
    "Landroid/app/admin/DeviceAdminReceiver;": "pentadbir peranti",
    "Landroid/service/notification/NotificationListenerService;": "pembaca notifikasi",
}
DEX_TERLARANG_AWALAN = {
    "Landroid/media/projection/": "rakaman skrin (MediaProjection)",
    "Landroid/inputmethodservice/": "papan kekunci",
}

# Rujukan sahaja dibenarkan; mewarisinya tidak. androidx.window, yang dibawa oleh
# Flutter, memakai `is InputMethodService` untuk mengenali konteks UI.
DEX_TERLARANG_WARISAN = {
    "Landroid/inputmethodservice/InputMethodService;": "papan kekunci",
}

KEBENARAN_KOMPONEN_TERLARANG = {
    "android.permission.BIND_ACCESSIBILITY_SERVICE": "servis Accessibility",
    "android.permission.BIND_VPN_SERVICE": "VPN",
    "android.permission.BIND_INPUT_METHOD": "papan kekunci",
    "android.permission.BIND_DEVICE_ADMIN": "pentadbir peranti",
    "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE": "pembaca notifikasi",
}
JENIS_SERVIS_MEDIA_PROJECTION = 0x20

ATRIBUT = {
    0x01010001: "label",
    0x01010003: "name",
    0x01010006: "permission",
    0x0101000E: "enabled",
    0x0101000F: "debuggable",
    0x01010010: "exported",
    0x01010018: "authorities",
    0x01010024: "value",
    0x01010025: "resource",
    0x01010027: "scheme",
    0x0101020C: "minSdkVersion",
    0x0101021B: "versionCode",
    0x0101021C: "versionName",
    0x01010270: "targetSdkVersion",
    0x01010271: "maxSdkVersion",
    0x01010280: "allowBackup",
    0x010104EA: "extractNativeLibs",
    0x010104EC: "usesCleartextTraffic",
    0x01010599: "foregroundServiceType",
}
JENIS_KOMPONEN = ("activity", "activity-alias", "service", "receiver", "provider")


class RalatBaca(Exception):
    """APK rosak atau bentuknya tidak difahami; bukan pelanggaran."""


# --- Manifes binari (AXML) ---------------------------------------------------

def _panjang_utf8(data, p):
    nilai = data[p]
    if nilai & 0x80:
        return ((nilai & 0x7F) << 8) | data[p + 1], p + 2
    return nilai, p + 1


def _kolam_teks(data, mula):
    _, saiz_kepala, _ = struct.unpack_from("<HHI", data, mula)
    bil, _, bendera, mula_teks, _ = struct.unpack_from("<IIIII", data, mula + 8)
    utf8 = bool(bendera & 0x100)
    hasil = []
    for i in range(bil):
        off, = struct.unpack_from("<I", data, mula + saiz_kepala + 4 * i)
        p = mula + mula_teks + off
        if utf8:
            _, p = _panjang_utf8(data, p)        # bilangan aksara
            panjang, p = _panjang_utf8(data, p)  # bilangan bait
            hasil.append(data[p:p + panjang].decode("utf-8", "replace"))
        else:
            panjang, = struct.unpack_from("<H", data, p)
            p += 2
            if panjang & 0x8000:
                rendah, = struct.unpack_from("<H", data, p)
                panjang = ((panjang & 0x7FFF) << 16) | rendah
                p += 2
            hasil.append(data[p:p + 2 * panjang].decode("utf-16-le", "replace"))
    return hasil


def baca_axml(data):
    """Pulangkan akar pokok: {"tag", "atribut", "anak"}."""
    jenis, saiz_kepala, _ = struct.unpack_from("<HHI", data, 0)
    if jenis != 0x0003:
        raise RalatBaca("manifes bukan XML binari Android")
    teks, peta, akar, tindanan = [], [], None, []
    p = saiz_kepala
    while p + 8 <= len(data):
        jenis, _, saiz = struct.unpack_from("<HHI", data, p)
        if saiz < 8:
            raise RalatBaca("bongkah XML rosak")
        if jenis == 0x0001:
            teks = _kolam_teks(data, p)
        elif jenis == 0x0180:
            peta = list(struct.unpack_from("<%dI" % ((saiz - 8) // 4), data, p + 8))
        elif jenis == 0x0102:
            _, nama, mula_atr, saiz_atr, bil_atr = struct.unpack_from("<iiHHH", data, p + 16)
            atribut = {}
            for i in range(bil_atr):
                q = p + 16 + mula_atr + i * saiz_atr
                _, n, mentah, _, _, jd, nilai = struct.unpack_from("<iiiHBBI", data, q)
                kunci = ATRIBUT.get(peta[n]) if n < len(peta) else None
                kunci = kunci or teks[n] or "0x%08x" % peta[n]
                if jd == 0x03:
                    v = teks[nilai]
                elif jd == 0x12:
                    v = nilai != 0
                elif jd == 0x01:
                    v = "@0x%08x" % nilai
                elif mentah >= 0 and jd not in (0x10, 0x11):
                    v = teks[mentah]
                else:
                    v = nilai
                atribut[kunci] = v
            nod = {"tag": teks[nama], "atribut": atribut, "anak": []}
            if tindanan:
                tindanan[-1]["anak"].append(nod)
            else:
                akar = nod
            tindanan.append(nod)
        elif jenis == 0x0103:
            tindanan.pop()
        p += saiz
    if akar is None or akar["tag"] != "manifest":
        raise RalatBaca("manifes tiada elemen <manifest>")
    return akar


def ringkas_manifes(akar):
    def anak(nod, tag):
        return [a for a in nod["anak"] if a["tag"] == tag]

    aplikasi = anak(akar, "application")
    if len(aplikasi) != 1:
        raise RalatBaca("manifes mesti ada tepat satu <application>")
    aplikasi = aplikasi[0]
    pakej = akar["atribut"]["package"]
    sdk = anak(akar, "uses-sdk")
    sdk = sdk[0]["atribut"] if sdk else {}
    komponen = []
    for nod in aplikasi["anak"]:
        if nod["tag"] not in JENIS_KOMPONEN:
            continue
        a = nod["atribut"]
        nama = a["name"]
        if nama.startswith("."):
            nama = pakej + nama
        tindakan, skema = set(), set()
        for tapis in anak(nod, "intent-filter"):
            tindakan |= {t["atribut"].get("name") for t in anak(tapis, "action")}
            skema |= {d["atribut"]["scheme"] for d in anak(tapis, "data") if "scheme" in d["atribut"]}
        komponen.append({
            "jenis": nod["tag"],
            "nama": nama,
            "kebenaran": a.get("permission"),
            "dieksport": a.get("exported"),
            "jenis_servis": a.get("foregroundServiceType", 0),
            "tindakan": sorted(t for t in tindakan if t),
            "skema": sorted(skema),
        })
    kebenaran = {n["atribut"]["name"] for n in akar["anak"]
                 if n["tag"].startswith("uses-permission")}
    return {
        "pakej": pakej,
        "kod_versi": akar["atribut"].get("versionCode"),
        "nama_versi": akar["atribut"].get("versionName"),
        "min_sdk": sdk.get("minSdkVersion"),
        "sasaran_sdk": sdk.get("targetSdkVersion"),
        "label": aplikasi["atribut"].get("label"),
        "debuggable": aplikasi["atribut"].get("debuggable", False),
        "allow_backup": aplikasi["atribut"].get("allowBackup", True),
        "extract_native_libs": aplikasi["atribut"].get("extractNativeLibs"),
        "kebenaran": sorted(kebenaran),
        "komponen": sorted(komponen, key=lambda k: (k["jenis"], k["nama"])),
    }


# --- Dex ---------------------------------------------------------------------

def jenis_dex(data):
    """Semua deskriptor jenis yang dirujuk, dan peta kelas -> kelas induk."""
    if data[:4] != b"dex\n":
        raise RalatBaca("fail dex tidak sah")
    bil_teks, off_teks, bil_jenis, off_jenis = struct.unpack_from("<IIII", data, 0x38)
    bil_kelas, off_kelas = struct.unpack_from("<II", data, 0x60)

    def teks(i):
        p, = struct.unpack_from("<I", data, off_teks + 4 * i)
        while data[p] & 0x80:
            p += 1
        p += 1
        return data[p:data.index(b"\0", p)].decode("utf-8", "replace")

    jenis = [teks(i) for i in struct.unpack_from("<%dI" % bil_jenis, data, off_jenis)]
    if not jenis or bil_teks == 0:
        raise RalatBaca("dex kosong")
    induk = {}
    for i in range(bil_kelas):
        kelas, _, atas = struct.unpack_from("<III", data, off_kelas + 32 * i)
        induk[jenis[kelas]] = jenis[atas] if atas != 0xFFFFFFFF else None
    return set(jenis), induk


# --- Pustaka natif -----------------------------------------------------------

def jajaran_elf(data):
    if data[:4] != b"\x7fELF":
        raise RalatBaca("pustaka bukan ELF")
    if data[4] == 2:
        off, = struct.unpack_from("<Q", data, 0x20)
        saiz, bil = struct.unpack_from("<HH", data, 0x36)
        kedudukan, bentuk = 48, "<Q"
    else:
        off, = struct.unpack_from("<I", data, 0x1C)
        saiz, bil = struct.unpack_from("<HH", data, 0x2A)
        kedudukan, bentuk = 28, "<I"
    nilai = [struct.unpack_from(bentuk, data, off + i * saiz + kedudukan)[0]
             for i in range(bil)
             if struct.unpack_from("<I", data, off + i * saiz)[0] == 1]
    if not nilai:
        raise RalatBaca("pustaka tiada segmen LOAD")
    return min(nilai)


def _off_data_zip(fail, maklumat):
    fail.seek(maklumat.header_offset)
    kepala = fail.read(30)
    n_nama, n_tambahan = struct.unpack_from("<HH", kepala, 26)
    return maklumat.header_offset + 30 + n_nama + n_tambahan


# --- Baca dan nilai ----------------------------------------------------------

def baca_apk(laluan):
    try:
        with open(laluan, "rb") as fail, zipfile.ZipFile(fail) as z:
            manifes = ringkas_manifes(baca_axml(z.read("AndroidManifest.xml")))
            jenis, induk = set(), {}
            dex = [n for n in z.namelist() if n.startswith("classes") and n.endswith(".dex")]
            if not dex:
                raise RalatBaca("APK tiada classes.dex")
            for n in dex:
                j, i = jenis_dex(z.read(n))
                jenis |= j
                induk.update(i)
            pustaka, isi = {}, {}
            for m in z.infolist():
                if m.filename.startswith("lib/") and m.filename.endswith(".so"):
                    data = z.read(m)
                    disimpan = m.compress_type == zipfile.ZIP_STORED
                    pustaka[m.filename] = {
                        "saiz": len(data),
                        "jajaran_load": jajaran_elf(data),
                        "dimampatkan": not disimpan,
                        "jajaran_zip_ok": (not disimpan) or _off_data_zip(fail, m) % SAIZ_HALAMAN == 0,
                    }
                    if m.filename.endswith("/librustdesk.so"):
                        isi[m.filename] = data
    except (OSError, zipfile.BadZipFile, struct.error, KeyError, IndexError, ValueError) as e:
        raise RalatBaca("%s: %s" % (type(e).__name__, e)) from e
    return {"manifes": manifes, "dex": sorted(dex), "jenis": jenis, "induk": induk,
            "pustaka": pustaka, "librustdesk": isi}


def nilai(apk, profil, hos=None, kunci=None):
    """Pulangkan senarai pelanggaran (kod, butiran). Kosong bermaksud lulus."""
    m, hasil = apk["manifes"], []

    def langgar(kod, butiran):
        hasil.append((kod, butiran))

    if m["pakej"] != profil["pakej"]:
        langgar("pakej", m["pakej"])
    if not isinstance(m["sasaran_sdk"], int) or m["sasaran_sdk"] < profil["sasaran_sdk_min"]:
        langgar("sasaran-sdk", str(m["sasaran_sdk"]))
    if m["debuggable"]:
        langgar("debuggable", "true")
    if m["allow_backup"]:
        langgar("allow-backup", "true")

    dibenarkan = set(profil["kebenaran"])
    for k in m["kebenaran"]:
        if k not in dibenarkan:
            langgar("kebenaran", k)

    senarai = {(k["jenis"], k["nama"]): k for k in profil["komponen"]}
    for k in m["komponen"]:
        izin = senarai.get((k["jenis"], k["nama"]))
        if izin is None:
            langgar("komponen", "%s %s" % (k["jenis"], k["nama"]))
        else:
            if k["dieksport"] and not izin.get("dieksport"):
                langgar("komponen", "dieksport: " + k["nama"])
            if "kebenaran" in izin and k["kebenaran"] != izin["kebenaran"]:
                langgar("komponen", "kebenaran %s, sepatutnya %s: %s" % (k["kebenaran"], izin["kebenaran"], k["nama"]))
        if k["kebenaran"] in KEBENARAN_KOMPONEN_TERLARANG:
            langgar("komponen-berisiko", "%s: %s" % (KEBENARAN_KOMPONEN_TERLARANG[k["kebenaran"]], k["nama"]))
        if isinstance(k["jenis_servis"], int) and k["jenis_servis"] & JENIS_SERVIS_MEDIA_PROJECTION:
            langgar("komponen-berisiko", "rakaman skrin (MediaProjection): " + k["nama"])
        if "android.intent.action.BOOT_COMPLETED" in k["tindakan"]:
            langgar("komponen-berisiko", "bermula semasa but: " + k["nama"])
        for s in k["skema"]:
            if s not in profil.get("skema", []):
                langgar("skema", "%s:// pada %s" % (s, k["nama"]))

    for kelas, atas in sorted(apk["induk"].items()):
        if atas in DEX_TERLARANG_WARISAN:
            langgar("dex", "%s: %s mewarisi %s" % (DEX_TERLARANG_WARISAN[atas], kelas, atas))
    for j in sorted(apk["jenis"]):
        if j in DEX_TERLARANG_WARISAN:
            continue
        sebab = DEX_TERLARANG_TEPAT.get(j)
        if sebab is None:
            sebab = next((s for a, s in DEX_TERLARANG_AWALAN.items() if j.startswith(a)), None)
        if sebab:
            langgar("dex", "%s: %s" % (sebab, j))

    abi = {n.split("/")[1] for n in apk["pustaka"]}
    if abi != set(profil["abi"]):
        langgar("abi", ", ".join(sorted(abi)) or "tiada pustaka")
    for n in sorted({n.split("/")[-1] for n in apk["pustaka"]} - set(profil["pustaka"])):
        langgar("pustaka", n)
    for n, p in sorted(apk["pustaka"].items()):
        if p["jajaran_load"] < SAIZ_HALAMAN:
            langgar("16kb", "%s LOAD 0x%x" % (n, p["jajaran_load"]))
        if not p["jajaran_zip_ok"]:
            langgar("16kb", n + " tidak dijajarkan dalam zip")

    if profil["librustdesk"]:
        if not apk["librustdesk"]:
            langgar("librustdesk", "tiada")
        if not hos or not kunci:
            raise RalatBaca("profil ini memerlukan HAKIMDESK_HOS dan HAKIMDESK_KUNCI")
        for n, data in apk["librustdesk"].items():
            for dilarang in profil["teks_terlarang"]:
                if dilarang.encode() in data:
                    langgar("librustdesk", "masih mengandungi " + dilarang)
            if hos.encode() not in data:
                langgar("librustdesk", "hos pelayan kita tiada")
            if kunci.encode() not in data:
                langgar("librustdesk", "kunci awam pelayan kita tiada")
    elif apk["librustdesk"]:
        langgar("librustdesk", "tidak sepatutnya ada")
    return hasil


def _papar(apk):
    m = apk["manifes"]
    for k in ("pakej", "nama_versi", "kod_versi", "min_sdk", "sasaran_sdk", "label", "debuggable",
              "allow_backup", "extract_native_libs"):
        print("%-20s %s" % (k, m[k]))
    print("\nKebenaran (%d):" % len(m["kebenaran"]))
    for k in m["kebenaran"]:
        print("  " + k)
    print("\nKomponen (%d):" % len(m["komponen"]))
    for k in m["komponen"]:
        tambahan = []
        if k["kebenaran"]:
            tambahan.append("perlu " + k["kebenaran"])
        if k["jenis_servis"]:
            tambahan.append("jenis servis %s" % k["jenis_servis"])
        if k["dieksport"]:
            tambahan.append("dieksport")
        if k["skema"]:
            tambahan.append("skema " + ",".join(k["skema"]))
        print("  %-9s %s%s" % (k["jenis"], k["nama"], "  [" + "; ".join(tambahan) + "]" if tambahan else ""))
    print("\nDex: %s, %d jenis" % (", ".join(apk["dex"]), len(apk["jenis"])))
    print("\nPustaka (%d):" % len(apk["pustaka"]))
    for n, p in sorted(apk["pustaka"].items()):
        print("  %-48s %9d  LOAD 0x%-6x %s zip %s" % (
            n, p["saiz"], p["jajaran_load"], "mampat" if p["dimampatkan"] else "simpan",
            "ok" if p["jajaran_zip_ok"] else "TIDAK DIJAJARKAN"))


def main():
    h = argparse.ArgumentParser(description="Semak APK HakimDesk")
    h.add_argument("tindakan", choices=("lihat", "semak"))
    h.add_argument("apk")
    h.add_argument("--profil")
    a = h.parse_args()
    try:
        apk = baca_apk(a.apk)
        if a.tindakan == "lihat":
            _papar(apk)
            return 0
        if not a.profil:
            h.error("semak memerlukan --profil")
        with open(a.profil, encoding="utf-8") as f:
            profil = json.load(f)
        pelanggaran = nilai(apk, profil, os.environ.get("HAKIMDESK_HOS"),
                            os.environ.get("HAKIMDESK_KUNCI"))
    except RalatBaca as e:
        print("RALAT ALAT: %s" % e, file=sys.stderr)
        return 2
    for kod, butiran in pelanggaran:
        print("LANGGAR %-18s %s" % (kod, butiran))
    print("KEPUTUSAN: %s (%d pelanggaran)" % ("GAGAL" if pelanggaran else "LULUS", len(pelanggaran)))
    return 1 if pelanggaran else 0


if __name__ == "__main__":
    sys.exit(main())
