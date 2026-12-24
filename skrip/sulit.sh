#!/usr/bin/env bash
# Repo ini awam, jadi artifak dan cache Actions boleh dibaca orang lain. Fail yang
# mengandungi hos dan kunci pelayan disulitkan sebelum disimpan.
#   sulit.sh kunci <fail> <fail.enc>     sulit.sh buka <fail.enc> <fail>
# Kata laluan dibaca daripada ARTIFAK_KATA_LALUAN.
set -euo pipefail
[ -n "${ARTIFAK_KATA_LALUAN:-}" ] || { echo "ARTIFAK_KATA_LALUAN belum ditetapkan" >&2; exit 1; }
hujah=(-aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -pass env:ARTIFAK_KATA_LALUAN)
case "$1" in
  kunci) openssl enc -salt "${hujah[@]}" -in "$2" -out "$3" ;;
  buka) openssl enc -d "${hujah[@]}" -in "$2" -out "$3" ;;
  *) echo "guna: sulit.sh kunci|buka <masuk> <keluar>" >&2; exit 2 ;;
esac
