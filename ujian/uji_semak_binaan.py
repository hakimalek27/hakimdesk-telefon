#!/usr/bin/env python3
"""Ujian bagi semak_binaan.py.

Ujian merah: APK rasmi RustDesk 1.5.5 mesti ditolak dengan senarai pelanggaran
yang TEPAT, supaya ralat alat atau semakan yang tidak lagi melihat apa-apa tidak
boleh lulus secara senyap.

    APK_RASMI=<laluan rustdesk-1.5.5-aarch64-signed.apk> python -I ujian/uji_semak_binaan.py
"""
import copy
import hashlib
import importlib.util
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest

AKAR = pathlib.Path(__file__).resolve().parent.parent
SKRIP = AKAR / "skrip" / "semak_binaan.py"
APK_RASMI = os.environ.get("APK_RASMI", "")
SHA_RASMI = "44070174170b24618cb8539355173fa2e5bb158835a408a751ac52c58baea67f"
HOS, KUNCI = "hos.contoh.my", "QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY="

_spec = importlib.util.spec_from_file_location("semak_binaan", SKRIP)
sb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sb)


def profil(nama):
    return json.loads((AKAR / "profil" / (nama + ".json")).read_text(encoding="utf-8"))


# Setiap baris di sini ialah sesuatu yang MESTI hilang daripada binaan kita.
JANGKAAN_RASMI = {
    ("pakej", "com.carriez.flutter_hbb"),
    ("allow-backup", "true"),
    ("skema", "rustdesk:// pada com.carriez.flutter_hbb.MainActivity"),
    ("kebenaran", "android.permission.CAMERA"),
    ("kebenaran", "android.permission.FOREGROUND_SERVICE"),
    ("kebenaran", "android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION"),
    ("kebenaran", "android.permission.FOREGROUND_SERVICE_MICROPHONE"),
    ("kebenaran", "android.permission.FOREGROUND_SERVICE_SPECIAL_USE"),
    ("kebenaran", "android.permission.POST_NOTIFICATIONS"),
    ("kebenaran", "android.permission.RECEIVE_BOOT_COMPLETED"),
    ("kebenaran", "android.permission.RECORD_AUDIO"),
    ("kebenaran", "android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS"),
    ("kebenaran", "android.permission.SYSTEM_ALERT_WINDOW"),
    ("kebenaran", "com.carriez.flutter_hbb.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"),
    ("komponen", "activity com.carriez.flutter_hbb.MainActivity"),
    ("komponen", "activity com.carriez.flutter_hbb.PermissionRequestTransparentActivity"),
    ("komponen", "activity com.journeyapps.barcodescanner.CaptureActivity"),
    ("komponen", "provider io.flutter.plugins.imagepicker.ImagePickerFileProvider"),
    ("komponen", "receiver com.carriez.flutter_hbb.BootReceiver"),
    ("komponen", "service com.carriez.flutter_hbb.FloatingWindowService"),
    ("komponen", "service com.carriez.flutter_hbb.InputService"),
    ("komponen", "service com.carriez.flutter_hbb.MainService"),
    ("komponen", "service com.google.android.gms.metadata.ModuleDependencies"),
    ("komponen-berisiko", "bermula semasa but: com.carriez.flutter_hbb.BootReceiver"),
    ("komponen-berisiko", "rakaman skrin (MediaProjection): com.carriez.flutter_hbb.MainService"),
    ("komponen-berisiko", "servis Accessibility: com.carriez.flutter_hbb.InputService"),
    ("dex", "VPN: Landroid/net/VpnService;"),
    ("dex", "rakaman skrin (MediaProjection): Landroid/media/projection/MediaProjection$Callback;"),
    ("dex", "rakaman skrin (MediaProjection): Landroid/media/projection/MediaProjection;"),
    ("dex", "rakaman skrin (MediaProjection): Landroid/media/projection/MediaProjectionConfig;"),
    ("dex", "rakaman skrin (MediaProjection): Landroid/media/projection/MediaProjectionManager;"),
    ("dex", "servis Accessibility: Landroid/accessibilityservice/AccessibilityService;"),
    ("librustdesk", "masih mengandungi rs-ny.rustdesk.com"),
    ("librustdesk", "masih mengandungi OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw="),
    ("librustdesk", "hos pelayan kita tiada"),
    ("librustdesk", "kunci awam pelayan kita tiada"),
}


@unittest.skipUnless(APK_RASMI, "APK_RASMI tidak ditetapkan")
class ApkRasmi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = pathlib.Path(APK_RASMI).read_bytes()
        assert hashlib.sha256(data).hexdigest() == SHA_RASMI, "APK_RASMI bukan APK rasmi 1.5.5"
        cls.apk = sb.baca_apk(APK_RASMI)

    def test_ditolak_dengan_senarai_tepat(self):
        hasil = sb.nilai(self.apk, profil("pengawal"), HOS, KUNCI)
        self.assertEqual(set(hasil), JANGKAAN_RASMI)
        self.assertEqual(len(hasil), len(JANGKAAN_RASMI))

    def test_kelas_accessibility_dikenali_walaupun_nama_kelas_lain(self):
        warisan = [k for k, v in self.apk["induk"].items()
                   if v == "Landroid/accessibilityservice/AccessibilityService;"]
        self.assertEqual(warisan, ["Lcom/carriez/flutter_hbb/InputService;"])

    def test_baris_arahan_keluar_1(self):
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SKRIP), "semak", APK_RASMI,
                            "--profil", str(AKAR / "profil" / "pengawal.json")],
                           env={**os.environ, "HAKIMDESK_HOS": HOS, "HAKIMDESK_KUNCI": KUNCI},
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("KEPUTUSAN: GAGAL (%d pelanggaran)" % len(JANGKAAN_RASMI), p.stdout)
        self.assertNotIn(HOS, p.stdout + p.stderr)
        self.assertNotIn(KUNCI, p.stdout + p.stderr)


def bersih(nama="pengawal"):
    """APK rekaan yang mematuhi profil sepenuhnya."""
    pr = profil(nama)
    so = {"saiz": 1, "jajaran_load": 0x4000, "dimampatkan": True, "jajaran_zip_ok": True}
    apk = {
        "manifes": {
            "pakej": pr["pakej"], "kod_versi": 1, "nama_versi": "1", "min_sdk": 22, "sasaran_sdk": 36,
            "label": "HakimDesk", "debuggable": False, "allow_backup": False, "extract_native_libs": True,
            "kebenaran": list(pr["kebenaran"]),
            "komponen": [{"jenis": k["jenis"], "nama": k["nama"], "kebenaran": k.get("kebenaran"),
                          "dieksport": k.get("dieksport", False), "jenis_servis": 0, "tindakan": [], "skema": []} for k in pr["komponen"]],
        },
        "dex": ["classes.dex"],
        "jenis": {"Landroid/app/Activity;", "Landroid/accessibilityservice/AccessibilityServiceInfo;"},
        "induk": {},
        "pustaka": {"lib/arm64-v8a/libflutter.so": dict(so)},
        "librustdesk": {},
    }
    if pr["librustdesk"]:
        apk["pustaka"]["lib/arm64-v8a/librustdesk.so"] = dict(so)
        apk["librustdesk"]["lib/arm64-v8a/librustdesk.so"] = ("x" + HOS + KUNCI + "x").encode()
    return apk


class Peraturan(unittest.TestCase):
    def semak(self, ubah, jangkaan, nama="pengawal"):
        apk = copy.deepcopy(bersih(nama))
        ubah(apk)
        self.assertEqual(sb.nilai(apk, profil(nama), HOS, KUNCI), jangkaan)

    def test_yang_bersih_lulus(self):
        self.semak(lambda a: None, [])
        self.semak(lambda a: None, [], "rangka")

    def test_pakej(self):
        self.semak(lambda a: a["manifes"].update(pakej="com.lain"), [("pakej", "com.lain")])

    def test_sasaran_sdk(self):
        self.semak(lambda a: a["manifes"].update(sasaran_sdk=35), [("sasaran-sdk", "35")])
        self.semak(lambda a: a["manifes"].update(sasaran_sdk=None), [("sasaran-sdk", "None")])

    def test_debuggable_dan_sandaran(self):
        self.semak(lambda a: a["manifes"].update(debuggable=True), [("debuggable", "true")])
        self.semak(lambda a: a["manifes"].update(allow_backup=True), [("allow-backup", "true")])

    def test_kebenaran_baharu(self):
        self.semak(lambda a: a["manifes"]["kebenaran"].append("android.permission.CAMERA"),
                   [("kebenaran", "android.permission.CAMERA")])

    def test_komponen_plugin_baharu(self):
        k = {"jenis": "service", "nama": "com.plugin.Baharu", "kebenaran": None, "dieksport": False,
             "jenis_servis": 0, "tindakan": [], "skema": []}
        self.semak(lambda a: a["manifes"]["komponen"].append(k), [("komponen", "service com.plugin.Baharu")])

    def test_risiko_pada_komponen_yang_dibenarkan(self):
        # Nama dalam senarai putih tidak melindungi komponen yang berubah sifat.
        def ubah(a):
            a["manifes"]["komponen"][0].update(kebenaran="android.permission.BIND_ACCESSIBILITY_SERVICE",
                                              jenis_servis=0x20,
                                              tindakan=["android.intent.action.BOOT_COMPLETED"],
                                              skema=["rustdesk"])
        nama = "my.wehdah.hakimdesk.MainActivity"
        self.semak(ubah, [("komponen-berisiko", "servis Accessibility: " + nama),
                          ("komponen-berisiko", "rakaman skrin (MediaProjection): " + nama),
                          ("komponen-berisiko", "bermula semasa but: " + nama),
                          ("skema", "rustdesk:// pada " + nama)])

    def test_dex(self):
        self.semak(lambda a: a["jenis"].add("Landroid/net/VpnService;"),
                   [("dex", "VPN: Landroid/net/VpnService;")])
        self.semak(lambda a: a["jenis"].add("Landroid/media/projection/MediaProjection;"),
                   [("dex", "rakaman skrin (MediaProjection): Landroid/media/projection/MediaProjection;")])

    def test_papan_kekunci_hanya_jika_diwarisi(self):
        # androidx.window (dibawa oleh Flutter) memakai `is InputMethodService`.
        ime = "Landroid/inputmethodservice/InputMethodService;"
        self.semak(lambda a: a["jenis"].add(ime), [])

        def waris(a):
            a["jenis"].add(ime)
            a["induk"]["La/b;"] = ime
        self.semak(waris, [("dex", "papan kekunci: La/b; mewarisi " + ime)])
        self.semak(lambda a: a["jenis"].add("Landroid/inputmethodservice/KeyboardView;"),
                   [("dex", "papan kekunci: Landroid/inputmethodservice/KeyboardView;")])

    def test_komponen_dieksport_dan_perlindungannya(self):
        def cari(a, hujung):
            return next(k for k in a["manifes"]["komponen"] if k["nama"].endswith(hujung))
        nama = "androidx.profileinstaller.ProfileInstallReceiver"
        self.semak(lambda a: cari(a, "ProfileInstallReceiver").update(kebenaran=None),
                   [("komponen", "kebenaran None, sepatutnya android.permission.DUMP: " + nama)])
        web = "io.flutter.plugins.urllauncher.WebViewActivity"
        self.semak(lambda a: cari(a, "WebViewActivity").update(dieksport=True),
                   [("komponen", "dieksport: " + web)])

    def test_pustaka_tidak_dikenali(self):
        def ubah(a):
            a["pustaka"]["lib/arm64-v8a/liblibrustdesk.so"] = dict(a["pustaka"]["lib/arm64-v8a/libflutter.so"])
        self.semak(ubah, [("pustaka", "liblibrustdesk.so")], "rangka")

    def test_16kb(self):
        n = "lib/arm64-v8a/libflutter.so"
        self.semak(lambda a: a["pustaka"][n].update(jajaran_load=0x1000), [("16kb", n + " LOAD 0x1000")])
        self.semak(lambda a: a["pustaka"][n].update(jajaran_zip_ok=False),
                   [("16kb", n + " tidak dijajarkan dalam zip")])

    def test_abi_tambahan(self):
        def ubah(a):
            a["pustaka"]["lib/x86_64/libflutter.so"] = dict(a["pustaka"]["lib/arm64-v8a/libflutter.so"])
        self.semak(ubah, [("abi", "arm64-v8a, x86_64")])

    def test_librustdesk(self):
        n = "lib/arm64-v8a/librustdesk.so"

        def isi(teks):
            return lambda a: a["librustdesk"].update({n: teks.encode()})
        self.semak(isi(KUNCI), [("librustdesk", "hos pelayan kita tiada")])
        self.semak(isi(HOS), [("librustdesk", "kunci awam pelayan kita tiada")])
        self.semak(isi(HOS + KUNCI + "rs-ny.rustdesk.com"),
                   [("librustdesk", "masih mengandungi rs-ny.rustdesk.com")])
        self.semak(isi(HOS + KUNCI + "@@HAKIMDESK_HOS@@"),
                   [("librustdesk", "masih mengandungi @@HAKIMDESK_HOS@@")])
        self.semak(lambda a: a["librustdesk"].clear(), [("librustdesk", "tiada")])
        self.semak(lambda a: a["librustdesk"].update({n: b""}), [("librustdesk", "tidak sepatutnya ada")], "rangka")

    def test_hos_wajib(self):
        with self.assertRaises(sb.RalatBaca):
            sb.nilai(bersih(), profil("pengawal"), None, KUNCI)
        with self.assertRaises(sb.RalatBaca):
            sb.nilai(bersih(), profil("pengawal"), HOS, "")

    def test_setiap_komponen_ada_sebab(self):
        for nama in ("pengawal", "rangka"):
            for k in profil(nama)["komponen"]:
                self.assertTrue(k["sebab"].strip(), k["nama"])


class Bacaan(unittest.TestCase):
    def test_semua_bentuk_uses_permission(self):
        def nod(tag, nama=None, anak=()):
            return {"tag": tag, "atribut": {"name": nama} if nama else {}, "anak": list(anak)}
        akar = nod("manifest", None, [nod("application"), nod("uses-permission", "a"),
                                      nod("uses-permission-sdk-23", "b"), nod("uses-permission-sdk-m", "c")])
        akar["atribut"]["package"] = "p"
        self.assertEqual(sb.ringkas_manifes(akar)["kebenaran"], ["a", "b", "c"])

    def test_jajaran_elf_mengambil_yang_terkecil(self):
        def ph(jenis, jajaran):
            return struct.pack("<IIQQQQQQ", jenis, 0, 0, 0, 0, 0, 0, jajaran)
        kepala = bytearray(64)
        kepala[:5] = b"\x7fELF\x02"
        struct.pack_into("<Q", kepala, 0x20, 64)
        struct.pack_into("<HH", kepala, 0x36, 56, 3)
        data = bytes(kepala) + ph(1, 0x10000) + ph(2, 0x8) + ph(1, 0x1000)
        self.assertEqual(sb.jajaran_elf(data), 0x1000)

    def test_fail_rosak_ialah_ralat_alat(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "rosak.apk"
            p.write_bytes(b"bukan zip")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SKRIP), "semak", str(p),
                                "--profil", str(AKAR / "profil" / "rangka.json")],
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 2)
        self.assertIn("RALAT ALAT", r.stderr)


if __name__ == "__main__":
    if os.environ.get("CI") and not APK_RASMI:
        sys.exit("APK_RASMI wajib dalam CI: tanpanya ujian merah dilangkau")
    unittest.main(verbosity=2)
