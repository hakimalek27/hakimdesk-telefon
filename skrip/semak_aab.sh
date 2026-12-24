#!/usr/bin/env bash
# Semak satu AAB sebelum ia dijadikan artifak: sijil, kemudian isi APK universal.
#   semak_aab.sh <fail.aab> <profil.json>
# Memerlukan: BUNDLETOOL (laluan jar), ANDROID_HOME, keytool, jarsigner, python3.
set -euo pipefail
aab=$1
profil=$2
akar=$(cd "$(dirname "$0")/.." && pwd)
kerja=$(mktemp -d)
trap 'rm -rf "$kerja"' EXIT

gagal() { echo "GAGAL: $*" >&2; exit 1; }

echo "== Sijil =="
# Output ditangkap dahulu: `grep -q` dalam paip boleh gagal rawak di bawah pipefail.
sah=$(jarsigner -verify "$aab" 2>&1) || gagal "jarsigner menolak AAB"
grep -q '^jar verified' <<< "$sah" || gagal "AAB tidak bertandatangan sah"
sijil=$(keytool -printcert -jarfile "$aab" | sed -n 's/^[[:space:]]*SHA256: //p' | sort -u)
jangkaan=$(tr -d '\r\n' < "$akar/profil/sijil-muatnaik.sha256")
[ ${#jangkaan} -eq 95 ] || gagal "cap jari dalam profil tidak lengkap"
[ "$sijil" = "$jangkaan" ] || gagal "sijil bukan kunci muat naik kita"
echo "sijil sepadan"

echo "== APK universal =="
java -jar "$BUNDLETOOL" build-apks --bundle="$aab" --output="$kerja/u.apks" --mode=universal
unzip -q -o "$kerja/u.apks" universal.apk -d "$kerja"
apk="$kerja/universal.apk"
python3 -I "$akar/skrip/semak_binaan.py" lihat "$apk" | tee "$kerja/lihat.txt"

echo "== Semakan silang kebenaran dengan aapt2 =="
aapt2=$(find "$ANDROID_HOME/build-tools" -name aapt2 | sort -V | tail -1)
[ -n "$aapt2" ] || gagal "aapt2 tidak ditemui"
"$aapt2" dump permissions "$apk" | sed -n "s/^uses-permission: name='\([^']*\)'.*/\1/p" | sort -u > "$kerja/a"
sed -n '/^Kebenaran/,/^$/s/^  //p' "$kerja/lihat.txt" | sort -u > "$kerja/b"
diff "$kerja/a" "$kerja/b" || gagal "penyemak dan aapt2 tidak sepakat"
echo "sepakat: $(wc -l < "$kerja/a") kebenaran"

echo "== Peraturan =="
python3 -I "$akar/skrip/semak_binaan.py" semak "$apk" --profil "$profil"
