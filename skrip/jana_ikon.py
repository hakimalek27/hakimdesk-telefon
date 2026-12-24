#!/usr/bin/env python3
"""Jana ikon sementara HakimDesk (monitor dan penunjuk). Bukan logo RustDesk.

    python skrip/jana_ikon.py      (memerlukan Pillow; hasilnya dijejak dalam git)
"""
import pathlib
from PIL import Image, ImageDraw

AKAR = pathlib.Path(__file__).resolve().parent.parent / "ikon"
LATAR, PUTIH, AKSEN = (15, 61, 94, 255), (255, 255, 255, 255), (255, 183, 77, 255)
KETUMPATAN = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
BESAR = 1080


def gambar(skala):
    """Lukisan di tengah kanvas BESAR; `skala` ialah lebar monitor berbanding kanvas."""
    im = Image.new("RGBA", (BESAR, BESAR), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    l = BESAR * skala
    t = l * 0.66
    x, y = (BESAR - l) / 2, (BESAR - t * 1.28) / 2
    g = l * 0.075
    d.rounded_rectangle((x, y, x + l, y + t), radius=l * 0.09, outline=PUTIH, width=round(g))
    d.rectangle((BESAR / 2 - l * 0.07, y + t, BESAR / 2 + l * 0.07, y + t * 1.18), fill=PUTIH)
    d.rounded_rectangle((BESAR / 2 - l * 0.24, y + t * 1.16, BESAR / 2 + l * 0.24, y + t * 1.28),
                        radius=l * 0.03, fill=PUTIH)
    s, px, py = l * 0.42, x + l * 0.37, y + t * 0.2
    titik = [(0, 0), (0, 0.92), (0.23, 0.71), (0.38, 1.04), (0.53, 0.97), (0.38, 0.65), (0.68, 0.63)]
    d.polygon([(px + a * s, py + b * s) for a, b in titik], fill=AKSEN)
    return im


def simpan(im, saiz, laluan):
    laluan.parent.mkdir(parents=True, exist_ok=True)
    im.resize((saiz, saiz), Image.LANCZOS).save(laluan, optimize=True)


def main():
    depan = gambar(0.44)  # zon selamat ikon adaptif ialah 66/108
    isi = gambar(0.62)
    segi, bulat = (Image.new("RGBA", (BESAR, BESAR), (0, 0, 0, 0)) for _ in range(2))
    ImageDraw.Draw(segi).rounded_rectangle((0, 0, BESAR - 1, BESAR - 1), radius=BESAR * 0.2, fill=LATAR)
    ImageDraw.Draw(bulat).ellipse((0, 0, BESAR - 1, BESAR - 1), fill=LATAR)
    segi.alpha_composite(isi)
    bulat.alpha_composite(gambar(0.54))
    for nama, k in KETUMPATAN.items():
        d = AKAR / "res" / ("mipmap-" + nama)
        simpan(segi, round(48 * k), d / "ic_launcher.png")
        simpan(bulat, round(48 * k), d / "ic_launcher_round.png")
        simpan(depan, round(108 * k), d / "ic_launcher_foreground.png")
    penuh = Image.new("RGBA", (BESAR, BESAR), LATAR)
    penuh.alpha_composite(isi)
    simpan(penuh.convert("RGB"), 512, AKAR / "play-512.png")


if __name__ == "__main__":
    main()
