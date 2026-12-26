# HakimDesk telefon

Aplikasi Android untuk kegunaan peribadi: **mengawal** PC sendiri melalui pelayan RustDesk sendiri. Ia tidak boleh dikawal, tidak merakam skrin, dan tidak memakai servis Accessibility atau paparan bertindih.

Ia ialah versi **RustDesk 1.5.5 yang diubah suai**. Projek ini bukan produk rasmi RustDesk atau Purslane Tech Pte. Ltd. Repo ini mengandungi tampalan dan skrip sahaja; kod asal diambil daripada [rustdesk/rustdesk](https://github.com/rustdesk/rustdesk) semasa binaan:

| Sumber | Commit |
|---|---|
| `rustdesk/rustdesk`, tag `1.5.5` | `c8fcee54fa301850cbe22190e0c2dc38ba4f67bf` |
| `rustdesk/hbb_common` | `4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae` |

Lesen: AGPL-3.0, sama seperti RustDesk (`LICENSE`).

## Binaan

Semua binaan dibuat oleh `.github/workflows/bina.yml` (`workflow_dispatch`):

- **rangka:** aplikasi kosong tanpa kod RustDesk, untuk menguji tandatangan, Google Play dan pemasangan.
- **pengawal:** RustDesk 1.5.5 dengan tampalan dalam `tampalan/`. `skrip/sedia_sumber.py` mengesahkan kedua-dua commit di atas, mengenakan tampalan, menukar nama pakej dan ikon, kemudian mengisi hos dan kunci awam pelayan daripada rahsia.
- **gradle-sahaja:** sama seperti pengawal tetapi tanpa pustaka Rust, untuk menguji Kotlin, Dart dan manifes dengan cepat. Hasilnya tidak disimpan.

| Tampalan | Kesan |
|---|---|
| `hbb_common/0001` | Nama aplikasi; pelayan dan kunci terbina; "keluar sahaja" (telefon tidak boleh dikawal); akaun, buku alamat, tetapan rangkaian dan panggilan suara dimatikan |
| `rustdesk/0001` | Servis Accessibility, rakaman skrin, tetingkap terapung, permulaan semasa but dan mikrofon dibuang daripada kod dan manifes |
| `rustdesk/0002` | Notis lesen dan sumber dalam skrin Perihal; imbasan QR dibuang |
| `rustdesk/0003` | Sesi tanpa penyulitan ditolak, bukan ditanya; sambungan ke alamat IP atau pelayan lain ditolak |
| `rustdesk/0004` | Papan kekunci telefon: huruf yang ditekan dihantar mengikut kedudukan kursor dalam medan tersembunyi. Kod asal menganggap kursor sentiasa di hujung, jadi kursor yang teralih menghantar aksara terakhir (space, huruf lama atau `1`) berulang kali |

Tampalan `0003` diuji oleh `.github/workflows/uji-teras.yml`, yang turut membuktikan ujian itu gagal apabila perlindungannya dibuang. Tampalan `0004` diuji oleh `.github/workflows/uji-papan-kekunci.yml` dengan cara yang sama.

`.github/workflows/apk.yml` menukar AAB pengawal yang sudah lulus menjadi APK untuk dipasang terus. APK itu ditandatangani dengan kunci muat naik, jadi ia mesti dibuang sebelum versi Google Play dipasang.

Setiap AAB disemak oleh `skrip/semak_aab.sh` sebelum menjadi artifak. Kebenaran dan komponen yang dibenarkan disenaraikan dalam `profil/`, bersama sebabnya. Penyemak itu sendiri diuji dahulu terhadap APK rasmi, yang mesti ditolak dengan senarai pelanggaran yang tepat (`ujian/`).

```
APK_RASMI=<rustdesk-1.5.5-aarch64-signed.apk> python3 -I ujian/uji_semak_binaan.py
SUMBER=<klon rustdesk 1.5.5 berserta submodul> python3 -I ujian/uji_sedia_sumber.py
```

Rahsia GitHub Actions: `MUATNAIK_P12_B64`, `MUATNAIK_KATA_LALUAN`, `HAKIMDESK_HOS`, `HAKIMDESK_KUNCI`, `ARTIFAK_KATA_LALUAN`. Artifak dan cache yang mengandungi hos dan kunci pelayan disulitkan dengan `skrip/sulit.sh`. Tiada rahsia, hos atau kunci pelayan dalam repo ini.
