#!/usr/bin/env python3
"""news-image-20261129 -- koran harian 1024x1024, stdlib-only, deterministik.

Edisi: Minggu, 29 November 2026. Kompetisi Make Fun news-image-20261129
($100, tutup 1 Des 2026 07:00 WIB).

Pipeline (brief):
  Design Read -> resep `monocle-magazine` (garden-web-design-engineer)
  -> komposisi Mode C: `banner-grid-2x2` + `editorial-cover`
  (garden-gpt-image-2-prompts, HANYA Mode C, tanpa API)
  -> template poster-generator-layout (HANYA POLA, tanpa library)
  -> 3 varian -> HPSv3 pairwise (metodologi manusia) + veto 300px
  -> LAION HANYA tiebreaker bila kalibrasi lolos (belum lolos: tidak dipakai).

Render:
  python3 main.py                  # varian pemenang (WINNER) -> entry.png
  python3 main.py --variant A      # varian A -> out/A/entry.png
  python3 main.py --all            # A + B + C -> out/{A,B,C}/entry.png

Stdlib-only: argparse, hashlib, os, struct, sys, zlib. Tanpa PIL, tanpa
network, tanpa font eksternal, tanpa waktu acak -- render 2x sha256 identik.
"""

import argparse
import hashlib
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------------------
# Design Decisions (edisi 2026-11-29) -- ditulis SEBELUM kode, dari skill
# garden-web-design-engineer, Langkah 3.
#
# Design Read:
#   artifact: koran harian 1024x1024 (masthead + hero + grid 2x2 + footer)
#   audience: juri Make Fun news-image (akurasi, seleksi, keterbacaan 300px)
#   visual-language: monocle-magazine
#   mode: greenfield edisi baru (resep dipertahankan antar-ronde)
#   visual-variance: 3/10 (sistem visual tetap, varian hanya hierarki/spacing)
#   motion-intensity: 0 | information-density: 8/10 | asset-dependence: 0
#   brand-fidelity: tinggi -- satu resep penuh, tanpa campuran
# Resep: monocle-magazine
# Palet: kertas #F2EFE7 / tinta #1A1A1A / aksen merah #C7322E tunggal /
#   hairline #C8C2B0. Footer abu hangat #5A564C (satu-satunya warna luar inti).
# Hierarki: kicker merah -> headline -> dek -> fact strip.
# Rasio headline/body: hero 5x/2x = 2,5x (varian B); grid 3x/2x = 1,5x --
#   trade-off sadar agar headline grid muat 2 baris dalam kolom 464 px dan
#   tetap terbaca di downscale 300 px (pelajaran ronde 26 Nov).
# Radius: 0. Komposisi Mode C: banner-grid-2x2 + editorial-cover.
# Template: TEMPLATE dict + DATA edisi, anchors + relative positioning,
#   layer background -> content -> foreground.
# Font: bitmap 5x7 buatan tangan, stdlib-only, deterministik.
# ---------------------------------------------------------------------------

PAPER = (0xF2, 0xEF, 0xE7)
INK = (0x1A, 0x1A, 0x1A)
ACCENT = (0xC7, 0x32, 0x2E)
HAIRLINE = (0xC8, 0xC2, 0xB0)
FOOT = (0x5A, 0x56, 0x4C)

# ---------------------------------------------------------------------------
# Font bitmap 5x7 buatan tangan ('#' = piksel nyala, '.' = mati).
# Hanya ASCII yang dipakai entry: A-Z, 0-9, spasi, . , : ; ! ? ' - / ( ) % + & = " *
# Teks di-uppercase sebelum digambar (font tidak punya huruf kecil).
# ---------------------------------------------------------------------------

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".#...", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    "&": (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    "=": (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "*": (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
}

CHAR_W = 6  # 5 piksel glyph + 1 piksel spasi antar-huruf, dikali skala


def text_width(text, scale):
    """Lebar piksel teks pada skala tertentu (teks di-uppercase dulu)."""
    text = text.upper()
    return len(text) * CHAR_W * scale - scale if text else 0


def wrap_text(text, max_chars):
    """Bungkus teks ke baris-baris <= max_chars, pecah di spasi. Tanpa
    pemenggalan kata; kata tunggal yang lebih panjang dari batas dibiarkan
    utuh (tidak terjadi pada DATA edisi ini -- diverifikasi assert)."""
    words = text.upper().split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# DATA edisi -- 5 berita 29 November 2026 + 1 cadangan (tidak dipakai).
# Seleksi + peringatan mengikuti riset.md job ini (Riset, 30 Nov ~22:30 WIB):
#   1. Spanyol (hero): PP + Vox raih mayoritas, Sanchez mengakui kalah
#      setelah 8 tahun (Reuters, BBC). ANGKA KURSI DILARANG di gambar:
#      laporan 29 Nov (~92% terhitung) PP 134 / Vox 53 / PSOE 115,
#      hitung akhir Reuters 30 Nov PP 132 / Vox 52 / PSOE 116 -- simpang
#      siur, jadi hero TANPA angka kursi; hanya ambang mayoritas 176/350.
#   2. Hormuz: IRGC Iran KLAIM 2 tanker kena ranjau, 1 supertanker
#      2 juta barel terbakar -- klaim BELUM terverifikasi independen,
#      kapal tak bernama, CENTCOM membantah klaim terkait. Di gambar
#      WAJIB ditulis sebagai klaim ("IRAN KLAIM"), bukan fakta.
#   3. Ukraina: Zelensky (wawancara Al Jazeera TAYANG 29 Nov; direkam
#      20 Nov -- JANGAN tulis "diwawancarai 29 Nov") siap gencatan
#      senjata di garis kontak; Trump: "kemajuan". Kyiv tetap menolak
#      akui aneksasi.
#   4. Taiwan: DPP menang 10 dari 22 kursi lokal (pemungutan 28 Nov,
#      hasil + reaksi Beijing dilaporkan 29 Nov -- JANGAN tulis pemilu
#      diadakan 29 Nov); KMT 11, pertahankan Taipei.
#   5. Alaska: gempa M7,4 (revisi USGS dari 7,5), peringatan tsunami
#      Samalga Pass-Attu lalu dicabut, tak ada tsunami merusak (USGS).
#      Kedalaman TIDAK dicantumkan (sumber berbeda: 31 km vs 10 km).
#   Cadangan: Shenzhou-23 kembali ke Bumi (Xinhua via Reuters).
# Yang SENGAJA tidak dipilih: Pakistan-Saudi (kalah kuat dari Hormuz,
# satu benang konflik Teluk), Duterte/ICC (sidang dibuka 30 Nov),
# Myanmar (angka korban simpang siur), gempa LA M5,0 (lokal), Black
# Friday USD 13,1 M (bukan berita dunia berdampak).
# ---------------------------------------------------------------------------

DATA = {
    "masthead_text": "HARIAN DUNIA",
    "dateline": "MINGGU, 29 NOVEMBER 2026",
    "hero_kicker": "SPANYOL - PEMILU UMUM",
    "hero_title": "KANAN MENANG, SANCHEZ KALAH",
    "hero_dek": (
        "BLOK KANAN PP DAN VOX RAIH MAYORITAS DI PARLEMEN. SANCHEZ "
        "MENGAKUI KALAH SETELAH 8 TAHUN BERKUASA; FEIJOO SIAP MEMBENTUK "
        "PEMERINTAHAN. SANCHEZ MENELEPON FEIJOO UNTUK MEMBERI SELAMAT."
    ),
    "hero_fact": "PP + VOX RAIH MAYORITAS MUTLAK",
    "stories": [
        {
            "num": "02",
            "kicker": "HORMUZ - SELAT",
            "title": "IRAN KLAIM 2 TANKER KENA RANJAU",
            "dek": (
                "IRGC: 2 TANKER KENA RANJAU, 1 TERBAKAR. KLAIM BELUM "
                "TERVERIFIKASI."
            ),
            "fact": "2 TANKER - 2 JUTA BAREL (KLAIM IRAN)",
        },
        {
            "num": "03",
            "kicker": "UKRAINA - GENCATAN SENJATA",
            "title": "ZELENSKY TAWARKAN GENCATAN",
            "dek": (
                "KYIV SIAP BEKU DI GARIS DEPAN. TRUMP: KEMAJUAN."
            ),
            "fact": "AL JAZEERA - TAYANG 29 NOV",
        },
        {
            "num": "04",
            "kicker": "TAIWAN - PEMILU LOKAL",
            "title": "DPP GANDAKAN KEMENANGAN",
            "dek": (
                "DPP MENANG 10 DARI 22; KMT PERTAHANKAN TAIPEI."
            ),
            "fact": "DPP 10 DARI 22 - KMT 11",
        },
        {
            "num": "05",
            "kicker": "ALASKA - GEMPA",
            "title": "GEMPA 7,4 GUNCANG ALEUT",
            "dek": (
                "PERINGATAN TSUNAMI DICABUT. TAK ADA TSUNAMI MERUSAK."
            ),
            "fact": "M 7,4 - PERINGATAN TSUNAMI DICABUT",
        },
    ],
    "footer": "SUMBER: REUTERS - BBC - AL JAZEERA - USGS - 29 NOVEMBER 2026",
}

# ---------------------------------------------------------------------------
# TEMPLATE -- skema poster-generator-layout (pola saja, dict Python).
# Layer dirender bawah-ke-atas: background -> content -> foreground.
# Anchors + relative positioning: elemen grid diposisikan relatif ke anchor
# grid_top / kolom, bukan hardcode absolut per baris.
# ---------------------------------------------------------------------------

TEMPLATE = {
    "schema": "1.0",
    "settings": {"width": 1024, "height": 1024, "background_color": PAPER},
    "anchors": {
        "frame": (16, 16),
        "masthead_top": (32, 40),
        "hero_top": (32, 164),
        "grid_top": (32, 490),
        "footer_top": (32, 950),
    },
    "layers": ["background", "content", "foreground"],
    "groups": {
        "headers": ["masthead", "dateline", "masthead_rule"],
        "hero": ["hero_kicker", "hero_headline", "hero_dek", "hero_fact"],
        "grid": ["story_1", "story_2", "story_3", "story_4"],
        "footer": ["footer_rule", "footer_text"],
    },
}

# Varian: resep + template SAMA, varian = hierarki/spacing saja.
VARIANTS = {
    "A": {
        "hero_scale": 4, "grid_scale": 3, "hero_strip": False,
        "hero_dek_lines": 3, "grid_dek_lines": 2,
        "label": "hero seimbang, grid lapang, tanpa strip fakta",
    },
    "B": {
        "hero_scale": 5, "grid_scale": 3, "hero_strip": True,
        "hero_dek_lines": 3, "grid_dek_lines": 2,
        "label": "hero dominan 5x + strip fakta merah",
    },
    "C": {
        "hero_scale": 4, "grid_scale": 2, "hero_strip": False,
        "hero_dek_lines": 3, "grid_dek_lines": 2,
        "label": "hero tenang, grid kecil 2x, dek pendek",
    },
}

# Varian pemenang (diisi hasil pairwise; default B = kandidat terkuat).
WINNER = "B"

GRID_COL_X = (32, 528)
GRID_COL_W = 464
GRID_ROW_Y = (490, 706)
GRID_ROW_H = 216
HERO_X = 32
HERO_W = 960


class Canvas:
    """Kanvas RGB 1024x1024 + primitif gambar + teks bitmap."""

    def __init__(self):
        self.pix = bytearray(PAPER * (W * H))

    def _check(self, x, y):
        assert 0 <= x < W and 0 <= y < H, "gambar keluar kanvas: (%d, %d)" % (x, y)

    def set_pixel(self, x, y, color):
        self._check(x, y)
        i = (y * W + x) * 3
        self.pix[i:i + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        assert w > 0 and h > 0, "fill_rect ukuran nol"
        assert 0 <= x and 0 <= y and x + w <= W and y + h <= H, (
            "fill_rect keluar kanvas: (%d, %d, %d, %d)" % (x, y, w, h))
        for yy in range(y, y + h):
            base = (yy * W + x) * 3
            self.pix[base:base + w * 3] = bytes(color) * w

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def rect_outline(self, x, y, w, h, color, thick=2):
        self.fill_rect(x, y, w, thick, color)
        self.fill_rect(x, y + h - thick, w, thick, color)
        self.fill_rect(x, y, thick, h, color)
        self.fill_rect(x + w - thick, y, thick, h, color)

    def text(self, x, y, s, scale, color):
        """Gambar teks (di-uppercase) di (x, y), skala `scale`.
        Mengembalikan lebar piksel. Overflow = assert (gagal keras)."""
        s = s.upper()
        for ch in s:
            assert ch in FONT, "glyph tidak ada: %r" % ch
        assert x >= 0 and y >= 0, "text keluar kanvas (negatif)"
        assert x + text_width(s, scale) <= W, "text overflow kanan: %r" % s
        assert y + 7 * scale <= H, "text overflow bawah: %r" % s
        cx = x
        for ch in s:
            glyph = FONT[ch]
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "#":
                        self.fill_rect(
                            cx + col * scale, y + row * scale,
                            scale, scale, color)
            cx += CHAR_W * scale
        return text_width(s, scale)

    def text_centered(self, y, s, scale, color, cx0=0, cx1=W):
        w = text_width(s, scale)
        x = cx0 + (cx1 - cx0 - w) // 2
        return self.text(x, y, s, scale, color)

    def to_png(self):
        raw = bytearray()
        stride = W * 3
        for y in range(H):
            raw.append(0)  # filter None
            raw += self.pix[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b"")
        )


def below(y, height, gap):
    """Helper relative positioning ala snapping Canva."""
    return y + height + gap


def render(variant):
    """Render satu varian -> Canvas. Semua --${var}-- wajib terisi:
    DATA diakses langsung; KeyError = gagal keras, bukan string kosong."""
    assert variant in VARIANTS, "varian tidak dikenal: %s" % variant
    cfg = VARIANTS[variant]
    cv = Canvas()

    # -- layer background: kertas + frame luar -------------------------------
    cv.rect_outline(16, 16, W - 32, H - 32, INK, 2)

    # -- layer content: headers ----------------------------------------------
    cv.text_centered(40, DATA["masthead_text"], 6, INK)
    cv.hline(32, 118, 960, ACCENT, 3)
    # Dateline skala 3 (bukan 2): kriteria juri #1 -- tanggal edisi HARUS
    # terbaca di downscale 300 px; skala 2 (14 px) terlalu kecil di sana.
    cv.text_centered(130, DATA["dateline"], 3, ACCENT)

    # -- layer content: hero ---------------------------------------------------
    hero_y = TEMPLATE["anchors"]["hero_top"][1]  # 164
    cv.text(HERO_X, hero_y, DATA["hero_kicker"], 2, ACCENT)
    head_y = below(hero_y, 7 * 2, 18)  # 196
    head_scale = cfg["hero_scale"]
    head_lines = wrap_text(DATA["hero_title"], HERO_W // (CHAR_W * head_scale))
    assert len(head_lines) <= 2, "headline hero > 2 baris: %r" % head_lines
    y = head_y
    for line in head_lines:
        cv.text(HERO_X, y, line, head_scale, INK)
        y += 7 * head_scale + 6
    dek_y = y + 12
    dek_lines = wrap_text(DATA["hero_dek"], HERO_W // (CHAR_W * 2))
    for line in dek_lines[:cfg["hero_dek_lines"]]:
        cv.text(HERO_X, dek_y, line, 2, INK)
        dek_y += 7 * 2 + 4
    if cfg["hero_strip"]:
        # Strip diturunkan ke y=380 (dari 340): dek hero kini 3 baris
        # (berakhir ~299), jadi strip duduk di tengah sisa zona hero --
        # jarak dek->strip ~80 px, strip->divider ~46 px, seimbang.
        strip_y = 380
        cv.fill_rect(HERO_X, strip_y, HERO_W, 44, ACCENT)
        cv.text_centered(strip_y + 14, DATA["hero_fact"], 2, PAPER,
                         HERO_X, HERO_X + HERO_W)

    # -- divider hero/grid (y=470, dari 520): zona hero dipadatkan karena
    # dek hero 3 baris + strip; ruang dialihkan ke grid agar panel tidak
    # terjepit dan lubang kosong di tengah halaman mengecil. -------------
    cv.hline(32, 470, 960, HAIRLINE, 1)

    # -- layer content: grid 2x2 -------------------------------------------------
    for idx, story in enumerate(DATA["stories"]):
        col = idx % 2
        row = idx // 2
        x = GRID_COL_X[col]
        gy = GRID_ROW_Y[row]
        # kicker bernomor ala Monocle ("Feature 04"): nomor + kicker merah
        cv.text(x, gy, story["num"] + "  " + story["kicker"], 2, ACCENT)
        grid_scale = cfg["grid_scale"]
        t_lines = wrap_text(
            story["title"], GRID_COL_W // (CHAR_W * grid_scale))
        assert len(t_lines) <= 2, "headline grid > 2 baris: %r" % t_lines
        ty = below(gy, 7 * 2, 12)
        for line in t_lines:
            cv.text(x, ty, line, grid_scale, INK)
            ty += 7 * grid_scale + 5
        d_lines = wrap_text(story["dek"], GRID_COL_W // (CHAR_W * 2))
        dy = ty + 8
        for line in d_lines[:cfg["grid_dek_lines"]]:
            cv.text(x, dy, line, 2, INK)
            dy += 7 * 2 + 4
        # Fact strip per panel (skala 2, merah) -- posisi TETAP relatif ke
        # panel (gy + 168), bukan menempel dek: dek kini 2 baris (riset:
        # tiap panel maks 2 baris headline + dek pendek agar lolos 300px),
        # jadi fact dijabarkan di dasar panel sebagai jangkar angka.
        cv.text(x, gy + 168, story["fact"], 2, ACCENT)

    # divider vertikal antar-kolom + horizontal antar-baris grid
    cv.vline(512, GRID_ROW_Y[0], GRID_ROW_H * 2, HAIRLINE, 1)
    cv.hline(32, 696, 960, HAIRLINE, 1)

    # -- layer foreground: footer -------------------------------------------------
    cv.hline(32, 950, 960, HAIRLINE, 1)
    cv.text_centered(958, DATA["footer"], 1, FOOT)

    return cv


def write_png(path, png_bytes):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png_bytes)


def render_variant(variant, out_path):
    cv = render(variant)
    png = cv.to_png()
    write_png(out_path, png)
    digest = hashlib.sha256(png).hexdigest()
    print("%s -> %s  sha256=%s  %d byte  %dx%d"
          % (variant, out_path, digest, len(png), W, H))
    return digest


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Render koran harian news-image-20261129 (1024x1024).")
    ap.add_argument("--variant", choices=["A", "B", "C"], default=None,
                    help="varian yang dirender (default: pemenang WINNER)")
    ap.add_argument("--out", default=None,
                    help="path output PNG (default: out/<varian>/entry.png)")
    ap.add_argument("--all", action="store_true",
                    help="render ketiga varian ke out/{A,B,C}/entry.png")
    args = ap.parse_args(argv)

    here = os.path.dirname(os.path.abspath(__file__))
    if args.all:
        for v in ("A", "B", "C"):
            render_variant(v, os.path.join(here, "out", v, "entry.png"))
        return 0
    variant = args.variant or WINNER
    out = args.out or os.path.join(here, "out", variant, "entry.png")
    if args.variant is None and args.out is None:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or here
        out = os.path.join(out_dir, "entry.png")
    render_variant(variant, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
