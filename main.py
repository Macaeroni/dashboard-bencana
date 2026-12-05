"""
Dashboard Pemantauan Bencana — Kabupaten Bogor
================================================
Prototipe dashboard interaktif berbasis Streamlit, cakupan Kabupaten
Bogor (40 kecamatan), dengan data meteorologi per kecamatan yang
ditampilkan langsung di titik kejadian pada peta (hover), disertai
interpretasi per kecamatan, indeks risiko, dan indikator meteorologi.

Cara menjalankan:
    pip install streamlit pandas numpy plotly
    streamlit run main.py

HALAMAN
-------
    Home              : latar belakang, tujuan, fitur, cara pakai, sumber data
                        & metode, FAQ, batasan, tentang penyusun
                        (lihat halaman_home()).
    Dashboard Utama   : KPI, peta sebaran (hover: bencana, tanggal, kecamatan, meteo),
                        interpretasi, tren, indikator meteorologi, dst.
    Peta Interaktif   : peta choropleth per kecamatan gaya BNPB (butuh geo/kecamatan_kab_bogor.geojson)
                        dengan panel jumlah kejadian per jenis, dampak korban, dan kerusakan.
    Peta Analisis 2026: peta hasil analisis multi-bencana per bulan (Januari-Agustus).

FORMAT CSV YANG DIDUKUNG (DATA KEJADIAN BENCANA)
--------------------------------------------------
Sama seperti data meteorologi, data kejadian bencana bisa diunggah
sebagai SATU FILE, BEBERAPA FILE CSV sekaligus (mis. satu file per
bulan), ATAU SATU FOLDER berisi banyak CSV. Semua file yang formatnya
dikenali digabung; file yang tidak dikenali dilewati dengan pesan di
sidebar. `keparahan` dihitung dengan skala gabungan seluruh file
(bukan per file), supaya angkanya konsisten antar-bulan.

1. Format asli laporan BPBD Kabupaten Bogor (terdeteksi otomatis),
   dengan ciri: ada baris judul di atas, lalu header berisi kolom
   seperti KECAMATAN, TANGGAL KEJADIAN, LONGITUDE, LATITUDE, dan 8
   kolom jenis bencana terpisah (BANJIR, TANAH LONGSOR, KARHUTLA,
   ANGIN KENCANG, KEKERINGAN, GERAKAN TANAH, GEMPABUMI, NON ALAM)
   bernilai 1/kosong, plus kolom dampak (korban, rumah rusak, dst).
   Dashboard otomatis:
     - mendeteksi baris header (melewati baris judul bila ada)
     - mengubah 8 kolom jenis bencana jadi satu kolom `jenis_bencana`
     - mem-parse kolom LONGITUDE/LATITUDE yang formatnya bercampur
       (derajat-menit-detik, desimal, dengan/tanpa simbol N/S/E/W,
       dengan/tanpa tanda kutip) menjadi koordinat desimal
     - kalau koordinat kosong/tidak terbaca, otomatis diisi dari titik
       tengah kecamatan (lihat isi_koordinat_otomatis())
     - menghitung `keparahan` (indeks 1-5) dan `rumah_terdampak` dari
       kolom korban jiwa & rumah rusak/terancam/terendam
2. Format sederhana (skema lama): tanggal, jenis_bencana, kecamatan,
   [lat, lon opsional], [meninggal, mengungsi, rumah_terdampak,
   keparahan, status opsional].
Jika CSV yang diunggah tidak cocok dengan kedua format di atas, atau
tidak ada file yang diunggah, dashboard memakai DATA SIMULASI.

DATA METEOROLOGI (BISA LEBIH DARI SATU FILE, ATAU SATU FOLDER)
----------------------------------------------------------------
Bisa diunggah sebagai SATU FILE, BEBERAPA FILE CSV sekaligus, ATAU
SATU FOLDER berisi banyak CSV, tanpa perlu digabung terlebih dahulu —
cocok untuk kasus di mana tiap kecamatan mengirim laporan cuacanya
sendiri-sendiri. Setiap file:
    - boleh berisi satu kecamatan saja (nama kecamatan ditebak dari
      nama file, mis. "cibinong.csv", "data_ch_Cibinong_2026.csv";
      kalau tidak bisa ditebak otomatis, dashboard meminta dipilih
      manual lewat dropdown di sidebar), ATAU
    - berisi banyak kecamatan sekaligus (butuh kolom kecamatan).
    - kolom WAJIB: curah hujan (nama kolom fleksibel — "curah_hujan",
      "curah hujan", "ch", "rr", "rainfall", dst semua dikenali,
      lihat ALIAS_KOLOM_METEO). Kolom opsional: suhu, kelembaban,
      kecepatan angin (juga dengan alias fleksibel).
    - pemisah kolom (koma / titik koma) dan angka desimal (titik /
      koma) dideteksi otomatis.
    - kalau ada beberapa baris per kecamatan (mis. data harian),
      nilainya dirata-ratakan jadi satu baris per kecamatan.
Semua file digabung (tanpa fallback ke data simulasi untuk kecamatan
yang tidak tercakup): dashboard HANYA menampilkan kecamatan yang
punya DATA KEJADIAN BENCANA *dan* DATA METEOROLOGI sekaligus (irisan
keduanya) — lihat variabel `kecamatan_aktif`. Kalau tidak ada file
meteorologi yang diunggah sama sekali, seluruh 40 kecamatan memakai
data simulasi seperti biasa.

CATATAN PENTING:
    - Koordinat 40 kecamatan (KECAMATAN_BOGOR) adalah APROKSIMASI
      kasar, dipakai untuk fallback saja — bukan sentroid resmi.
    - Kolom kerugian dalam rupiah tidak tersedia di data BPBD, sehingga
      dashboard memakai `rumah_terdampak` (rumah rusak+terancam+
      terendam) sebagai proksi dampak.
    - `keparahan` untuk data BPBD dihitung dari kombinasi korban jiwa
      dan rumah terdampak — bukan angka resmi, hanya proksi untuk
      keperluan visualisasi/pengurutan.
    - Indeks risiko pada dashboard ini adalah komposit sederhana hasil
      simulasi (lihat compute_risk_index()), BUKAN IRBI resmi BNPB
      (yang levelnya per kabupaten/kota, bukan per kecamatan).

Struktur file:
    1. Konfigurasi halaman & gaya (CSS)
    2. Data referensi 40 kecamatan Kabupaten Bogor
    3. Parser koordinat & pembangkit data simulasi
    4. Pemuatan data: deteksi format BPBD / format sederhana / simulasi
       (multi-file) + pemuatan data meteorologi multi-file
    5. Sidebar: unggah file (bencana & meteorologi: file atau folder),
       override kecamatan manual, irisan kecamatan aktif, filter
    5.5 Bar logo (kanan atas, sejajar tab), halaman Home, peta analisis 2026
    6. Baris KPI ringkasan
    7. Peta sebaran titik kejadian
    8. Tren bulanan per jenis bencana
    9. (dihapus) -- diganti hover meteorologi di peta + interpretasi di bawah peta
    10. Indikator meteorologi per kecamatan
    11. Komposisi jenis bencana & ranking kecamatan
    12. Tabel log kejadian terbaru
"""

import base64
import re
import os
from io import StringIO

import numpy as np
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# 1. KONFIGURASI HALAMAN & GAYA
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Dashboard Bencana — Kabupaten Bogor",
    page_icon="🌧️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Jenis bencana mengikuti 8 kolom pada format BPBD Kabupaten Bogor.
TYPE_COLUMN_MAP = {
    "BANJIR": "Banjir",
    "TANAH LONGSOR": "Tanah Longsor",
    "KARHUTLA": "Karhutla",
    "ANGIN KENCANG": "Angin Kencang",
    "KEKERINGAN": "Kekeringan",
    "GERAKAN TANAH": "Gerakan Tanah",
    "GEMPABUMI": "Gempa Bumi",
    "NON ALAM": "Non Alam",
}
PALETTE = {
    "Banjir": "#3FA79E",
    "Tanah Longsor": "#D9A441",
    "Karhutla": "#E1863C",
    "Angin Kencang": "#8E8CD8",
    "Kekeringan": "#C49A6C",
    "Gerakan Tanah": "#A8763F",
    "Gempa Bumi": "#E8543F",
    "Non Alam": "#6B7A8F",
    "Tidak Diketahui": "#8A96A5",
}
# Jenis bencana -> parameter meteorologi pemicu utamanya (dipakai untuk
# interpretasi di bawah peta). Gempa Bumi / Non Alam tidak dikaitkan cuaca.
PEMICU_METEO = {
    "Banjir": "hujan", "Tanah Longsor": "hujan", "Gerakan Tanah": "hujan",
    "Angin Kencang": "angin", "Kekeringan": "kering", "Karhutla": "kering",
}
KOLOM_METEO_NILAI = ["curah_hujan_mm_hari", "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]

CUSTOM_CSS = """
<style>
html, body, .stApp { font-family: 'IBM Plex Sans', sans-serif; }
button[data-baseweb="tab"] {
    white-space: nowrap !important;
    height: auto !important;
    min-height: 44px !important;
}
[data-baseweb="tab-list"] {
    overflow-x: auto !important;
    flex-wrap: nowrap !important;
    height: auto !important;
}
[data-baseweb="tab-highlight"] { height: 2.5px !important; }
/* Tab utama dipindah ke header Streamlit (bar paling atas yang selalu terlihat
   saat scroll), di kiri tombol Fork/Deploy dan titik tiga. Tab di dalam tab
   (mis. "Curah hujan per kecamatan") tidak ikut dipindah. Memakai atribut
   role="tablist"/"tab" supaya jalan di berbagai versi Streamlit. */
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) {
    position: fixed !important;
    top: 0;
    right: 11rem;
    height: 3.75rem !important;
    max-width: calc(100vw - 14rem);
    z-index: 1000000;
    align-items: center;
    background: transparent !important;
    box-shadow: none !important;
    border: none !important;
    gap: 4px;
}
[role="tablist"]:not([role="tabpanel"] [role="tablist"])::before, [role="tablist"]:not([role="tabpanel"] [role="tablist"])::after { display: none !important; }
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"] {
    height: 3.75rem !important;
    min-height: 0 !important;
    padding: 0 14px !important;
}
.block-container {
    padding-top: 4.5rem; padding-bottom: 3rem; max-width: 1360px;
    padding-left: 3rem; padding-right: 3rem;
    position: relative;
}
/* Logo di ujung kiri header (bar paling atas yang selalu terlihat), sejajar
   dengan tab di sisi kanan. left 3.5rem menyisakan ruang untuk tombol
   buka/tutup sidebar; pointer-events none supaya tidak menghalangi klik. */
div[data-testid="stElementContainer"]:has(.logo-bar),
.element-container:has(.logo-bar) {
    position: fixed;
    top: 0;
    left: 3.5rem;
    height: 3.75rem;
    width: auto;
    z-index: 1000000;
    pointer-events: none;
}
/* Saat sidebar terbuka, logo ikut tertutup sidebar (tidak melayang di atasnya) */
.stApp:has([data-testid="stSidebar"][data-collapsed="false"]) div[data-testid="stElementContainer"]:has(.logo-bar),
.stApp:has([data-testid="stSidebar"][data-collapsed="false"]) .element-container:has(.logo-bar) {
    display: none;
}
.logo-bar {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    gap: 14px;
    height: 3.75rem;
}
.logo-bar img {
    height: 28px;
    width: auto;
    object-fit: contain;
}
div[data-testid="stMetric"] {
    background: rgba(127,127,127,0.06);
    border: 1px solid rgba(127,127,127,0.18);
    border-radius: 10px;
    padding: 12px 16px 8px;
}
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] div {
    font-size: 0.8rem;
    opacity: 0.75;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    line-height: 1.25;
}
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    line-height: 1.2;
}
h1, h2, h3 { font-family: 'IBM Plex Sans', sans-serif; font-weight: 600; }
.dash-caption { color: rgba(127,127,127,0.9); font-size: 0.85rem; margin-top: -8px; }
.proto-note {
    border: 1px dashed rgba(127,127,127,0.35);
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.85rem;
    opacity: 0.85;
    margin-bottom: 1rem;
}

/* Halaman Home */
.hero {
    border: 1px solid rgba(127,127,127,0.22);
    border-radius: 14px;
    padding: 30px 32px 26px;
    margin: 0.4rem 0 1.6rem;
    background: linear-gradient(135deg, rgba(63,167,158,0.14), rgba(232,84,63,0.07));
}
.hero-kicker { font-size: 0.85rem; opacity: 0.75; margin-bottom: 6px; }
.hero-title { font-size: 2.1rem; font-weight: 600; line-height: 1.2; margin-bottom: 10px; }
.hero-sub { font-size: 1.02rem; opacity: 0.85; max-width: 62ch; line-height: 1.55; }
.hero-chips { margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; }
.hero-chips span {
    font-size: 0.8rem; padding: 4px 11px; border-radius: 999px;
    border: 1px solid rgba(127,127,127,0.32);
}
.mini-stat-label { font-size: 0.95rem; opacity: 0.85; margin-bottom: 6px; }
div[data-testid="stVerticalBlockBorderWrapper"]:has(.mini-stat-card) {
    padding: 16px 18px 26px !important;
}
.mini-stat-value {
    font-size: 1.15rem; font-weight: 600; line-height: 1.3;
    word-break: break-word; overflow-wrap: break-word;
}
.home-footer { text-align: center; opacity: 0.65; font-size: 0.8rem; padding: 6px 0 2px; }

/* Tab Peta Interaktif (gaya panel peta BNPB) */
.bn-card {
    border: 2px solid #2f5d9e; border-radius: 12px; padding: 12px 16px;
    background: rgba(127,127,127,0.07); margin-bottom: 12px;
}
.bn-title { text-align: center; font-weight: 600; font-size: 0.95rem; line-height: 1.3; margin-bottom: 6px; }
.bn-sub { text-align: center; font-size: 0.85rem; opacity: 0.8; margin-bottom: 8px; }
.bn-big { text-align: center; font-size: 2.1rem; font-weight: 500; line-height: 1.2; }
.bn-row { display: flex; align-items: center; gap: 10px; padding: 3px 0; font-size: 0.92rem; }
.bn-row .ik { width: 26px; text-align: center; font-size: 1.1rem; }
.bn-row .no { min-width: 56px; text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
.bn-row .nm { flex: 1; opacity: 0.9; }
.bn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 18px; }
.bn-sec { border: 1.5px solid #2f5d9e; border-radius: 10px; padding: 8px 12px; margin-top: 8px; }
.bn-sec-h { font-size: 0.78rem; font-weight: 600; opacity: 0.8; margin-bottom: 2px; }
.bn-tot { display: flex; justify-content: space-between; border-top: 1px solid rgba(127,127,127,0.3);
    margin-top: 6px; padding-top: 5px; font-size: 0.9rem; }
.bn-tot b { font-size: 1.1rem; }
.st-key-bn_map { position: relative; }
.st-key-bn_map .bn-over { position: absolute; z-index: 30; margin: 0; }
.st-key-bn_map .bn-over, .st-key-bn_map .bn-over * { color: #1f2933; }
.st-key-bn_map .bn-over .bn-card { background: rgba(255,255,255,0.94); margin: 0; }
.bn-over-left { top: 12px; left: 12px; width: 250px; }
.bn-over-total { top: 56px; right: 12px; width: 215px; }
.bn-over-legend { bottom: 16px; right: 12px; }
.bn-over-legend .bn-legend { flex-direction: column; gap: 4px; }
@media (max-width: 768px) {
    .st-key-bn_map .bn-over { position: static; width: auto; margin-bottom: 8px; }
}
.bn-legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.82rem; margin-top: 2px; }
.bn-legend i { display: inline-block; width: 14px; height: 14px; border-radius: 3px; margin-right: 5px;
    vertical-align: -2px; border: 1px solid rgba(127,127,127,0.4); }

/* Layar kecil (HP): logo tetap di kiri header (lebih kecil), sedangkan tab
   pindah jadi bar kedua tepat di bawah header (lebar penuh, bisa digeser
   ke samping) dan tetap terlihat saat scroll. */
@media (max-width: 768px) {
    [role="tablist"]:not([role="tabpanel"] [role="tablist"]) {
        position: fixed !important;
        top: 3.75rem;
        left: 0;
        right: 0;
        width: 100vw;
        max-width: none;
        height: 2.75rem !important;
        overflow-x: auto;
        flex-wrap: nowrap;
        gap: 0;
        padding: 0 0.5rem;
        z-index: 999980;
        background: Canvas !important;
        border-bottom: 1px solid rgba(127,127,127,0.25) !important;
    }
    [role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"] {
        height: 2.75rem !important;
        padding: 0 12px !important;
        white-space: nowrap;
        flex: 0 0 auto;
        font-size: 0.9rem;
    }
    .block-container {
        padding-top: 6.75rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    div[data-testid="stElementContainer"]:has(.logo-bar),
    .element-container:has(.logo-bar) {
        left: 3.25rem;
        max-width: calc(100vw - 3.25rem - 7.5rem);
        overflow: hidden;
    }
    .logo-bar { gap: 8px; }
    .logo-bar img {
        height: 22px;
    }
    .hero { padding: 20px 18px 18px; }
    .hero-title { font-size: 1.5rem; }
}

</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 2. DATA REFERENSI 40 KECAMATAN KABUPATEN BOGOR
# ---------------------------------------------------------------------------
# Nama mengikuti UU No. 102 Tahun 2024 tentang Kabupaten Bogor (Pasal 3).
# Koordinat adalah APROKSIMASI titik tengah wilayah untuk kebutuhan
# fallback peta — ganti dengan data BIG/BPS untuk presisi lokasi.

KECAMATAN_BOGOR = [
    {"n": "Cibinong", "lat": -6.4817, "lon": 106.8540},
    {"n": "Gunung Putri", "lat": -6.4400, "lon": 106.9250},
    {"n": "Citeureup", "lat": -6.4850, "lon": 106.8850},
    {"n": "Sukaraja", "lat": -6.5600, "lon": 106.8300},
    {"n": "Babakan Madang", "lat": -6.5700, "lon": 106.8900},
    {"n": "Jonggol", "lat": -6.4550, "lon": 107.0450},
    {"n": "Cileungsi", "lat": -6.4100, "lon": 106.9700},
    {"n": "Cariu", "lat": -6.4300, "lon": 107.1500},
    {"n": "Sukamakmur", "lat": -6.5900, "lon": 107.0700},
    {"n": "Parung", "lat": -6.4050, "lon": 106.7350},
    {"n": "Gunung Sindur", "lat": -6.3600, "lon": 106.7100},
    {"n": "Kemang", "lat": -6.4900, "lon": 106.7350},
    {"n": "Bojonggede", "lat": -6.4600, "lon": 106.8100},
    {"n": "Leuwiliang", "lat": -6.5600, "lon": 106.6300},
    {"n": "Ciampea", "lat": -6.5600, "lon": 106.6900},
    {"n": "Cibungbulang", "lat": -6.5450, "lon": 106.6600},
    {"n": "Pamijahan", "lat": -6.6100, "lon": 106.6800},
    {"n": "Rumpin", "lat": -6.4550, "lon": 106.5900},
    {"n": "Jasinga", "lat": -6.5300, "lon": 106.4700},
    {"n": "Parung Panjang", "lat": -6.3800, "lon": 106.5200},
    {"n": "Nanggung", "lat": -6.6200, "lon": 106.5800},
    {"n": "Cigudeg", "lat": -6.5400, "lon": 106.4900},
    {"n": "Tenjo", "lat": -6.4400, "lon": 106.4700},
    {"n": "Ciawi", "lat": -6.6350, "lon": 106.8500},
    {"n": "Cisarua", "lat": -6.6900, "lon": 106.9500},
    {"n": "Megamendung", "lat": -6.6700, "lon": 106.9200},
    {"n": "Caringin", "lat": -6.6600, "lon": 106.8300},
    {"n": "Cijeruk", "lat": -6.6650, "lon": 106.8000},
    {"n": "Ciomas", "lat": -6.6100, "lon": 106.7700},
    {"n": "Dramaga", "lat": -6.5600, "lon": 106.7300},
    {"n": "Tamansari", "lat": -6.6250, "lon": 106.7500},
    {"n": "Klapanunggal", "lat": -6.4500, "lon": 106.9600},
    {"n": "Ciseeng", "lat": -6.4200, "lon": 106.6900},
    {"n": "Rancabungur", "lat": -6.5000, "lon": 106.7350},
    {"n": "Sukajaya", "lat": -6.6100, "lon": 106.5000},
    {"n": "Tanjungsari", "lat": -6.6350, "lon": 106.9100},
    {"n": "Tajurhalang", "lat": -6.4700, "lon": 106.7900},
    {"n": "Cigombong", "lat": -6.7150, "lon": 106.8200},
    {"n": "Leuwisadeng", "lat": -6.5750, "lon": 106.6100},
    {"n": "Tenjolaya", "lat": -6.6000, "lon": 106.7000},
]

MAP_CENTER = {"lat": -6.55, "lon": 106.80}
MAP_ZOOM = 9.4
LOGO_DIR = "logos"  # taruh logo_ipb.png, logo_bpbd.png, logo_bmkg.png di sini (tampil di kanan atas, sejajar tab)

# ---------------------------------------------------------------------------
# 3. PARSER KOORDINAT & PEMBANGKIT DATA SIMULASI
# ---------------------------------------------------------------------------


def parse_koordinat(value, tipe: str) -> float:
    """Mengubah nilai koordinat mentah (format campur: derajat-menit-detik
    dengan berbagai simbol, desimal dengan/tanpa simbol derajat,
    dengan/tanpa huruf mata angin N/S/E/W) menjadi derajat desimal.

    `tipe` harus "lat" atau "lon" — dipakai untuk menentukan tanda
    (+/-) default ketika huruf mata angin tidak ada, dan untuk
    memvalidasi hasil ada di rentang wajar Kabupaten Bogor. Nilai yang
    gagal di-parse atau di luar rentang wajar dikembalikan sebagai NaN
    (akan diisi otomatis dari koordinat kecamatan, lihat
    isi_koordinat_otomatis())."""
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return np.nan

    # normalisasi tanda kutip pintar -> lurus
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("''", '"')

    hemisphere = None
    m_hem = re.search(r"([NSEWnsew])\s*$", s)
    if m_hem:
        hemisphere = m_hem.group(1).upper()
        s = s[: m_hem.start()].strip()
    # huruf mata angin hanya valid untuk sumbunya sendiri (N/S untuk lat,
    # E/W untuk lon) — kalau tertukar (kesalahan input), abaikan saja.
    valid_hem = {"N", "S"} if tipe == "lat" else {"E", "W"}
    if hemisphere not in valid_hem:
        hemisphere = None

    negative = s.strip().startswith("-")
    s_clean = s.lstrip("-").strip()

    decimal = None
    # pola derajat-menit-detik: 106°53'14,634 / 6⁰28'40 / dst.
    dms = re.match(r"^(\d{1,3})[°ºo⁰\s]+(\d{1,2})['\u2019\s]+([\d.,]+)", s_clean)
    if dms:
        deg = float(dms.group(1))
        minute = float(dms.group(2))
        sec_str = dms.group(3).replace(",", ".").strip(".")
        try:
            sec = float(sec_str) if sec_str else 0.0
        except ValueError:
            sec = 0.0
        if minute < 60 and sec < 60:
            decimal = deg + minute / 60 + sec / 3600
    if decimal is None:
        # pola desimal: 106.488465° / 6,587742
        dd = re.match(r"^(\d{1,3}[.,]\d+)", s_clean)
        if dd:
            decimal = float(dd.group(1).replace(",", "."))
        else:
            try:
                decimal = float(s_clean.replace(",", "."))
            except ValueError:
                return np.nan

    if hemisphere in ("S", "W"):
        decimal = -abs(decimal)
    elif hemisphere in ("N", "E"):
        decimal = abs(decimal)
    elif negative:
        decimal = -abs(decimal)
    else:
        decimal = -abs(decimal) if tipe == "lat" else abs(decimal)

    # validasi rentang longgar wilayah Kabupaten Bogor
    if tipe == "lat" and not (-8 <= decimal <= -5):
        return np.nan
    if tipe == "lon" and not (105 <= decimal <= 108):
        return np.nan
    return round(decimal, 6)


def isi_koordinat_otomatis(df_events: pd.DataFrame, rng_seed: int = 1) -> pd.DataFrame:
    """Mengisi lat/lon yang kosong/tidak valid dari titik tengah
    kecamatan (KECAMATAN_BOGOR), ditambah offset acak kecil supaya
    titik-titik di kecamatan yang sama tidak saling menumpuk di peta.
    Nama kecamatan yang tidak cocok dengan daftar 40 kecamatan akan
    diberi tahu lewat peringatan di sidebar dan tidak tampil di peta."""
    df_events = df_events.copy()
    rng = np.random.default_rng(rng_seed)
    lookup = {k["n"].lower(): (k["lat"], k["lon"]) for k in KECAMATAN_BOGOR}

    if "lat" not in df_events.columns:
        df_events["lat"] = np.nan
    if "lon" not in df_events.columns:
        df_events["lon"] = np.nan

    tidak_cocok = set()
    need_fill = df_events["lat"].isna() | df_events["lon"].isna()
    for i in df_events.index[need_fill]:
        key = str(df_events.at[i, "kecamatan"]).strip().lower()
        if key in lookup:
            base_lat, base_lon = lookup[key]
            df_events.at[i, "lat"] = base_lat + rng.uniform(-0.03, 0.03)
            df_events.at[i, "lon"] = base_lon + rng.uniform(-0.03, 0.03)
        else:
            tidak_cocok.add(df_events.at[i, "kecamatan"])

    if tidak_cocok:
        st.sidebar.warning(
            "Nama kecamatan berikut tidak cocok dengan daftar 40 kecamatan "
            "Kabupaten Bogor, sehingga tidak tampil di peta: "
            + ", ".join(sorted(str(x) for x in tidak_cocok))
        )
    return df_events


STATUS_OPTIONS = ["Siaga Darurat", "Tanggap Darurat", "Pemantauan", "Selesai"]


@st.cache_data
def generate_dummy_data(n_rows: int = 220, seed: int = 42) -> pd.DataFrame:
    """Data kejadian bencana simulasi, tersebar di 40 kecamatan Kabupaten
    Bogor, memakai skema kolom yang sama dengan hasil parsing CSV asli
    (lihat load_data())."""
    rng = np.random.default_rng(seed)
    types = list(TYPE_COLUMN_MAP.values())
    rows = []
    for _ in range(n_rows):
        jenis = rng.choice(types)
        kec = KECAMATAN_BOGOR[rng.integers(0, len(KECAMATAN_BOGOR))]
        bulan = rng.integers(1, 10)
        hari = rng.integers(1, 28)
        tahun = rng.choice([2024, 2025, 2026], p=[0.25, 0.35, 0.40])
        keparahan = round(float(rng.uniform(1.0, 5.0)), 1)
        rumah_terdampak = int(rng.poisson(keparahan * 15))
        rows.append(
            {
                "tanggal": pd.Timestamp(year=int(tahun), month=int(bulan), day=int(hari)),
                "jenis_bencana": jenis,
                "kecamatan": kec["n"],
                "lat": kec["lat"] + rng.uniform(-0.03, 0.03),
                "lon": kec["lon"] + rng.uniform(-0.03, 0.03),
                "meninggal": int(rng.poisson(keparahan * 0.3)),
                "mengungsi": int(rng.poisson(keparahan * 80)),
                "rumah_terdampak": rumah_terdampak,
                "keparahan": keparahan,
                "status": rng.choice(STATUS_OPTIONS, p=[0.40, 0.35, 0.15, 0.10]),
            }
        )
    return pd.DataFrame(rows).sort_values("tanggal", ascending=False).reset_index(drop=True)


@st.cache_data
def generate_meteo_data(seed: int = 7) -> pd.DataFrame:
    """Data meteorologi simulasi per kecamatan. Dipakai kalau tidak ada
    file meteorologi yang diunggah sama sekali (lihat bagian 5)."""
    rng = np.random.default_rng(seed)
    rows = []
    for kec in KECAMATAN_BOGOR:
        southness = max(0.0, (-6.35 - kec["lat"]))
        base_hujan = 12 + southness * 55
        curah = max(0.0, float(rng.normal(base_hujan, 12)))
        rows.append(
            {
                "kecamatan": kec["n"],
                "lat": kec["lat"],
                "lon": kec["lon"],
                "curah_hujan_mm_hari": round(curah, 1),
                "kategori_intensitas": klasifikasi_curah_hujan(curah),
                "suhu_c": round(float(rng.normal(26 - southness * 4, 1.2)), 1),
                "kelembaban_persen": round(float(np.clip(rng.normal(80, 6), 55, 99)), 0),
                "kecepatan_angin_kmh": round(float(np.clip(rng.normal(14, 5), 2, 40)), 1),
            }
        )
    return pd.DataFrame(rows)


def klasifikasi_curah_hujan(mm_per_hari: float) -> str:
    """Klasifikasi intensitas hujan harian mengikuti kategori BMKG
    (mm/hari): ringan 5-20, sedang 20-50, lebat 50-100, sangat lebat >100."""
    if pd.isna(mm_per_hari):
        return "Tidak Diketahui"
    if mm_per_hari < 5:
        return "Tidak Hujan/Berawan"
    elif mm_per_hari < 20:
        return "Ringan"
    elif mm_per_hari < 50:
        return "Sedang"
    elif mm_per_hari < 100:
        return "Lebat"
    else:
        return "Sangat Lebat"


# --- Pencocokan nama kecamatan (dipakai untuk menebak kecamatan dari nama
# file meteorologi, dan menormalisasi nilai kolom "kecamatan" di dalam CSV
# supaya variasi kapitalisasi/spasi tetap cocok dengan daftar resmi) ---


def _normalisasi_nama_kecamatan(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s).strip().lower())


_KECAMATAN_NORM_LOOKUP = {_normalisasi_nama_kecamatan(k["n"]): k["n"] for k in KECAMATAN_BOGOR}
# ejaan alternatif yang umum di data meteorologi -> ejaan baku di daftar kecamatan
_KECAMATAN_NORM_LOOKUP["kelapanunggal"] = "Klapanunggal"


def cari_kecamatan_dari_nama_file(filename: str):
    """Menebak nama kecamatan dari nama file (mis. 'cibinong.csv',
    'data_ch_Cibinong_2026.csv' -> 'Cibinong'). Mengembalikan None kalau
    tidak ada nama kecamatan yang cocok sebagai bagian dari nama file."""
    base = re.sub(r"\.(csv|xlsx|xls)$", "", filename, flags=re.IGNORECASE)
    norm = _normalisasi_nama_kecamatan(base)
    kandidat = [asli for key, asli in _KECAMATAN_NORM_LOOKUP.items() if key and key in norm]
    if not kandidat:
        return None
    # kalau beberapa nama kecamatan cocok sebagai substring, pilih yang
    # namanya paling panjang (paling spesifik, mengurangi salah tebak
    # akibat nama kecamatan yang jadi substring nama kecamatan lain)
    return max(kandidat, key=len)


# Alias nama kolom yang diterima untuk CSV data meteorologi, supaya tidak
# harus mengetik nama kolom persis seperti di kode (mis. "ch", "curah
# hujan", "rr", atau "Curah Hujan (mm/hari)" semua dikenali sebagai
# `curah_hujan_mm_hari`).
ALIAS_KOLOM_METEO = {
    "kecamatan": {"kecamatan", "kec", "nama_kecamatan"},
    "curah_hujan_mm_hari": {
        "curah_hujan_mm_hari", "curah_hujan", "curah_hujan_mm", "curah_hujan_mmhari",
        "curahhujan", "hujan", "rainfall", "precipitation", "ch", "rr", "curah",
    },
    "suhu_c": {"suhu_c", "suhu", "temperature", "temp", "suhu_celcius", "suhu_udara"},
    "kelembaban_persen": {"kelembaban_persen", "kelembaban", "kelembapan", "humidity", "rh"},
    "kecepatan_angin_kmh": {
        "kecepatan_angin_kmh", "kecepatan_angin", "angin", "wind_speed", "windspeed",
        "kecepatan_angin_km_jam", "ws",
    },
}


def _normalisasi_nama_kolom(nama: str) -> str:
    """Menyeragamkan nama kolom supaya bisa dicocokkan ke ALIAS_KOLOM_METEO:
    huruf kecil, isi dalam kurung dibuang (mis. "(mm/hari)"), spasi/simbol
    diganti underscore. Contoh: "Curah Hujan (mm/hari)" -> "curah_hujan"."""
    s = str(nama).strip().lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def _petakan_kolom_meteo(df_csv: pd.DataFrame) -> pd.DataFrame:
    """Mengganti nama kolom CSV meteorologi (apa pun variasi penulisannya)
    menjadi nama kolom baku yang dipakai kode, berdasarkan ALIAS_KOLOM_METEO."""
    kolom_ternormalisasi = {_normalisasi_nama_kolom(c): c for c in df_csv.columns}
    peta_ganti_nama = {}
    for nama_baku, alias_set in ALIAS_KOLOM_METEO.items():
        for alias in alias_set:
            if alias in kolom_ternormalisasi:
                peta_ganti_nama[kolom_ternormalisasi[alias]] = nama_baku
                break
    return df_csv.rename(columns=peta_ganti_nama)


def _baca_csv_fleksibel(uploaded_file) -> pd.DataFrame:
    """Membaca CSV meteorologi dengan toleransi format yang longgar:
    - pemisah kolom dideteksi dari BARIS HEADER (titik koma, tab, |, atau
      koma — mana yang paling banyak muncul). Cara ini dipilih karena
      file berformat Indonesia memakai titik koma sebagai pemisah DAN koma
      sebagai desimal (mis. "20,85;22,78"), yang bisa menipu pendeteksi
      otomatis pandas;
    - BOM UTF-8 di awal file dibuang."""
    uploaded_file.seek(0)
    raw = uploaded_file.read()
    if isinstance(raw, bytes):
        text = raw.decode("utf-8-sig", errors="replace")
    else:
        text = raw.lstrip("\ufeff")
    uploaded_file.seek(0)
    baris_pertama = text.split("\n", 1)[0]
    hitung = {sep: baris_pertama.count(sep) for sep in [";", "\t", "|", ","]}
    sep, n = max(hitung.items(), key=lambda kv: kv[1])
    if n == 0:
        return pd.read_csv(StringIO(text), sep=None, engine="python")
    return pd.read_csv(StringIO(text), sep=sep, dtype=str)


def _baca_tabel_meteo(uploaded_file) -> dict:
    """Membaca file meteorologi (CSV atau Excel) menjadi {label: DataFrame}.
    CSV -> satu tabel (label None). Excel (.xlsx) -> satu tabel per sheet,
    label = nama sheet (nama sheet dipakai untuk mengenali parameternya)."""
    nama = uploaded_file.name.lower()
    if nama.endswith((".xlsx", ".xls")):
        uploaded_file.seek(0)
        tabel = pd.read_excel(uploaded_file, sheet_name=None)
        uploaded_file.seek(0)
        return {str(k): v for k, v in tabel.items()}
    return {None: _baca_csv_fleksibel(uploaded_file)}


def _parse_angka(value) -> float:
    """Mem-parse angka yang mungkin memakai koma sebagai pemisah desimal
    (format Indonesia, mis. "9,2963") maupun titik (format internasional,
    mis. "9.2963"), dengan atau tanpa pemisah ribuan. Mengembalikan NaN
    kalau tidak bisa di-parse sama sekali."""
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "":
        return np.nan
    try:
        return float(s)
    except ValueError:
        pass
    # format Indonesia: titik = pemisah ribuan (dibuang), koma = desimal
    s2 = s.replace(".", "").replace(",", ".")
    try:
        return float(s2)
    except ValueError:
        return np.nan


KOLOM_NILAI_METEO = ["curah_hujan_mm_hari", "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]
_KOLOM_TANGGAL = {"date", "tanggal", "tgl", "waktu", "time", "datetime"}


def _format_lebar(df: pd.DataFrame) -> bool:
    """True untuk format "lebar": kolom pertama tanggal, kolom lainnya = nama
    kecamatan (satu kolom per kecamatan, satu baris per hari), seperti file
    harian ERA5/CHIRPS. Satu file/sheet berisi SATU parameter."""
    if df.shape[1] < 2:
        return False
    if _normalisasi_nama_kolom(df.columns[0]) not in _KOLOM_TANGGAL:
        return False
    return any(_normalisasi_nama_kecamatan(c) in _KECAMATAN_NORM_LOOKUP for c in df.columns[1:])


def _deteksi_parameter(label: str):
    """Mengenali parameter meteorologi dari nama file / nama sheet, mis.
    "Curah_Hujan.csv", "CH (mm)", "Suhu Udara (C)", "Kelembapan (%)",
    "Kecepatan Angin (ms)". Mengembalikan (nama_kolom_baku, faktor_konversi),
    ("abaikan", 1) untuk variabel yang tidak dipakai dashboard (u10, v10,
    d2m), atau (None, 1) kalau tidak dikenali. Kecepatan angin dianggap
    m/s dan dikali 3,6 jadi km/jam, kecuali namanya menyebut km/jam."""
    token = set(re.split(r"[^a-z0-9]+", str(label).lower()))
    token.discard("")
    if token & {"u10", "v10", "d2m"} or any(t.startswith(("u10", "v10", "d2m")) for t in token):
        return "abaikan", 1.0
    if token & {"angin", "wind", "ws"}:
        km = token & {"kmh", "km", "kmj", "kmjam"}
        return "kecepatan_angin_kmh", 1.0 if km else 3.6
    if token & {"kelembaban", "kelembapan", "humidity", "rh"}:
        return "kelembaban_persen", 1.0
    if token & {"suhu", "temperature", "temp", "t2m"}:
        return "suhu_c", 1.0
    if token & {"ch", "rr", "hujan", "curah", "precip", "precipitation", "rainfall", "chirps"}:
        return "curah_hujan_mm_hari", 1.0
    return None, 1.0


def _kolom_ke_angka(seri: pd.Series) -> pd.Series:
    """Mengubah kolom teks (desimal koma/titik) menjadi angka, cepat."""
    teks = seri.astype(str).str.strip().str.replace(",", ".", regex=False)
    angka = pd.to_numeric(teks, errors="coerce")
    sisa = angka.isna() & seri.notna() & (seri.astype(str).str.strip() != "")
    if sisa.any():
        angka.loc[sisa] = seri[sisa].apply(_parse_angka)
    return angka


def _agregasi_format_lebar(df: pd.DataFrame, parameter: str, faktor: float) -> pd.DataFrame:
    """Rata-rata seluruh hari per kecamatan untuk satu parameter."""
    baris = {}
    for kol in df.columns[1:]:
        nilai = _kolom_ke_angka(df[kol]).mean() * faktor
        nama = _KECAMATAN_NORM_LOOKUP.get(_normalisasi_nama_kecamatan(kol), str(kol).strip())
        baris[nama] = nilai
    out = pd.DataFrame({"kecamatan": list(baris.keys()), parameter: list(baris.values())})
    for k in KOLOM_NILAI_METEO:
        if k not in out.columns:
            out[k] = np.nan
    return out[["kecamatan"] + KOLOM_NILAI_METEO]


def _perlu_pilih_manual_kecamatan(uploaded_file) -> bool:
    """True kalau file format "panjang" TIDAK punya kolom kecamatan yang
    dikenali DAN nama kecamatan tidak bisa ditebak dari nama filenya —
    sehingga perlu dropdown pilihan manual di sidebar. File format lebar
    (kolom = kecamatan) tidak pernah butuh pilihan manual."""
    try:
        tabel = _baca_tabel_meteo(uploaded_file)
        for df in tabel.values():
            df.columns = [str(c).strip() for c in df.columns]
            if _format_lebar(df):
                return False
        if cari_kecamatan_dari_nama_file(uploaded_file.name) is not None:
            return False
        for df in tabel.values():
            if "kecamatan" in _petakan_kolom_meteo(df).columns:
                return False
        return True
    except Exception:
        return True
    finally:
        uploaded_file.seek(0)


def _agregasi_format_panjang(df_csv: pd.DataFrame, nama_file: str, kecamatan_override=None):
    """Format "panjang": satu baris per pengamatan, ada kolom curah hujan
    (dan opsional suhu, kelembaban, angin) serta kolom kecamatan (atau
    kecamatan dari nama file). Mengembalikan (agregat, None) / (None, pesan)."""
    df_csv.columns = [str(c).strip() for c in df_csv.columns]
    df_csv = _petakan_kolom_meteo(df_csv)

    if not any(k in df_csv.columns for k in KOLOM_NILAI_METEO):
        return None, (
            f"File `{nama_file}` dilewati — tidak ada kolom meteorologi yang dikenali "
            "(mis. \"curah_hujan\", \"ch\", \"suhu\", \"kelembaban\", \"angin\"), dan bukan "
            "format harian (kolom pertama date, kolom lain nama kecamatan)."
        )

    for kol in KOLOM_NILAI_METEO:
        if kol not in df_csv.columns:
            df_csv[kol] = np.nan
        else:
            df_csv[kol] = df_csv[kol].apply(_parse_angka)

    if "kecamatan" in df_csv.columns and df_csv["kecamatan"].notna().any():
        df_csv["kecamatan"] = df_csv["kecamatan"].astype(str).str.strip()
        df_csv["kecamatan"] = df_csv["kecamatan"].apply(
            lambda v: _KECAMATAN_NORM_LOOKUP.get(_normalisasi_nama_kecamatan(v), v)
        )
    elif kecamatan_override:
        df_csv["kecamatan"] = kecamatan_override
    else:
        return None, (
            f"File `{nama_file}` dilewati — tidak ada kolom kecamatan, dan "
            "nama kecamatan tidak bisa ditebak dari nama filenya."
        )

    df_csv = df_csv.dropna(subset=KOLOM_NILAI_METEO, how="all").dropna(subset=["kecamatan"])
    if df_csv.empty:
        return None, f"File `{nama_file}` dilewati — tidak ada baris data meteorologi yang valid."

    agg = df_csv.groupby("kecamatan")[KOLOM_NILAI_METEO].mean().reset_index()
    return agg, None


def _baca_satu_file_meteo(uploaded_file, kecamatan_override=None):
    """Membaca satu file meteorologi (CSV atau Excel) dan mengagregasinya
    (rata-rata seluruh periode) jadi satu baris per kecamatan, dengan kolom
    curah_hujan_mm_hari, suhu_c, kelembaban_persen, kecepatan_angin_kmh
    (kolom yang tidak ada di file diisi NaN). Dua bentuk file didukung:
    - format LEBAR (harian): kolom pertama date, kolom lainnya kecamatan;
      satu file/sheet = satu parameter, dikenali dari nama file/sheet;
    - format PANJANG: satu baris per pengamatan dengan kolom kecamatan,
      curah hujan, dst.
    Mengembalikan (DataFrame, None) kalau berhasil, atau (None, pesan)."""
    try:
        tabel = _baca_tabel_meteo(uploaded_file)
    except Exception as e:
        return None, f"File `{uploaded_file.name}` gagal dibaca ({type(e).__name__}). File Excel butuh paket openpyxl."

    bagian = []
    catatan = []
    for label, df in tabel.items():
        df.columns = [str(c).strip() for c in df.columns]
        if _format_lebar(df):
            param, faktor = _deteksi_parameter(label) if label else (None, 1.0)
            if param is None:
                param, faktor = _deteksi_parameter(uploaded_file.name)
            if param == "abaikan":
                catatan.append(f"`{label or uploaded_file.name}` (variabel tidak dipakai dashboard)")
                continue
            if param is None:
                catatan.append(
                    f"`{label or uploaded_file.name}` — parameter tidak dikenali dari nama "
                    "file/sheet (ubah nama jadi mis. Curah_Hujan, Suhu_Udara, Kelembaban, Kecepatan_Angin)"
                )
                continue
            bagian.append(_agregasi_format_lebar(df, param, faktor))
        else:
            agg, err = _agregasi_format_panjang(df, uploaded_file.name, kecamatan_override)
            if err:
                catatan.append(err)
            else:
                bagian.append(agg)

    if not bagian:
        return None, f"File `{uploaded_file.name}` dilewati — " + "; ".join(catatan or ["tidak ada data yang bisa dibaca."])
    gabung = pd.concat(bagian, ignore_index=True).groupby("kecamatan", as_index=False)[KOLOM_NILAI_METEO].mean()
    return gabung, None


def load_meteo_data_multi(uploaded_files, kecamatan_override_map: dict):
    """Menggabungkan satu atau beberapa file CSV meteorologi TANPA perlu
    digabung manual jadi satu file dulu: tiap file dibaca & diagregasi
    terpisah (lihat _baca_satu_file_meteo()), baru hasilnya digabung di
    sini. Kecamatan yang muncul di lebih dari satu file dirata-ratakan
    antar file.

    kecamatan_override_map: dict {nama_file: nama_kecamatan_pilihan_manual},
    dipakai untuk file yang tidak punya kolom kecamatan dan tidak bisa
    ditebak dari nama filenya (lihat _perlu_pilih_manual_kecamatan()).

    TIDAK melakukan fallback ke data simulasi untuk kecamatan yang tidak
    tercakup — pembatasan ke kecamatan yang datanya lengkap ditangani di
    bagian 5 lewat `kecamatan_aktif`.

    Mengembalikan (df_gabungan, daftar_pesan_peringatan)."""
    semua_hasil = []
    pesan = []
    for f in uploaded_files:
        tebakan = cari_kecamatan_dari_nama_file(f.name)
        override = kecamatan_override_map.get(f.name) or tebakan
        hasil, err = _baca_satu_file_meteo(f, kecamatan_override=override)
        if err:
            pesan.append(err)
            continue
        semua_hasil.append(hasil)

    kolom_kosong = ["kecamatan", "lat", "lon", "curah_hujan_mm_hari", "kategori_intensitas",
                    "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]
    if not semua_hasil:
        return pd.DataFrame(columns=kolom_kosong), pesan

    gabungan = pd.concat(semua_hasil, ignore_index=True)

    # duplikat = kecamatan yang punya nilai untuk PARAMETER YANG SAMA di >1 file
    # (beda parameter di beda file, mis. Curah_Hujan.csv + Suhu_Udara.csv, wajar)
    dup_set = set()
    for kol in KOLOM_NILAI_METEO:
        ada = gabungan.loc[gabungan[kol].notna(), "kecamatan"]
        dup_set |= set(ada[ada.duplicated()])
    duplikat = sorted(dup_set)
    if duplikat:
        pesan.append(
            "Kecamatan berikut muncul di lebih dari satu file meteorologi — nilainya "
            "dirata-ratakan antar file: " + ", ".join(duplikat)
        )
    gabungan = gabungan.groupby("kecamatan", as_index=False).mean(numeric_only=True)
    for kol in KOLOM_NILAI_METEO:
        if kol not in gabungan.columns:
            gabungan[kol] = np.nan
    if gabungan["curah_hujan_mm_hari"].isna().all():
        pesan.append(
            "Data curah hujan belum ada di file yang diunggah (dibutuhkan untuk indeks risiko). "
            "Unggah juga file curah hujan, mis. Curah_Hujan.csv."
        )
        return pd.DataFrame(columns=kolom_kosong), pesan
    kurang = [n for k, n in [("suhu_c", "suhu"), ("kelembaban_persen", "kelembaban"),
                             ("kecepatan_angin_kmh", "kecepatan angin")] if gabungan[k].isna().all()]
    if kurang:
        pesan.append("Parameter belum ada di file yang diunggah (ditampilkan kosong): " + ", ".join(kurang) + ".")

    kecamatan_dikenal = set(_KECAMATAN_NORM_LOOKUP.values())
    tidak_dikenal = sorted(set(gabungan["kecamatan"]) - kecamatan_dikenal)
    if tidak_dikenal:
        pesan.append(
            "Kecamatan berikut (dari file meteorologi) tidak cocok dengan daftar 40 "
            "kecamatan Kabupaten Bogor, sehingga diabaikan: " + ", ".join(tidak_dikenal)
        )
        gabungan = gabungan[gabungan["kecamatan"].isin(kecamatan_dikenal)]

    if gabungan.empty:
        return pd.DataFrame(columns=kolom_kosong), pesan

    lookup_koordinat = {k["n"]: (k["lat"], k["lon"]) for k in KECAMATAN_BOGOR}
    gabungan["lat"] = gabungan["kecamatan"].map(lambda k: lookup_koordinat[k][0])
    gabungan["lon"] = gabungan["kecamatan"].map(lambda k: lookup_koordinat[k][1])
    gabungan["kategori_intensitas"] = gabungan["curah_hujan_mm_hari"].apply(klasifikasi_curah_hujan)

    return gabungan[kolom_kosong].reset_index(drop=True), pesan


def compute_risk_index(df_events: pd.DataFrame, df_meteo: pd.DataFrame, daftar_kecamatan) -> pd.DataFrame:
    """Indeks risiko komposit SEDERHANA per kecamatan (0-100): gabungan
    jumlah kejadian, rata-rata keparahan, dan curah hujan rata-rata.
    Dihitung HANYA untuk `daftar_kecamatan` (kecamatan yang punya data
    kejadian bencana *dan* data meteorologi — lihat `kecamatan_aktif` di
    bagian 5), bukan otomatis 40 kecamatan.
    BUKAN metodologi IRBI resmi BNPB — ganti dengan formula kajian
    risiko (bahaya x kerentanan x kapasitas) untuk analisis ilmiah."""
    agg = (
        df_events.groupby("kecamatan")
        .agg(jumlah_kejadian=("kecamatan", "size"), rata_keparahan=("keparahan", "mean"))
        .reset_index()
    )
    out = pd.DataFrame({"kecamatan": list(daftar_kecamatan)})
    out = out.merge(agg, on="kecamatan", how="left").fillna({"jumlah_kejadian": 0, "rata_keparahan": 0})
    out = out.merge(df_meteo[["kecamatan", "curah_hujan_mm_hari"]], on="kecamatan", how="left")

    def norm(s):
        rng_ = s.max() - s.min()
        return (s - s.min()) / rng_ if rng_ and rng_ > 0 else s * 0

    out["indeks_risiko"] = (
        0.45 * norm(out["jumlah_kejadian"])
        + 0.30 * norm(out["rata_keparahan"])
        + 0.25 * norm(out["curah_hujan_mm_hari"])
    ) * 100
    out["indeks_risiko"] = out["indeks_risiko"].round(1)
    out["kategori_risiko"] = pd.cut(
        out["indeks_risiko"], bins=[-1, 33, 66, 101], labels=["Rendah", "Sedang", "Tinggi"]
    )
    return out


# ---------------------------------------------------------------------------
# 3.5 HOVER METEOROLOGI DI TITIK PETA & INTERPRETASI KEJADIAN x METEOROLOGI
# ---------------------------------------------------------------------------
# Catatan penting: nilai meteorologi yang ditampilkan adalah RATA-RATA PER
# KECAMATAN dari file yang diunggah, bukan nilai pada hari kejadian. Jadi
# interpretasi bersifat membandingkan kondisi umum kecamatan dengan rata-rata
# kecamatan lain, bukan membuktikan sebab-akibat.


def _ada(v) -> bool:
    return v is not None and not pd.isna(v)


def _fmt(v, desimal=1) -> str:
    """Format angka; '-' kalau kosong (parameter belum diunggah)."""
    return "-" if not _ada(v) else f"{v:.{desimal}f}"


def teks_hover_titik(r, dengan_meteo: bool) -> str:
    """Teks hover (HTML sederhana) satu titik kejadian."""
    baris = [
        f"<b>{escape(str(r['jenis_bencana']))}</b>",
        f"Tanggal: {r['tanggal'].strftime('%d %b %Y')}",
        f"Kecamatan: {escape(str(r['kecamatan']))}",
    ]
    if dengan_meteo:
        baris.append("<i>Meteorologi kecamatan (rata-rata):</i>")
        if _ada(r.get("curah_hujan_mm_hari")):
            kat = r.get("kategori_intensitas")
            kat_txt = f" ({kat})" if isinstance(kat, str) else ""
            baris.append(f"Curah hujan: {r['curah_hujan_mm_hari']:.1f} mm/hari{kat_txt}")
        if _ada(r.get("suhu_c")):
            baris.append(f"Suhu: {r['suhu_c']:.1f} °C")
        if _ada(r.get("kelembaban_persen")):
            baris.append(f"Kelembaban: {r['kelembaban_persen']:.0f} %")
        if _ada(r.get("kecepatan_angin_kmh")):
            baris.append(f"Angin: {r['kecepatan_angin_kmh']:.1f} km/jam")
    return "<br>".join(baris)


def _batas(rata_v: float, minimum: float) -> float:
    return max(minimum, 0.10 * abs(rata_v))


def bandingkan(nilai: float, rata: float, selisih_min: float) -> str:
    """'di atas' / 'di bawah' / 'setara' dibanding rata-rata."""
    if not (_ada(nilai) and _ada(rata)):
        return "tidak diketahui"
    if nilai > rata + selisih_min:
        return "di atas"
    if nilai < rata - selisih_min:
        return "di bawah"
    return "setara"


def posisi_meteo(m, rata) -> dict:
    """Posisi tiap parameter meteorologi kecamatan terhadap rata-rata
    seluruh kecamatan aktif."""
    return {
        "hujan": bandingkan(m["curah_hujan_mm_hari"], rata["curah_hujan_mm_hari"], _batas(rata["curah_hujan_mm_hari"], 1.0)),
        "suhu": bandingkan(m["suhu_c"], rata["suhu_c"], 0.5),
        "lembab": bandingkan(m["kelembaban_persen"], rata["kelembaban_persen"], 2.0),
        "angin": bandingkan(m["kecepatan_angin_kmh"], rata["kecepatan_angin_kmh"], _batas(rata["kecepatan_angin_kmh"], 1.0)),
    }


def kalimat_per_jenis(jenis: str, jumlah: int, pos: dict) -> str:
    """Satu kalimat interpretasi untuk satu jenis bencana."""
    pemicu = PEMICU_METEO.get(jenis)
    if pemicu == "hujan":
        if pos["hujan"] == "di atas":
            return (f"**{jenis}** ({jumlah} kejadian): curah hujan kecamatan ini di atas rata-rata, "
                    "sejalan dengan hujan sebagai pemicu utama jenis bencana ini.")
        if pos["hujan"] == "di bawah":
            return (f"**{jenis}** ({jumlah} kejadian): curah hujan rata-rata kecamatan ini di bawah rata-rata, "
                    "sehingga kejadiannya kemungkinan lebih dipengaruhi faktor lokal (topografi, tata guna lahan, "
                    "drainase) atau hujan ekstrem sesaat yang tidak tertangkap rata-rata.")
        return (f"**{jenis}** ({jumlah} kejadian): curah hujan kecamatan ini setara rata-rata; hubungannya "
                "dengan kejadian belum tampak menonjol dari data rata-rata.")
    if pemicu == "angin":
        if pos["angin"] == "di atas":
            return (f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata kecamatan ini di atas rata-rata, "
                    "sejalan dengan kejadian angin kencang.")
        if pos["angin"] == "di bawah":
            return (f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata kecamatan ini di bawah rata-rata; "
                    "angin kencang biasanya bersifat sesaat (mis. saat hujan lebat) sehingga tidak tampak pada rata-rata.")
        return (f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata setara rata-rata kecamatan lain.")
    if pemicu == "kering":
        ciri = []
        if pos["hujan"] == "di bawah":
            ciri.append("curah hujan di bawah rata-rata")
        if pos["suhu"] == "di atas":
            ciri.append("suhu di atas rata-rata")
        if pos["lembab"] == "di bawah":
            ciri.append("kelembaban di bawah rata-rata")
        if ciri:
            return (f"**{jenis}** ({jumlah} kejadian): kondisi kecamatan ini cenderung kering ("
                    + ", ".join(ciri) + "), sejalan dengan jenis bencana ini.")
        return (f"**{jenis}** ({jumlah} kejadian): kondisi kecamatan ini belum menunjukkan ciri kering "
                "yang menonjol dibanding kecamatan lain.")
    return f"**{jenis}** ({jumlah} kejadian): jenis bencana ini tidak dikaitkan langsung dengan parameter cuaca."


def susun_interpretasi(df_kec, nama_kec, m, rata, rank, total) -> list:
    """Daftar kalimat markdown. `m` = baris meteo kecamatan (atau None bila
    meteo belum diunggah), `rata` = rata-rata meteo seluruh kecamatan aktif,
    `rank` = peringkat curah hujan kecamatan (1 = tertinggi)."""
    out = []
    n = len(df_kec)
    jenis_hit = df_kec["jenis_bencana"].value_counts()
    top = ", ".join(f"{j} ({c})" for j, c in jenis_hit.head(3).items())
    out.append(f"Kecamatan **{nama_kec}** mencatat **{n} kejadian** pada periode/filter terpilih. Terbanyak: {top}.")

    if m is None:
        out.append("Data meteorologi belum diunggah, sehingga hubungan dengan cuaca belum bisa diinterpretasikan.")
        return out

    out.append(
        f"Meteorologi rata-rata kecamatan: curah hujan {_fmt(m['curah_hujan_mm_hari'])} mm/hari "
        f"({m['kategori_intensitas']}), suhu {_fmt(m['suhu_c'])} °C, kelembaban {_fmt(m['kelembaban_persen'], 0)}%, "
        f"angin {_fmt(m['kecepatan_angin_kmh'])} km/jam."
    )
    if rank is not None:
        out.append(f"Curah hujan kecamatan ini peringkat **{rank} dari {total}** kecamatan pada data meteorologi (1 = tertinggi).")

    pos = posisi_meteo(m, rata)
    for jenis, c in jenis_hit.items():
        out.append(kalimat_per_jenis(jenis, int(c), pos))

    out.append("*Catatan: nilai meteorologi adalah rata-rata per kecamatan dari file yang diunggah, bukan nilai "
               "pada hari kejadian, dan perbandingannya bersifat deskriptif — bukan bukti sebab-akibat. "
               "Untuk analisis yang lebih tajam gunakan data harian yang dicocokkan dengan tanggal kejadian.*")
    return out



# ---------------------------------------------------------------------------
# 4. PEMUATAN DATA KEJADIAN BENCANA
# ---------------------------------------------------------------------------


def _cari_baris_header(uploaded_file):
    """Mencari indeks baris header pada CSV format BPBD (melewati baris
    judul di baris pertama bila ada). Header dikenali dari keberadaan
    kolom KECAMATAN dan BANJIR pada baris yang sama."""
    uploaded_file.seek(0)
    preview = pd.read_csv(uploaded_file, header=None, nrows=5, dtype=str)
    for i in range(len(preview)):
        nilai_baris = set(str(v).strip().upper() for v in preview.iloc[i].tolist())
        if "KECAMATAN" in nilai_baris and "BANJIR" in nilai_baris:
            return i
    return None


def _parse_format_bpbd(uploaded_file):
    """Mem-parse CSV format asli BPBD Kabupaten Bogor. Mengembalikan
    None kalau file tidak cocok format ini (supaya load_data() bisa
    mencoba format lain).

    Hasilnya membawa kolom bantu `_dampak_score` (skor dampak mentah)
    supaya load_data() bisa menghitung ulang `keparahan` dengan skala
    gabungan kalau ada lebih dari satu file."""
    header_idx = _cari_baris_header(uploaded_file)
    if header_idx is None:
        return None

    uploaded_file.seek(0)
    df_raw = pd.read_csv(uploaded_file, skiprows=header_idx, header=0, low_memory=False)
    df_raw.columns = [str(c).strip() for c in df_raw.columns]
    col_lookup = {c.upper(): c for c in df_raw.columns}

    if "KECAMATAN" not in col_lookup or "TANGGAL KEJADIAN" not in col_lookup:
        return None

    def col_num(name):
        key = name.strip().upper()
        if key in col_lookup:
            return pd.to_numeric(df_raw[col_lookup[key]], errors="coerce").fillna(0)
        return pd.Series(0, index=df_raw.index)

    # --- jenis bencana dari 8 kolom biner ---
    ind_df = pd.DataFrame(index=df_raw.index)
    for raw_key, display in TYPE_COLUMN_MAP.items():
        if raw_key in col_lookup:
            ind_df[display] = pd.to_numeric(df_raw[col_lookup[raw_key]], errors="coerce").fillna(0)
    if ind_df.shape[1] == 0:
        return None  # tidak ada satupun kolom jenis bencana ditemukan -> bukan format ini
    has_any = ind_df.sum(axis=1) > 0
    jenis = ind_df.idxmax(axis=1).where(has_any, "Tidak Diketahui")

    # --- tanggal (format M/D/YYYY, dengan fallback parser umum) ---
    tanggal_col = col_lookup["TANGGAL KEJADIAN"]
    tanggal = pd.to_datetime(df_raw[tanggal_col], format="%m/%d/%Y", errors="coerce")
    mask_gagal = tanggal.isna() & df_raw[tanggal_col].notna()
    if mask_gagal.any():
        tanggal.loc[mask_gagal] = pd.to_datetime(df_raw.loc[mask_gagal, tanggal_col], errors="coerce")

    # --- koordinat ---
    lon_col = col_lookup.get("LONGITUDE")
    lat_col = col_lookup.get("LATITUDE")
    lon_parsed = df_raw[lon_col].apply(lambda v: parse_koordinat(v, "lon")) if lon_col else pd.Series(np.nan, index=df_raw.index)
    lat_parsed = df_raw[lat_col].apply(lambda v: parse_koordinat(v, "lat")) if lat_col else pd.Series(np.nan, index=df_raw.index)
    tidak_valid = lon_parsed.isna() | lat_parsed.isna()
    lon_parsed[tidak_valid] = np.nan
    lat_parsed[tidak_valid] = np.nan

    # --- dampak: korban & rumah ---
    meninggal = col_num("MENINGGAL DUNIA (JIWA)")
    luka_berat = col_num("LUKA BERAT (JIWA)")
    luka_sedang = col_num("LUKA SEDANG (JIWA)")
    luka_ringan = col_num("LUKA RINGAN (JIWA)")
    mengungsi_jiwa = col_num("MENGUNGSI (JIWA)")
    rumah_ringan = col_num("RUMAH RUSAK RINGAN")
    rumah_sedang = col_num("RUMAH RUSAK SEDANG")
    rumah_berat = col_num("RUMAH RUSAK BERAT")
    rumah_terancam = col_num("RUMAH TERANCAM")
    rumah_terendam = col_num("RUMAH TERENDAM")
    rumah_terdampak = rumah_ringan + rumah_sedang + rumah_berat + rumah_terancam + rumah_terendam

    # --- keparahan: proksi 1-5 dari kombinasi dampak (lihat catatan di atas file) ---
    dampak_score = (
        meninggal * 5 + luka_berat * 3 + luka_sedang * 2 + luka_ringan * 1
        + rumah_berat * 2 + rumah_sedang * 1 + rumah_ringan * 0.5
        + rumah_terendam * 0.5 + rumah_terancam * 0.3
        + mengungsi_jiwa * 0.02
    )
    max_score = dampak_score.max()
    if max_score > 0:
        keparahan = (1 + 4 * np.log1p(dampak_score) / np.log1p(max_score)).clip(1, 5)
    else:
        keparahan = pd.Series(1.0, index=df_raw.index)

    # --- status (normalisasi + perbaikan salah ketik umum) ---
    status_key = "STATUS KEADAAN DARURAT BENCANA"
    if status_key in col_lookup:
        status = df_raw[col_lookup[status_key]].fillna("Tidak Diketahui").astype(str).str.strip().str.upper()
        status = status.replace({"TANGGAP DARUAT": "TANGGAP DARURAT", "": "TIDAK DIKETAHUI"})
        status = status.str.title()
    else:
        status = pd.Series("Tidak Diketahui", index=df_raw.index)

    hasil = pd.DataFrame(
        {
            "tanggal": tanggal,
            "jenis_bencana": jenis,
            "kecamatan": df_raw[col_lookup["KECAMATAN"]].astype(str).str.strip(),
            "lat": lat_parsed,
            "lon": lon_parsed,
            "meninggal": meninggal.astype(int),
            "mengungsi": mengungsi_jiwa.astype(int),
            "rumah_terdampak": rumah_terdampak.astype(int),
            # --- kolom dampak rinci, dipakai tab "Peta Interaktif" ---
            "luka": (luka_berat + luka_sedang + luka_ringan).astype(int),
            "penyintas": col_num("PENYINTAS (JIWA)").astype(int),
            "rumah_rr": rumah_ringan.astype(int),
            "rumah_rs": rumah_sedang.astype(int),
            "rumah_rb": rumah_berat.astype(int),
            "rumah_terendam": rumah_terendam.astype(int),
            "rumah_terancam": rumah_terancam.astype(int),
            "fas_pendidikan": (col_num("SARANA PENDIDIKAN") + col_num("PONPES/MT/MD")).astype(int),
            "fas_ibadah": col_num("SARANA IBADAH").astype(int),
            "fas_lain": (col_num("SARANA PEMERINTAH") + col_num("SARANA EKONOMI") + col_num("FASUM/FASOS")).astype(int),
            "infra_jalan": col_num("JALAN").astype(int),
            "infra_jembatan": col_num("JEMBATAN").astype(int),
            "infra_lain": (col_num("TURAP/TPT") + col_num("PENGAIRAN")).astype(int),
            "keparahan": keparahan.round(1),
            "status": status,
            "_dampak_score": dampak_score,
        }
    )
    hasil = hasil.dropna(subset=["tanggal", "kecamatan"])
    hasil = isi_koordinat_otomatis(hasil)
    return hasil


def _parse_format_sederhana(uploaded_file):
    """Mem-parse CSV format sederhana (skema lama): tanggal, jenis_bencana,
    kecamatan wajib ada; lat/lon dan kolom dampak opsional."""
    uploaded_file.seek(0)
    try:
        df_csv = pd.read_csv(uploaded_file, parse_dates=["tanggal"])
    except (ValueError, KeyError):
        return None
    if not {"tanggal", "jenis_bencana", "kecamatan"}.issubset(df_csv.columns):
        return None

    df_csv = isi_koordinat_otomatis(df_csv)
    for kol, default in [
        ("meninggal", 0), ("mengungsi", 0), ("rumah_terdampak", 0),
        ("keparahan", 2.5), ("status", "Tidak Diketahui"),
    ]:
        if kol not in df_csv.columns:
            df_csv[kol] = default
    return df_csv


def load_data(uploaded_files) -> pd.DataFrame:
    """Titik masuk data kejadian bencana. `uploaded_files` adalah daftar
    file CSV (boleh kosong, satu file, banyak file, atau isi satu folder).
    Tiap file:
    1) dicoba sebagai format asli BPBD Kabupaten Bogor,
    2) kalau gagal, dicoba sebagai format sederhana,
    3) kalau keduanya gagal, dilewati (dengan pesan di sidebar).
    Semua file yang berhasil dibaca digabung jadi satu tabel. Untuk data
    format BPBD, `keparahan` dihitung ulang dengan skala GABUNGAN seluruh
    file, supaya nilainya sebanding antar-file (mis. antar-bulan).
    Kalau tidak ada file, atau tidak satu pun dikenali, dashboard memakai
    data simulasi."""
    if not uploaded_files:
        return generate_dummy_data()

    bagian = []
    dilewati = []
    for f in uploaded_files:
        hasil = None
        try:
            hasil = _parse_format_bpbd(f)
            if hasil is None or len(hasil) == 0:
                hasil = _parse_format_sederhana(f)
        except Exception:
            hasil = None
        if hasil is None or len(hasil) == 0:
            dilewati.append(f.name)
            continue
        bagian.append(hasil)

    if dilewati:
        st.sidebar.warning(
            "File kejadian bencana berikut formatnya tidak dikenali sehingga dilewati: "
            + ", ".join(dilewati)
        )
    if not bagian:
        st.sidebar.error(
            "Tidak ada file kejadian bencana yang formatnya dikenali. Pastikan file "
            "memakai format laporan BPBD Kabupaten Bogor, atau skema sederhana (kolom "
            "tanggal, jenis_bencana, kecamatan). Menampilkan data simulasi sementara."
        )
        return generate_dummy_data()

    gabungan = pd.concat(bagian, ignore_index=True)

    if "_dampak_score" in gabungan.columns:
        skor = gabungan["_dampak_score"]
        ada = skor.notna()
        if ada.any():
            maks = skor[ada].max()
            if maks > 0:
                gabungan.loc[ada, "keparahan"] = (
                    (1 + 4 * np.log1p(skor[ada]) / np.log1p(maks)).clip(1, 5).round(1)
                )
            else:
                gabungan.loc[ada, "keparahan"] = 1.0
        gabungan = gabungan.drop(columns=["_dampak_score"])

    return gabungan.sort_values("tanggal", ascending=False).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 5. SIDEBAR: UNGGAH FILE, OVERRIDE KECAMATAN, IRISAN KECAMATAN AKTIF, FILTER
# ---------------------------------------------------------------------------

BANTUAN_BENCANA = (
    "Mendukung format asli laporan BPBD Kabupaten Bogor (terdeteksi otomatis) maupun "
    "format sederhana (kolom tanggal, jenis_bencana, kecamatan). Boleh lebih dari satu "
    "file (mis. satu file per bulan) — semuanya digabung. Kosongkan untuk memakai "
    "data simulasi."
)

BANTUAN_METEO = (
    "FORMAT HARIAN (mis. ERA5/CHIRPS): kolom pertama date, kolom lainnya nama kecamatan, "
    "satu file = satu parameter. Parameter dikenali dari NAMA FILE: Curah_Hujan.csv, "
    "Suhu_Udara.csv, Kelembaban.csv, Kecepatan_Angin.csv (angin dianggap m/s, otomatis "
    "dikonversi ke km/jam). File Excel (.xlsx) dengan satu sheet per parameter juga bisa "
    "(dikenali dari nama sheet). Nilai dirata-ratakan seluruh periode. "
    "FORMAT LAIN: tiap file boleh berisi satu kecamatan (nama kecamatan dikenali dari nama "
    "filenya, mis. \"cibinong.csv\", atau dari kolom kecamatan di dalam file) atau "
    "beberapa kecamatan sekaligus (butuh kolom kecamatan). Nama kolom fleksibel: "
    "\"curah hujan\", \"ch\", \"rr\", \"curah_hujan_mm_hari\" semua dikenali. "
    "Pemisah kolom (koma/titik koma) dan format angka desimal (titik/koma) "
    "terdeteksi otomatis. Kecamatan yang tidak tercakup di data meteorologi "
    "tidak akan tampil di dashboard."
)


def widget_unggah_csv(kunci, label_mode, label_file, label_folder, label_cadangan, bantuan, tipe=None):
    """Widget sidebar untuk mengunggah data CSV dengan DUA pilihan cara:
    'Pilih file CSV' (satu atau banyak file sekaligus) atau 'Pilih folder'
    (semua CSV di dalam satu folder). Dipakai sama persis untuk data
    kejadian bencana dan data meteorologi.

    Mode "directory" pada st.file_uploader membuka dialog pilih-folder dan
    hanya bisa memilih folder (bukan file satuan), makanya dibuat dua mode
    terpisah lewat radio. Mengembalikan daftar file (kosong kalau belum
    ada yang diunggah). `tipe` = daftar ekstensi yang diterima (default csv)."""
    tipe = tipe or ["csv"]
    mode = st.radio(
        label_mode,
        ["Pilih file CSV", "Pilih folder"],
        horizontal=True,
        key=f"mode_unggah_{kunci}",
    )
    if mode == "Pilih folder":
        try:
            files = st.file_uploader(
                label_folder,
                type=tipe,
                accept_multiple_files="directory",
                key=f"{kunci}_folder",
                help="Pilih SATU FOLDER; semua file CSV di dalamnya ikut terunggah. " + bantuan,
            )
        except Exception:
            st.warning(
                "Versi Streamlit ini belum mendukung unggah folder. Pilih beberapa "
                "file CSV sekaligus di bawah ini."
            )
            files = st.file_uploader(
                label_cadangan,
                type=tipe,
                accept_multiple_files=True,
                key=f"{kunci}_file_cadangan",
                help=bantuan,
            )
    else:
        files = st.file_uploader(
            label_file,
            type=tipe,
            accept_multiple_files=True,
            key=f"{kunci}_file",
            help=bantuan,
        )
    return files or []


with st.sidebar:
    st.markdown("### Pengaturan Data")

    uploaded_bencana_files = widget_unggah_csv(
        "bencana",
        label_mode="Cara unggah data kejadian bencana",
        label_file="Unggah CSV data kejadian bencana (boleh lebih dari satu file — mis. satu per bulan)",
        label_folder="Unggah folder berisi CSV data kejadian bencana",
        label_cadangan="Unggah CSV data kejadian bencana (boleh lebih dari satu file)",
        bantuan=BANTUAN_BENCANA,
    )

    st.markdown("---")

    uploaded_meteo_files = widget_unggah_csv(
        "meteo",
        label_mode="Cara unggah data meteorologi",
        label_file="Unggah file data meteorologi (CSV/Excel, boleh banyak file — mis. satu per parameter)",
        label_folder="Unggah folder berisi file data meteorologi (CSV/Excel)",
        label_cadangan="Unggah file data meteorologi (CSV/Excel, boleh banyak file)",
        bantuan=BANTUAN_METEO,
        tipe=["csv", "xlsx"],
    )

    ada_data_bencana = len(uploaded_bencana_files) > 0
    ada_data_meteo = len(uploaded_meteo_files) > 0

    kecamatan_override_map = {}
    if uploaded_meteo_files:
        file_perlu_override = [f for f in uploaded_meteo_files if _perlu_pilih_manual_kecamatan(f)]
        if file_perlu_override:
            st.caption("Nama kecamatan tidak terbaca otomatis untuk file berikut — pilih manual:")
            for f in file_perlu_override:
                pilihan = st.selectbox(
                    f"Kecamatan untuk `{f.name}`",
                    [k["n"] for k in KECAMATAN_BOGOR],
                    key=f"override_kec_{f.name}",
                )
                kecamatan_override_map[f.name] = pilihan

    st.markdown("---")
    st.markdown("### Filter")

    df_all = load_data(uploaded_bencana_files)

    if uploaded_meteo_files:
        df_meteo_real, pesan_meteo = load_meteo_data_multi(uploaded_meteo_files, kecamatan_override_map)
        for p in pesan_meteo:
            st.warning(p)
        if df_meteo_real.empty:
            st.error(
                "Tidak ada data meteorologi valid yang bisa dipakai dari file yang "
                "diunggah. Memakai data simulasi penuh untuk 40 kecamatan."
            )
            df_meteo = generate_meteo_data()
            meteo_dari_file = False
        else:
            df_meteo = df_meteo_real
            meteo_dari_file = True
    else:
        df_meteo = generate_meteo_data()
        meteo_dari_file = False

    # --- irisan kecamatan: hanya tampilkan kecamatan yang punya data
    # kejadian bencana DAN data meteorologi sekaligus ---
    kecamatan_bencana_set = set(df_all["kecamatan"].unique())
    kecamatan_meteo_set = set(df_meteo["kecamatan"].unique())
    kecamatan_aktif = sorted(kecamatan_bencana_set & kecamatan_meteo_set)

    if meteo_dari_file:
        hanya_bencana = sorted(kecamatan_bencana_set - kecamatan_meteo_set)
        hanya_meteo = sorted(kecamatan_meteo_set - kecamatan_bencana_set)
        if hanya_bencana:
            st.info(
                f"{len(hanya_bencana)} kecamatan punya data kejadian bencana tapi belum "
                "ada data meteorologinya, sehingga tidak ditampilkan: " + ", ".join(hanya_bencana)
            )
        if hanya_meteo:
            st.info(
                f"{len(hanya_meteo)} kecamatan di data meteorologi tidak punya data "
                "kejadian bencana yang cocok, sehingga tidak ditampilkan: " + ", ".join(hanya_meteo)
            )
        st.caption(f"✅ {len(kecamatan_aktif)} kecamatan aktif: data lengkap (bencana + meteorologi).")

    df_all = df_all[df_all["kecamatan"].isin(kecamatan_aktif)].reset_index(drop=True)
    df_meteo = df_meteo[df_meteo["kecamatan"].isin(kecamatan_aktif)].reset_index(drop=True)

    tahun_opsi = sorted(df_all["tanggal"].dt.year.unique(), reverse=True) if not df_all.empty else []
    tahun_pilih = st.multiselect("Tahun", tahun_opsi, default=tahun_opsi)

    NAMA_BULAN = {
        1: "Januari", 2: "Februari", 3: "Maret", 4: "April", 5: "Mei", 6: "Juni",
        7: "Juli", 8: "Agustus", 9: "September", 10: "Oktober", 11: "November", 12: "Desember",
    }
    # Opsi bulan hanya diambil dari data pada tahun yang sedang dipilih, supaya
    # daftar bulannya relevan (mis. kalau data 2026 baru sampai September,
    # bulan Oktober-Desember tidak muncul di daftar).
    df_untuk_opsi_bulan = df_all[df_all["tanggal"].dt.year.isin(tahun_pilih)] if tahun_pilih else df_all
    bulan_angka_tersedia = sorted(df_untuk_opsi_bulan["tanggal"].dt.month.unique())
    bulan_opsi = [NAMA_BULAN[b] for b in bulan_angka_tersedia]
    bulan_pilih_nama = st.multiselect(
        "Bulan", bulan_opsi, default=[], placeholder="Semua bulan"
    )
    NAMA_KE_ANGKA_BULAN = {v: k for k, v in NAMA_BULAN.items()}
    bulan_pilih_angka = [NAMA_KE_ANGKA_BULAN[b] for b in bulan_pilih_nama]

    jenis_opsi = sorted(df_all["jenis_bencana"].unique())
    jenis_pilih = st.multiselect("Jenis bencana", jenis_opsi, default=jenis_opsi)

    kecamatan_opsi = sorted(df_all["kecamatan"].unique())
    kecamatan_pilih = st.multiselect(
        "Kecamatan", kecamatan_opsi, default=[], placeholder="Semua kecamatan"
    )

    st.markdown("---")
    st.caption(
        "Prototipe untuk Departemen Geofisika dan Meteorologi, IPB "
        "University. Cakupan: Kabupaten Bogor."
    )

if not kecamatan_aktif:
    st.error(
        "Tidak ada kecamatan yang punya data kejadian bencana DAN data meteorologi "
        "sekaligus, sehingga dashboard tidak bisa ditampilkan. Periksa kecocokan nama "
        "kecamatan antara file kejadian bencana dan file meteorologi di sidebar "
        "(atau kosongkan salah satunya untuk memakai data simulasi)."
    )
    st.stop()

df = df_all[df_all["tanggal"].dt.year.isin(tahun_pilih) & df_all["jenis_bencana"].isin(jenis_pilih)]
if bulan_pilih_angka:
    df = df[df["tanggal"].dt.month.isin(bulan_pilih_angka)]
if kecamatan_pilih:
    df = df[df["kecamatan"].isin(kecamatan_pilih)]

df_risk = compute_risk_index(df, df_meteo, kecamatan_aktif)


# ---------------------------------------------------------------------------
# 5.5 BAR LOGO (kanan atas, sejajar tab), HALAMAN HOME & PETA ANALISIS 2026
# ---------------------------------------------------------------------------


def html_logo_bar() -> str:
    """Membuat bar logo (IPB, BPBD, BMKG) sebagai HTML dengan gambar
    ter-embed base64, supaya bisa diposisikan lewat CSS di ujung kanan
    sejajar tombol tab. Logo yang filenya belum ada dilewati. File logo
    dicari di folder LOGO_DIR (logo_ipb, logo_bpbd, logo_bmkg; format
    png/jpg/jpeg)."""
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}
    img_tags = []
    for label, nama_file in [
        ("IPB University", "logo_ipb"),
        ("BPBD Kab. Bogor", "logo_bpbd"),
        ("BMKG", "logo_bmkg"),
    ]:
        for ext in ["png", "jpg", "jpeg"]:
            path = os.path.join(LOGO_DIR, f"{nama_file}.{ext}")
            if os.path.exists(path):
                with open(path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode()
                img_tags.append(f'<img src="data:{mime[ext]};base64,{b64}" alt="{label}" title="{label}">')
                break
    if not img_tags:
        return ""
    return f'<div class="logo-bar">{"".join(img_tags)}</div>'


_logo_html = html_logo_bar()
if _logo_html:
    st.markdown(_logo_html, unsafe_allow_html=True)


# --- Isi yang bisa kamu ubah sendiri untuk halaman Home ---
TIM_PENYUSUN = []  # isi nama penyusun, mis. ["Nama Lengkap 1", "Nama Lengkap 2"]; kosong = bagian ini disembunyikan
KONTAK_EMAIL = ""  # opsional, mis. "nama@email.com"; kosong = tidak ditampilkan


def halaman_home(df_data, kecamatan_aktif, ada_data_bencana, ada_data_meteo):
    """Halaman beranda: pengantar, latar belakang, tujuan, fitur, cara
    pakai, sekilas data, sumber data & metode, FAQ, batasan, dan tentang
    penyusun. Teksnya sengaja dibuat sederhana dan mudah diubah."""
    bulan_singkat = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

    # --- Hero ---
    st.markdown(
        f"""
<div class="hero">
  <div class="hero-kicker">Departemen Geofisika dan Meteorologi · IPB University</div>
  <div class="hero-title">Dashboard Pemantauan Bencana<br>Kabupaten Bogor</div>
  <div class="hero-sub">Menghubungkan data kejadian bencana dengan kondisi meteorologi
  per kecamatan, untuk membantu melihat di mana bencana sering terjadi dan
  kaitannya dengan kondisi cuaca.</div>
  <div class="hero-chips">
    <span>{len(KECAMATAN_BOGOR)} kecamatan</span>
    <span>{len(TYPE_COLUMN_MAP)} jenis bencana</span>
    <span>Peta analisis 2026</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
    st.caption("Gunakan menu di sidebar untuk mengunggah data dan mengatur filter, lalu buka tab **Dashboard Utama**, **Peta Interaktif**, atau **Peta Analisis 2026**.")

    # --- Latar belakang ---
    st.markdown("### Latar belakang")
    kiri, kanan = st.columns([1.4, 1])
    with kiri:
        st.markdown(
            """
Kabupaten Bogor terdiri dari 40 kecamatan dengan kondisi wilayah yang beragam,
dari dataran rendah di utara hingga kawasan pegunungan di selatan, dan dikenal
memiliki curah hujan yang tinggi. Kondisi ini membuat wilayahnya rentan
terhadap berbagai bencana, terutama bencana hidrometeorologi seperti banjir,
tanah longsor, angin kencang, dan kekeringan.

Cuaca dan iklim sangat memengaruhi terjadinya bencana-bencana tersebut.
Parameter seperti curah hujan, kelembapan, suhu udara, dan kecepatan angin
dapat memicu atau memperparah kejadian bencana. Karena itu, memahami hubungan
antara kondisi meteorologi dan kejadian bencana penting untuk mengenali potensi
bencana lebih awal dan merencanakan mitigasi.

Dashboard ini dikembangkan oleh mahasiswa Departemen Geofisika dan Meteorologi
IPB University sebagai prototipe alat bantu untuk memantau dan menganalisis
kejadian bencana di Kabupaten Bogor secara lebih mudah dan berbasis data.
"""
        )
    with kanan:
        with st.container(border=True):
            st.markdown("**Tujuan**")
            st.markdown(
                "- Menampilkan sebaran kejadian bencana per jenis, waktu, dan kecamatan.\n"
                "- Melihat kaitan kondisi meteorologi dengan kejadian bencana di tiap kecamatan.\n"
                "- Menyajikan indeks risiko sederhana untuk membandingkan antar-kecamatan.\n"
                "- Menyediakan peta hasil analisis multi-bencana tahun 2026, per bulan (Januari–Agustus)."
            )

    # --- Fitur ---
    st.markdown("### Yang bisa dilihat di dashboard")
    fitur = [
        ("Sebaran kejadian", "Peta titik kejadian per jenis bencana, dengan ukuran titik sesuai indeks keparahan."),
        ("Tren & komposisi", "Jumlah kejadian per bulan, komposisi jenis bencana, dan kecamatan dengan kejadian terbanyak."),
        ("Meteorologi di titik kejadian", "Arahkan kursor ke titik bencana untuk melihat jenis, tanggal, kecamatan, dan meteorologinya."),
        ("Peta analisis 2026", "Peta multi-bencana hasil analisis yang sudah disiapkan terpisah, dipilih per bulan (Januari–Agustus)."),
    ]
    for kolom, (judul, isi) in zip(st.columns(len(fitur)), fitur):
        with kolom:
            with st.container(border=True):
                st.markdown(f"**{judul}**")
                st.caption(isi)

    # --- Cara menggunakan ---
    st.markdown("### Cara menggunakan")
    st.markdown(
        """
1. **Siapkan data.** Di sidebar, unggah CSV kejadian bencana (format laporan BPBD Kabupaten Bogor)
   dan CSV meteorologi. Bisa satu file, beberapa file, atau satu folder. Tanpa unggahan, dashboard
   menampilkan data simulasi sebagai contoh.
2. **Atur filter.** Pilih tahun, bulan, jenis bencana, dan kecamatan di sidebar.
3. **Baca hasilnya.** Buka tab **Dashboard Utama**: arahkan kursor ke titik di peta untuk melihat info kejadian dan meteorologi kecamatan, lalu baca interpretasi di bawah peta, tren, dan indikator meteorologi.
4. **Lihat peta interaktif dan peta analisis.** Tab **Peta Interaktif** menampilkan peta kejadian per kecamatan (klik kecamatan untuk fokus); tab **Peta Analisis 2026** dan pilih bulannya (Januari–Agustus).
"""
    )

    # --- Sekilas data ---
    st.markdown("### Sekilas data")
    if ada_data_bencana:
        st.caption("Ringkasan seluruh periode dari file kejadian bencana yang diunggah (hanya kecamatan yang datanya lengkap).")
    else:
        st.caption("Ringkasan data simulasi (contoh). Unggah CSV kejadian bencana di sidebar untuk melihat data sebenarnya.")
    if len(df_data) > 0:
        tgl_min, tgl_max = df_data["tanggal"].min(), df_data["tanggal"].max()
        periode = f"{bulan_singkat[tgl_min.month - 1]} {tgl_min.year} – {bulan_singkat[tgl_max.month - 1]} {tgl_max.year}"
        jenis_top = df_data["jenis_bencana"].value_counts().idxmax()
        kec_top = df_data["kecamatan"].value_counts().idxmax()
        stat_items = [
            ("Total kejadian", f"{len(df_data):,}".replace(",", ".")),
            ("Jenis terbanyak", jenis_top),
            ("Kecamatan terbanyak", kec_top),
            ("Periode data", periode),
        ]
        for kolom, (label, value) in zip(st.columns(4), stat_items):
            with kolom:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="mini-stat-card">'
                        f'<div class="mini-stat-label">{label}</div>'
                        f'<div class="mini-stat-value">{value}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

    # --- Sumber data & metode ---
    st.markdown("### Sumber data dan metode")
    m1, m2 = st.columns(2)
    with m1:
        with st.container(border=True):
            st.markdown("**Data yang dipakai**")
            st.markdown(
                "- **Kejadian bencana:** laporan kejadian bencana BPBD Kabupaten Bogor "
                "(jenis, waktu, lokasi, korban, dan rumah terdampak).\n"
                "- **Meteorologi:** curah hujan, suhu, kelembapan, dan kecepatan angin per kecamatan "
                "(diunggah pengguna; tanpa unggahan dipakai data simulasi).\n"
                "- **Peta analisis 2026:** hasil analisis multi-bencana terpisah, per bulan."
            )
    with m2:
        with st.container(border=True):
            st.markdown("**Cara perhitungan**")
            st.markdown(
                "- **Intensitas hujan:** klasifikasi harian BMKG (ringan 5–20, sedang 20–50, "
                "lebat 50–100, sangat lebat di atas 100 mm/hari).\n"
                "- **Keparahan (1–5):** proksi dari korban jiwa, luka, rumah rusak, rumah terdampak, "
                "dan jumlah pengungsi.\n"
                "- **Indeks risiko (0–100):** gabungan jumlah kejadian (45%), rata-rata keparahan (30%), "
                "dan curah hujan (25%)."
            )

    # --- FAQ ---
    st.markdown("### Pertanyaan yang sering diajukan")
    with st.expander("Apa arti ukuran titik di peta sebaran?"):
        st.write(
            "Ukuran titik menunjukkan indeks keparahan, yaitu proksi dari dampak kejadian pada manusia "
            "dan rumah. Ukuran ini bukan luas area bencana: titik besar berarti dampaknya besar, "
            "bukan otomatis areanya luas."
        )
    with st.expander("Apakah indeks risiko ini resmi?"):
        st.write(
            "Bukan. Indeks risiko di dashboard ini adalah komposit sederhana untuk membandingkan "
            "kecamatan. Indeks Risiko Bencana Indonesia (IRBI) resmi dari BNPB disusun per kabupaten/kota "
            "dengan metodologi yang berbeda."
        )
    with st.expander("Mengapa ada kecamatan yang tidak muncul?"):
        st.write(
            "Kalau data meteorologi diunggah, dashboard hanya menampilkan kecamatan yang punya data "
            "kejadian bencana dan data meteorologi sekaligus. Kecamatan yang datanya belum lengkap "
            "disebutkan di sidebar."
        )
    with st.expander("Format data apa yang bisa diunggah?"):
        st.write(
            "Format CSV. Data kejadian bencana bisa berupa laporan BPBD Kabupaten Bogor apa adanya, atau "
            "tabel sederhana dengan kolom tanggal, jenis_bencana, dan kecamatan. Data meteorologi minimal "
            "berisi kecamatan dan curah hujan (nama kolom fleksibel). Semuanya bisa diunggah sebagai satu "
            "file, beberapa file, atau satu folder."
        )
    with st.expander("Apa bedanya tab Dashboard Utama dan Peta Analisis 2026?"):
        st.write(
            "Dashboard Utama digambar otomatis dari data yang kamu unggah dan bisa difilter. Peta Analisis "
            "2026 berisi peta hasil analisis yang sudah disiapkan terpisah, memuat semua jenis bencana, satu peta untuk setiap bulan (Januari–Agustus)."
        )

    # --- Batasan ---
    st.info(
        "**Catatan penting.** Dashboard ini adalah prototipe. Koordinat pusat kecamatan adalah perkiraan, "
        "keparahan dan indeks risiko adalah proksi, dan data meteorologi yang belum diunggah masih berupa "
        "simulasi. Sesuaikan sumber data dan metodologinya sebelum dipakai untuk laporan atau keputusan resmi."
    )

    # --- Tentang penyusun ---
    st.markdown("### Tentang penyusun")
    st.markdown(
        "Dikembangkan oleh mahasiswa **Departemen Geofisika dan Meteorologi, IPB University**. "
        "Instansi dan sumber rujukan terkait: **BPBD Kabupaten Bogor** (data kejadian bencana) dan "
        "**BMKG** (rujukan klasifikasi intensitas hujan dan data meteorologi)."
    )
    if TIM_PENYUSUN:
        st.markdown("**Tim penyusun:**\n" + "\n".join(f"- {nama}" for nama in TIM_PENYUSUN))
    if KONTAK_EMAIL:
        st.markdown(f"**Kontak:** {KONTAK_EMAIL}")

    st.markdown("---")
    st.markdown(
        '<div class="home-footer">© 2026 Departemen Geofisika dan Meteorologi, IPB University · '
        "Prototipe untuk keperluan akademik</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# TAB PETA INTERAKTIF (gaya peta BNPB, khusus Kabupaten Bogor)
# ---------------------------------------------------------------------------
# Peta choropleth per kecamatan + panel angka (jumlah kejadian per jenis,
# dampak korban, kerusakan rumah & fasilitas). Batas kecamatan dibaca dari
# GEO_KECAMATAN_PATH (GeoJSON, sumber GADM v4; nama fitur: "kecamatan").
# Kalau berkas itu tidak ada, peta diganti gelembung di titik tengah kecamatan.

GEO_KECAMATAN_PATH = os.path.join("geo", "kecamatan_kab_bogor.geojson")
PETA_BASEMAP = os.environ.get("PETA_BASEMAP", "carto-positron")  # "open-street-map" juga bisa; "white-bg" = tanpa basemap
_GEO_ALIAS = {"kelapanunggal": "Klapanunggal", "bojonggede": "Bojonggede",
              "rancabungur": "Rancabungur", "tajurhalang": "Tajurhalang"}
JENIS_IKON = {
    "Banjir": "🌊", "Tanah Longsor": "⛰️", "Karhutla": "🔥", "Angin Kencang": "🌪️",
    "Kekeringan": "🏜️", "Gerakan Tanah": "🪨", "Gempa Bumi": "📳", "Non Alam": "🦠",
}
# kelas jumlah kejadian per kecamatan: (batas bawah, batas atas, warna, label)
KELAS_PETA = [
    (0, 0, "#dfe3e3", "0"),
    (1, 25, "#43b02a", "1 – 25"),
    (26, 75, "#f0963e", "26 – 75"),
    (76, 10**9, "#d9261c", "> 75"),
]


def _angka_id(n) -> str:
    return f"{int(round(float(n))):,}".replace(",", ".")


def _jumlah_kolom(sub: pd.DataFrame, kolom: str) -> int:
    return int(pd.to_numeric(sub[kolom], errors="coerce").fillna(0).sum()) if kolom in sub.columns else 0


@st.cache_data(show_spinner=False)
def muat_geojson_kecamatan():
    """Membaca GeoJSON batas kecamatan; nama disamakan dengan KECAMATAN_BOGOR.
    Mengembalikan None kalau berkas tidak ditemukan/rusak."""
    import json
    kandidat = [GEO_KECAMATAN_PATH]
    try:
        kandidat.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), GEO_KECAMATAN_PATH))
    except NameError:
        pass
    for path in kandidat:
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                gj = json.load(fh)
        except Exception:
            continue
        for ft in gj.get("features", []):
            mentah = str(ft.get("properties", {}).get("kecamatan", ""))
            kunci = re.sub(r"[^a-z]", "", mentah.lower())
            nama = _GEO_ALIAS.get(kunci) or _KECAMATAN_NORM_LOOKUP.get(_normalisasi_nama_kecamatan(mentah)) or mentah
            ft["properties"]["kecamatan"] = nama
            ft["id"] = nama
        return gj
    return None


def _kelas_peta(n: int) -> int:
    for i, (lo, hi, _, _) in enumerate(KELAS_PETA):
        if lo <= n <= hi:
            return i
    return len(KELAS_PETA) - 1


def _html_panel_jenis(sub: pd.DataFrame) -> str:
    baris = ""
    for jenis in TYPE_COLUMN_MAP.values():
        n = int((sub["jenis_bencana"] == jenis).sum())
        baris += (f'<div class="bn-row"><span class="ik">{JENIS_IKON.get(jenis, "•")}</span>'
                  f'<span class="no">{_angka_id(n)}</span><span class="nm">{escape(jenis)}</span></div>')
    return f'<div class="bn-card"><div class="bn-title">Jumlah Kejadian<br>per Jenis Bencana</div>{baris}</div>'


def _html_dampak_korban(sub: pd.DataFrame, periode: str) -> str:
    def row(ik, n, label):
        return (f'<div class="bn-row"><span class="ik">{ik}</span><span class="no">{_angka_id(n)}</span>'
                f'<span class="nm">{label}</span></div>')
    isi = (row("⚰️", _jumlah_kolom(sub, "meninggal"), "Meninggal")
           + row("🩹", _jumlah_kolom(sub, "luka"), "Luka-luka")
           + row("🏕️", _jumlah_kolom(sub, "mengungsi"), "Mengungsi (jiwa)")
           + row("👥", _jumlah_kolom(sub, "penyintas"), "Penyintas / terdampak (jiwa)"))
    return (f'<div class="bn-card"><div class="bn-title">Dampak Bencana Alam</div>'
            f'<div class="bn-sub">{escape(periode)}</div>{isi}</div>')


def _html_dampak_kerusakan(sub: pd.DataFrame) -> str:
    def item(label, n):
        return f'<div class="bn-row"><span class="no">{_angka_id(n)}</span><span class="nm">{label}</span></div>'

    def blok(judul, items, total):
        isi = "".join(item(l, n) for l, n in items)
        return (f'<div class="bn-sec"><div class="bn-sec-h">{judul}</div><div class="bn-grid">{isi}</div>'
                f'<div class="bn-tot"><span>Total rusak</span><b>{_angka_id(total)}</b></div></div>')

    rr, rs, rb = (_jumlah_kolom(sub, k) for k in ("rumah_rr", "rumah_rs", "rumah_rb"))
    fp, fi, fl = (_jumlah_kolom(sub, k) for k in ("fas_pendidikan", "fas_ibadah", "fas_lain"))
    ij, im, il = (_jumlah_kolom(sub, k) for k in ("infra_jalan", "infra_jembatan", "infra_lain"))
    html = '<div class="bn-card"><div class="bn-title">Dampak Kerusakan Bencana</div>'
    html += blok("Rumah rusak", [("Rusak ringan", rr), ("Rusak sedang", rs), ("Rusak berat", rb)], rr + rs + rb)
    html += blok("Fasilitas rusak", [("Sarana pendidikan*", fp), ("Sarana ibadah", fi), ("Fasum/fasos & lainnya**", fl)], fp + fi + fl)
    html += blok("Infrastruktur rusak", [("Jalan", ij), ("Jembatan", im), ("Turap & pengairan", il)], ij + im + il)
    html += (f'<div class="bn-sub" style="margin-top:8px;margin-bottom:0">Rumah terendam {_angka_id(_jumlah_kolom(sub, "rumah_terendam"))}'
             f' · Rumah terancam {_angka_id(_jumlah_kolom(sub, "rumah_terancam"))}</div></div>')
    return html


def halaman_peta_interaktif(df_data: pd.DataFrame, kecamatan_aktif):
    st.markdown("## Peta Interaktif Kejadian Bencana — Kabupaten Bogor")
    st.markdown(
        '<p class="dash-caption">Gaya peta BNPB (gis.bnpb.go.id) untuk wilayah Kabupaten Bogor: '
        "warna kecamatan menurut jumlah kejadian; panel di kiri dan di bawah peta mengikuti pilihan "
        "periode, jenis bencana, dan kecamatan.</p>",
        unsafe_allow_html=True,
    )
    if df_data.empty:
        st.info("Belum ada data kejadian bencana.")
        return

    tgl_min, tgl_max = df_data["tanggal"].min().date(), df_data["tanggal"].max().date()
    daftar_kec = sorted(df_data["kecamatan"].unique())
    if st.session_state.get("peta_fokus") not in (["Semua kecamatan"] + daftar_kec):
        st.session_state["peta_fokus"] = "Semua kecamatan"

    f1, f2, f3 = st.columns([1.3, 1, 1])
    rentang = f1.date_input("Periode", value=(tgl_min, tgl_max), min_value=tgl_min, max_value=tgl_max,
                            key="peta_periode", format="DD/MM/YYYY")
    jenis_pilih = f2.selectbox("Jenis bencana", ["Semua jenis"] + list(TYPE_COLUMN_MAP.values()), key="peta_jenis")
    fokus = f3.selectbox("Fokus kecamatan (atau klik pada peta)", ["Semua kecamatan"] + daftar_kec, key="peta_fokus")

    if isinstance(rentang, (list, tuple)) and len(rentang) == 2:
        tgl_a, tgl_b = rentang
    elif isinstance(rentang, (list, tuple)) and len(rentang) == 1:
        tgl_a = tgl_b = rentang[0]
    else:
        tgl_a, tgl_b = tgl_min, tgl_max
    d = df_data[(df_data["tanggal"].dt.date >= tgl_a) & (df_data["tanggal"].dt.date <= tgl_b)]
    if jenis_pilih != "Semua jenis":
        d = d[d["jenis_bencana"] == jenis_pilih]
    sub = d if fokus == "Semua kecamatan" else d[d["kecamatan"] == fokus]
    wilayah = "Kabupaten Bogor" if fokus == "Semua kecamatan" else f"Kecamatan {fokus}"
    periode = f"Periode {tgl_a.strftime('%d/%m/%Y')} – {tgl_b.strftime('%d/%m/%Y')}"

    if len(kecamatan_aktif) < len(KECAMATAN_BOGOR):
        st.markdown(
            f'<div class="proto-note">📌 Data kejadian mencakup <b>{len(kecamatan_aktif)} dari '
            f"{len(KECAMATAN_BOGOR)} kecamatan</b>; kecamatan lain tampil abu-abu (0).</div>",
            unsafe_allow_html=True,
        )

    # --- agregasi per kecamatan ---
    jumlah = d.groupby("kecamatan").size().to_dict()
    per_jenis = d.groupby(["kecamatan", "jenis_bencana"]).size().unstack(fill_value=0)
    meninggal_kec = d.groupby("kecamatan")["meninggal"].sum().to_dict() if "meninggal" in d.columns else {}

    def teks_hover(kec: str) -> str:
        n = int(jumlah.get(kec, 0))
        t = f"<b>Kecamatan {escape(kec)}</b><br>Jumlah kejadian: <b>{_angka_id(n)}</b>"
        if kec in per_jenis.index:
            for jenis, v in per_jenis.loc[kec].sort_values(ascending=False).items():
                if v > 0:
                    t += f"<br>{JENIS_IKON.get(jenis, '•')} {escape(jenis)}: {_angka_id(v)}"
        if meninggal_kec.get(kec, 0):
            t += f"<br>⚰️ Meninggal: {_angka_id(meninggal_kec[kec])}"
        return t

    # Panel (total, jenis, legenda) melayang di atas peta seperti di BNPB, supaya
    # peta selebar halaman. Posisi diatur CSS lewat kunci kontainer "bn_map";
    # di Streamlit lama yang belum mendukung `key`, panel tampil biasa di atas peta.
    try:
        kol_peta = st.container(key="bn_map")
    except TypeError:
        kol_peta = st.container()

    with kol_peta:
        st.markdown(
            '<div class="bn-over bn-over-left">' + _html_panel_jenis(sub) + "</div>"
            f'<div class="bn-over bn-over-total"><div class="bn-card" style="margin:0"><div class="bn-title">'
            f'Jumlah Kejadian Bencana<br>{escape(wilayah)}</div><div class="bn-big">{_angka_id(len(sub))}</div></div></div>',
            unsafe_allow_html=True,
        )
        gj = muat_geojson_kecamatan()
        fig = go.Figure()
        if gj is not None:
            nama_geo = [ft["properties"]["kecamatan"] for ft in gj["features"]]
            z = [_kelas_peta(int(jumlah.get(k, 0))) for k in nama_geo]
            skala = []
            for i, (_, _, warna, _) in enumerate(KELAS_PETA):
                a, b = i / len(KELAS_PETA), (i + 1) / len(KELAS_PETA)
                skala += [[a, warna], [b, warna]]
            fig.add_trace(go.Choroplethmap(
                geojson=gj, locations=nama_geo, z=z, zmin=0, zmax=len(KELAS_PETA) - 0.0001,
                colorscale=skala, showscale=False, featureidkey="id",
                text=[teks_hover(k) for k in nama_geo], hovertemplate="%{text}<extra></extra>",
                marker=dict(opacity=0.72, line=dict(color="#ffffff", width=1)),
                selected=dict(marker=dict(opacity=0.72)), unselected=dict(marker=dict(opacity=0.72)),
                name="Kecamatan",
            ))
            if fokus != "Semua kecamatan" and fokus in nama_geo:
                fig.add_trace(go.Choroplethmap(
                    geojson=gj, locations=[fokus], z=[0], featureidkey="id",
                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                    marker=dict(opacity=1, line=dict(color="#263C92", width=3.5)),
                    hoverinfo="skip", name="Fokus",
                ))
        else:
            st.warning(f"Berkas batas kecamatan `{GEO_KECAMATAN_PATH}` tidak ditemukan; peta ditampilkan sebagai gelembung "
                       "di titik tengah kecamatan. Letakkan berkas GeoJSON itu di samping main.py untuk peta berwarna.")
            lokasi = {k["n"]: (k["lat"], k["lon"]) for k in KECAMATAN_BOGOR}
            ks = [k for k in lokasi]
            fig.add_trace(go.Scattermap(
                lat=[lokasi[k][0] for k in ks], lon=[lokasi[k][1] for k in ks], mode="markers",
                marker=dict(size=[8 + 2.2 * (int(jumlah.get(k, 0)) ** 0.5) for k in ks],
                            color=[KELAS_PETA[_kelas_peta(int(jumlah.get(k, 0)))][2] for k in ks], opacity=0.85),
                text=[teks_hover(k) for k in ks], hovertemplate="%{text}<extra></extra>", name="Kecamatan",
            ))
        fig.update_layout(
            map=dict(style=PETA_BASEMAP, center=dict(lat=MAP_CENTER["lat"], lon=MAP_CENTER["lon"] - 0.18), zoom=9.2),
            margin=dict(l=0, r=0, t=0, b=0), height=640, showlegend=False,
            hoverlabel=dict(align="left"),
        )

        def _klik_peta():
            hasil = st.session_state.get("peta_bnpb_chart")
            try:
                titik = hasil["selection"]["points"]
            except Exception:
                return
            if titik:
                lokasi_klik = titik[0].get("location")
                if lokasi_klik in daftar_kec:
                    st.session_state["peta_fokus"] = lokasi_klik

        try:
            st.plotly_chart(fig, use_container_width=True, key="peta_bnpb_chart",
                            on_select=_klik_peta, selection_mode="points")
        except TypeError:  # Streamlit lama: tanpa fitur klik pada peta
            st.plotly_chart(fig, use_container_width=True)

        legenda = "".join(f'<span><i style="background:{w}"></i>{l}</span>' for _, _, w, l in KELAS_PETA)
        st.markdown(
            f'<div class="bn-over bn-over-legend"><div class="bn-card" style="margin:0"><div class="bn-legend">'
            f"<b>Jumlah kejadian per kecamatan</b>{legenda}</div></div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    b1, b2 = st.columns(2)
    with b1:
        st.markdown(_html_dampak_korban(sub, periode), unsafe_allow_html=True)
    with b2:
        st.markdown(_html_dampak_kerusakan(sub), unsafe_allow_html=True)
    st.caption(
        "Sumber: data laporan kejadian BPBD Kabupaten Bogor yang dimuat di dashboard. Batas kecamatan: GADM v4.0 "
        "(perkiraan, bukan batas resmi). *Termasuk ponpes/MT/MD. **Sarana pemerintah, ekonomi, dan fasum/fasos. "
        "Kolom korban hilang tidak ada pada data laporan sehingga tidak ditampilkan."
    )


# Peta pada bagian ini BUKAN digambar otomatis dari data kejadian di atas,
# melainkan hasil analisis yang sudah disiapkan terpisah (mis. dari QGIS/
# ArcGIS/Kepler.gl) untuk tahun 2026: SATU PETA PER BULAN (Januari-Agustus),
# dan tiap peta memuat SEMUA jenis bencana (multi-bencana). Taruh berkasnya
# di folder PETA_ANALISIS_DIR di samping file dashboard ini, dengan pola nama:
#   peta_multi_bencana_<bulan>_2026.<ekstensi>
#   - <bulan>: huruf kecil, bahasa Indonesia (januari ... agustus)
#   - <ekstensi>: png/jpg/jpeg untuk gambar statis (hasil ekspor peta biasa),
#     atau html untuk peta interaktif (hasil ekspor Folium/Kepler.gl/dst.)
# Contoh nama file yang benar:
#   peta_analisis/peta_multi_bencana_januari_2026.png
#   peta_analisis/peta_multi_bencana_agustus_2026.html

PETA_ANALISIS_DIR = "peta_analisis"
BULAN_PETA_2026 = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus"]


def slug_bulan_peta(nama: str) -> str:
    return nama.strip().lower().replace(" ", "_")


def cari_file_peta(bulan: str):
    """Mencari berkas peta multi-bencana hasil analisis untuk satu bulan.
    Mengembalikan (path, ekstensi) atau (None, None) kalau belum ditemukan."""
    slug = slug_bulan_peta(bulan)
    for ext in ["png", "jpg", "jpeg", "html"]:
        path = os.path.join(PETA_ANALISIS_DIR, f"peta_multi_bencana_{slug}_2026.{ext}")
        if os.path.exists(path):
            return path, ext
    return None, None


tab_home, tab_utama, tab_peta_interaktif, tab_peta_2026 = st.tabs(["Home", "Dashboard Utama", "Peta Interaktif", "Peta Analisis 2026"])

with tab_home:
    halaman_home(df_all, kecamatan_aktif, ada_data_bencana, ada_data_meteo)

with tab_utama:
    # ---------------------------------------------------------------------------
    # 6. HEADER & BARIS KPI
    # ---------------------------------------------------------------------------

    st.markdown("## Pemantauan Bencana — Kabupaten Bogor")
    st.markdown(
        '<p class="dash-caption">Departemen Geofisika dan Meteorologi, IPB '
        "University · cakupan Kabupaten Bogor.</p>",
        unsafe_allow_html=True,
    )
    if not ada_data_bencana or not ada_data_meteo:
        bagian_kurang = []
        if not ada_data_bencana:
            bagian_kurang.append("kejadian bencana")
        if not ada_data_meteo:
            bagian_kurang.append("meteorologi")
        st.markdown(
            '<div class="proto-note">📌 Data ' + " & ".join(bagian_kurang) + " masih "
            "<b>simulasi</b>. Unggah CSV yang sesuai di sidebar untuk melihat data "
            "sebenarnya.</div>",
            unsafe_allow_html=True,
        )
    elif len(kecamatan_aktif) < len(KECAMATAN_BOGOR):
        st.markdown(
            f'<div class="proto-note">📌 Dashboard hanya menampilkan '
            f"<b>{len(kecamatan_aktif)} dari {len(KECAMATAN_BOGOR)} kecamatan</b> — "
            "kecamatan lain belum punya data kejadian bencana <i>dan</i> data "
            "meteorologi sekaligus (lihat catatan di sidebar).</div>",
            unsafe_allow_html=True,
        )

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total kejadian", f"{len(df):,}".replace(",", "."))
    col2.metric("Korban meninggal", f"{int(df['meninggal'].sum()):,}".replace(",", "."))
    col3.metric("Korban mengungsi", f"{int(df['mengungsi'].sum()):,}".replace(",", "."))
    col4.metric("Rumah terdampak", f"{int(df['rumah_terdampak'].sum()):,}".replace(",", "."))
    n_tinggi = int((df_risk["kategori_risiko"] == "Tinggi").sum())
    col5.metric("Kecamatan risiko tinggi", f"{n_tinggi} / {len(kecamatan_aktif)}")

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 7 & 8. PETA SEBARAN + TREN BULANAN
    # ---------------------------------------------------------------------------

    left, right = st.columns([1.55, 1])

    with left:
        st.markdown("#### Sebaran titik kejadian")
        st.caption(
            "Ukuran titik = indeks keparahan relatif kejadian. Peta memakai basemap "
            "OpenStreetMap (butuh koneksi internet). Arahkan kursor ke titik untuk melihat "
            "jenis bencana, tanggal, kecamatan, dan (bila data meteorologi diunggah) meteorologi "
            "rata-rata kecamatannya. Titik tanpa koordinat asli ditempatkan di sekitar "
            "titik tengah kecamatan."
        )

        if meteo_dari_file:
            df_peta = df.merge(
                df_meteo[["kecamatan", "curah_hujan_mm_hari", "kategori_intensitas",
                          "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]],
                on="kecamatan", how="left",
            )
        else:
            df_peta = df.copy()
        df_peta["_hover"] = [teks_hover_titik(r, meteo_dari_file) for _, r in df_peta.iterrows()]

        fig_map = go.Figure()
        for jenis in jenis_opsi:
            sub = df_peta[df_peta["jenis_bencana"] == jenis]
            if sub.empty:
                continue
            fig_map.add_trace(
                go.Scattermap(
                    lat=sub["lat"],
                    lon=sub["lon"],
                    mode="markers",
                    name=jenis,
                    text=sub["_hover"],
                    hoverinfo="text",
                    marker=dict(size=(sub["keparahan"] * 3.2 + 6), color=PALETTE.get(jenis, "#999999"), opacity=0.85),
                )
            )
        fig_map.update_layout(
            map=dict(style="open-street-map", center=MAP_CENTER, zoom=MAP_ZOOM),
            margin=dict(l=0, r=0, t=0, b=0),
            height=420,
            legend=dict(orientation="h", y=-0.03),
        )
        st.plotly_chart(fig_map, use_container_width=True)

        st.markdown("##### Interpretasi kejadian dan meteorologi")
        if df.empty:
            st.info("Tidak ada kejadian pada filter saat ini.")
        else:
            st.caption(
                "Pilih kecamatan untuk membaca kaitan kejadian bencana di kecamatan "
                "tersebut dengan data meteorologinya."
            )
            kec_interp = st.selectbox("Pilih kecamatan", list(df["kecamatan"].value_counts().index), index=0)
            df_kec = df[df["kecamatan"] == kec_interp]
            rata_meteo = df_meteo[KOLOM_METEO_NILAI].mean()
            m_kec = None
            rank_hujan = None
            if meteo_dari_file:
                baris_m = df_meteo[df_meteo["kecamatan"] == kec_interp]
                if len(baris_m):
                    m_kec = baris_m.iloc[0]
                    urut = df_meteo["curah_hujan_mm_hari"].rank(ascending=False, method="min")
                    rank_hujan = int(urut[baris_m.index[0]])
            st.markdown("\n".join(f"- {k}" for k in susun_interpretasi(
                df_kec, kec_interp, m_kec, rata_meteo, rank_hujan, len(df_meteo))))

        st.markdown("#### Tren bulanan")
        st.caption("Jumlah kejadian tercatat per bulan, dipecah menurut jenis.")
        df_trend = df.copy()
        df_trend["bulan"] = df_trend["tanggal"].dt.to_period("M").astype(str)
        trend_agg = df_trend.groupby(["bulan", "jenis_bencana"]).size().reset_index(name="jumlah")
        fig_trend = px.bar(
            trend_agg, x="bulan", y="jumlah", color="jenis_bencana", color_discrete_map=PALETTE,
            labels={"bulan": "", "jumlah": "Jumlah kejadian", "jenis_bencana": "Jenis"},
        )
        fig_trend.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10), legend_title_text="")
        st.plotly_chart(fig_trend, use_container_width=True)

    with right:
        st.markdown("#### Komposisi jenis bencana")
        comp = df["jenis_bencana"].value_counts().reset_index()
        comp.columns = ["jenis_bencana", "jumlah"]
        fig_comp = px.pie(
            comp, names="jenis_bencana", values="jumlah", hole=0.55,
            color="jenis_bencana", color_discrete_map=PALETTE,
        )
        fig_comp.update_layout(height=230, margin=dict(l=10, r=10, t=10, b=10), legend_title_text="")
        st.plotly_chart(fig_comp, use_container_width=True)

        st.markdown("#### Sebaran per kecamatan")
        st.caption("10 kecamatan dengan kejadian terbanyak.")
        kec_rank = df["kecamatan"].value_counts().head(10).sort_values().reset_index()
        kec_rank.columns = ["kecamatan", "jumlah"]
        fig_kec = px.bar(kec_rank, x="jumlah", y="kecamatan", orientation="h", color_discrete_sequence=["#E1863C"])
        fig_kec.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
        st.plotly_chart(fig_kec, use_container_width=True)

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 10. INDIKATOR METEOROLOGI PER KECAMATAN
    # ---------------------------------------------------------------------------

    st.markdown("#### Indikator meteorologi")
    st.caption(
        f"Nilai rata-rata untuk {len(kecamatan_aktif)} kecamatan yang datanya lengkap."
        if meteo_dari_file else
        "Nilai rata-rata seluruh kecamatan (data simulasi)."
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Curah Hujan (mm/hari)", _fmt(df_meteo['curah_hujan_mm_hari'].mean(), 1))
    m2.metric("Suhu (°C)", _fmt(df_meteo['suhu_c'].mean(), 1))
    m3.metric("Kelembaban (%)", _fmt(df_meteo['kelembaban_persen'].mean(), 0))
    m4.metric("Kecepatan Angin (km/jam)", _fmt(df_meteo['kecepatan_angin_kmh'].mean(), 1))

    tab1, tab2 = st.tabs(["Curah hujan per kecamatan", "Tabel indikator lengkap"])

    with tab1:
        meteo_sorted = df_meteo.sort_values("curah_hujan_mm_hari", ascending=True)
        fig_meteo = px.bar(
            meteo_sorted, x="curah_hujan_mm_hari", y="kecamatan", orientation="h",
            color="kategori_intensitas",
            color_discrete_map={
                "Tidak Hujan/Berawan": "#8A96A5", "Ringan": "#3FA79E",
                "Sedang": "#D9A441", "Lebat": "#E1863C", "Sangat Lebat": "#E8543F",
                "Tidak Diketahui": "#5E6B7A",
            },
            labels={"curah_hujan_mm_hari": "Curah hujan (mm/hari)", "kecamatan": "", "kategori_intensitas": "Kategori"},
        )
        fig_meteo.update_layout(
            height=max(220, 36 * len(meteo_sorted)),
            margin=dict(l=10, r=10, t=10, b=10), legend_title_text="",
        )
        st.plotly_chart(fig_meteo, use_container_width=True)

    with tab2:
        tabel_meteo = df_meteo[
            ["kecamatan", "curah_hujan_mm_hari", "kategori_intensitas", "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]
        ].sort_values("curah_hujan_mm_hari", ascending=False)
        tabel_meteo.columns = ["Kecamatan", "Curah Hujan (mm/hari)", "Kategori", "Suhu (°C)", "Kelembaban (%)", "Angin (km/jam)"]
        st.dataframe(tabel_meteo, use_container_width=True, hide_index=True)

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 11. LOG KEJADIAN TERBARU
    # ---------------------------------------------------------------------------

    st.markdown("#### Log kejadian terbaru")
    log_cols = ["tanggal", "jenis_bencana", "kecamatan", "meninggal", "mengungsi", "rumah_terdampak", "status"]
    df_log = df.sort_values("tanggal", ascending=False)[log_cols].head(30).copy()
    df_log["tanggal"] = df_log["tanggal"].dt.strftime("%d %b %Y")
    df_log.columns = ["Tanggal", "Jenis", "Kecamatan", "Meninggal", "Mengungsi", "Rumah Terdampak", "Status"]
    st.dataframe(df_log, use_container_width=True, hide_index=True)

    st.caption(
        "Indeks risiko adalah komposit sederhana untuk keperluan prototipe. Sesuaikan "
        "metodologinya sebelum dipakai untuk analisis atau laporan resmi."
    )

with tab_peta_interaktif:
    halaman_peta_interaktif(df_all, kecamatan_aktif)

with tab_peta_2026:
    st.markdown("### Peta Hasil Analisis Multi-Bencana 2026")
    st.caption(
        "Peta hasil analisis kebencanaan Kabupaten Bogor tahun 2026 yang memuat semua "
        "jenis bencana sekaligus, dipilih per bulan (Januari–Agustus). Peta ini hasil "
        "analisis yang sudah disiapkan terpisah, bukan digambar otomatis dari data "
        "kejadian di tab \"Dashboard Utama\"."
    )

    bulan_peta_pilih = st.radio(
        "Pilih bulan", BULAN_PETA_2026, horizontal=True, key="peta2026_bulan"
    )

    path_peta, ext_peta = cari_file_peta(bulan_peta_pilih)
    if path_peta is None:
        st.warning(
            f"Berkas peta multi-bencana bulan **{bulan_peta_pilih}** belum ditemukan. Taruh "
            f"file peta di folder `{PETA_ANALISIS_DIR}/` (sejajar dengan main.py) "
            f"dengan nama `peta_multi_bencana_{slug_bulan_peta(bulan_peta_pilih)}_2026.png` (atau "
            ".jpg/.jpeg untuk gambar statis, .html untuk peta interaktif hasil ekspor "
            "Folium/Kepler.gl/dst.)."
        )
    elif ext_peta == "html":
        with open(path_peta, "r", encoding="utf-8") as f:
            html_peta = f.read()
        if hasattr(st, "iframe"):  # Streamlit baru: components.v1.html sudah deprecated
            st.iframe(html_peta, height=650)
        else:
            st.components.v1.html(html_peta, height=650, scrolling=True)
    else:
        st.image(
            path_peta,
            caption=f"Peta multi-bencana {bulan_peta_pilih} 2026 — Kabupaten Bogor",
            use_container_width=True,
        )
