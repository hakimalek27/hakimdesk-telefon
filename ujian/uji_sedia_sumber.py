#!/usr/bin/env python3
"""Ujian bagi sedia_sumber.py terhadap klon RustDesk 1.5.5 yang sebenar.

    SUMBER=<klon rustdesk 1.5.5 berserta submodul> python -I ujian/uji_sedia_sumber.py

Klon itu disalin ke folder sementara dahulu; yang asal tidak diubah.
"""
import importlib.util
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

AKAR = pathlib.Path(__file__).resolve().parent.parent
SKRIP = AKAR / "skrip" / "sedia_sumber.py"
SUMBER = os.environ.get("SUMBER", "")
HOS, KUNCI = "hos.contoh.my", "QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVphYmNkZWY="

_spec = importlib.util.spec_from_file_location("sedia_sumber", SKRIP)
ss = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ss)


class Nilai(unittest.TestCase):
    def test_hos(self):
        self.assertEqual(ss.semak_hos(HOS), HOS)
        for buruk in (None, "", "tanpa-titik", "10.0.0.1", "hos.my:21116", "https://hos.my", "HOS.MY",
                      "hos.my\n", "rs-ny.rustdesk.com", "rustdesk.com", '"); x("'):
            with self.assertRaises(ss.Gagal, msg=repr(buruk)):
                ss.semak_hos(buruk)

    def test_kunci(self):
        self.assertEqual(ss.semak_kunci(KUNCI), KUNCI)
        for buruk in (None, "", "bukan base64", KUNCI[:-1], KUNCI + "\n", "QUJD", ss.KUNCI_AWAM):
            with self.assertRaises(ss.Gagal, msg=repr(buruk)):
                ss.semak_kunci(buruk)


@unittest.skipUnless(SUMBER, "SUMBER tidak ditetapkan")
class Sumber(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(self.buang)
        self.s = self.d / "rustdesk"
        for asal, ke in ((SUMBER, self.s), (SUMBER + "/libs/hbb_common", self.s / "libs/hbb_common")):
            subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-c", "core.longpaths=true",
                            "clone", "-q", "--no-hardlinks", "file:///" + str(pathlib.Path(asal).resolve()).lstrip("/"),
                            str(ke)], check=True, capture_output=True)
            for k, v in (("core.autocrlf", "false"), ("core.eol", "lf")):
                subprocess.run(["git", "-C", str(ke), "config", k, v], check=True)

    def buang(self):
        def paksa(f, p, _):
            os.chmod(p, stat.S_IWRITE)
            f(p)
        shutil.rmtree(self.d, onerror=paksa)

    def jalan(self, hos=HOS, kunci=KUNCI):
        return subprocess.run([sys.executable, "-I", "-X", "utf8", str(SKRIP), str(self.s)],
                              env={**os.environ, "HAKIMDESK_HOS": hos, "HAKIMDESK_KUNCI": kunci},
                              capture_output=True, text=True, encoding="utf-8")

    def test_penuh(self):
        p = self.jalan()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(HOS, p.stdout + p.stderr)
        self.assertNotIn(KUNCI, p.stdout + p.stderr)
        config = (self.s / "libs/hbb_common/src/config.rs").read_text(encoding="utf-8")
        self.assertIn('RENDEZVOUS_SERVERS: &[&str] = &["%s"];' % HOS, config)
        self.assertIn('RS_PUB_KEY: &str = "%s";' % KUNCI, config)
        klien = (self.s / "src/client.rs").read_text(encoding="utf-8")
        self.assertIn("        require_id_target(peer)?;\n", klien)
        self.assertIn("                require_secured(x.0 .0.is_secured())?;\n", klien)
        app = self.s / "flutter/android/app"
        gradle = (app / "build.gradle").read_text(encoding="utf-8")
        self.assertIn('applicationId "my.wehdah.hakimdesk"', gradle)
        self.assertIn('namespace "my.wehdah.hakimdesk"', gradle)
        self.assertNotIn("XXPermissions", gradle)
        ikon = app / "src/main/res/mipmap-xxxhdpi"
        self.assertEqual((ikon / "ic_launcher.png").read_bytes(),
                         (AKAR / "ikon/res/mipmap-xxxhdpi/ic_launcher.png").read_bytes())
        self.assertFalse((ikon / "ic_stat_logo.png").exists())
        # Larian kedua pada sumber yang sudah diubah mesti ditolak.
        q = self.jalan()
        self.assertEqual(q.returncode, 1)
        self.assertIn("sudah diubah", q.stderr)

    def test_kunci_salah_tidak_mengubah_apa_apa(self):
        p = self.jalan(kunci="QUJD")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(ss.git(self.s, "status", "--porcelain", "--ignore-submodules=all"), "")

    def test_commit_lain_ditolak(self):
        subprocess.run(["git", "-C", str(self.s), "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q",
                        "--allow-empty", "-m", "x"], check=True)
        p = self.jalan()
        self.assertEqual(p.returncode, 1)
        self.assertIn("bukan yang dipin", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
