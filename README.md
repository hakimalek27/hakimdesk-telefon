# HakimDesk telefon

Aplikasi Android untuk kegunaan peribadi: **mengawal** PC sendiri melalui pelayan RustDesk sendiri. Ia tidak boleh dikawal, tidak merakam skrin, dan tidak memakai servis Accessibility atau paparan bertindih.

Ia ialah versi **RustDesk 1.5.5 yang diubah suai**. Projek ini tidak bergabung dengan RustDesk atau Purslane Ltd. Repo ini mengandungi tampalan dan skrip sahaja; kod asal diambil daripada [rustdesk/rustdesk](https://github.com/rustdesk/rustdesk) semasa binaan:

| Sumber | Commit |
|---|---|
| `rustdesk/rustdesk`, tag `1.5.5` | `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf` |
| `rustdesk/hbb_common` | `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae` |

Lesen: AGPL-3.0, sama seperti RustDesk (`LICENSE`).

## Binaan

Semua binaan dibuat oleh `.github/workflows/bina.yml` (`workflow_dispatch`):

- **rangka:** aplikasi kosong tanpa kod RustDesk, untuk menguji tandatangan, Google Play dan pemasangan.
- **pengawal:** belum ditambah.

Setiap AAB disemak oleh `skrip/semak_aab.sh` sebelum menjadi artifak. Kebenaran dan komponen yang dibenarkan disenaraikan dalam `profil/`, bersama sebabnya. Penyemak itu sendiri diuji dahulu terhadap APK rasmi, yang mesti ditolak dengan senarai pelanggaran yang tepat (`ujian/`).

```
APK_RASMI=<rustdesk-1.5.5-aarch64-signed.apk> python3 -I ujian/uji_semak_binaan.py
```

Rahsia GitHub Actions: `MUATNAIK_P12_B64`, `MUATNAIK_KATA_LALUAN`. Tiada rahsia, hos atau kunci pelayan dalam repo ini.
