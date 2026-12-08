"""
Dashboard Pemantauan Kejadian Multibencana — Kabupaten Bogor
================================================
Aplikasi dashboard interaktif berbasis Streamlit, cakupan Kabupaten
Bogor (40 kecamatan), dengan data meteorologi per kecamatan yang
ditampilkan langsung di titik kejadian pada peta (hover), disertai
interpretasi per kecamatan, indeks risiko, dan indikator meteorologi.

Cara menjalankan:
    pip install streamlit pandas numpy plotly openpyxl
    streamlit run main.py

HALAMAN
-------
    Beranda           : pengantar platform, kapabilitas utama, modul fitur,
                        alur penggunaan, ringkasan data, sumber & metode, FAQ,
                        catatan metodologi, serta kolaborasi & rujukan data
                        (lihat halaman_home()).
    Dashboard         : KPI, peta sebaran OpenStreetMap (hover: bencana,
                        tanggal, kecamatan, meteo), interpretasi, tren,
                        indikator meteorologi, dan log kejadian.
    Peta Interaktif   : peta choropleth per kecamatan gaya BNPB (butuh
                        geo/kecamatan_kab_bogor.geojson) dengan panel jumlah
                        kejadian per jenis, dampak korban, dan kerusakan.
    Peta Analisis     : peta hasil analisis multibencana per bulan.

FORMAT CSV YANG DIDUKUNG (DATA KEJADIAN BENCANA)
--------------------------------------------------
Data kejadian bencana dapat diunggah sebagai SATU FILE, BEBERAPA FILE CSV
sekaligus (mis. satu file per bulan), ATAU SATU FOLDER berisi banyak CSV.
Semua file yang formatnya dikenali digabung; file yang tidak dikenali
dilewati dengan pesan di sidebar. `keparahan` dihitung dengan skala
gabungan seluruh file (bukan per file), agar angkanya konsisten antar-bulan.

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
     - apabila koordinat kosong/tidak terbaca, otomatis diisi dari titik
       tengah kecamatan (lihat isi_koordinat_otomatis())
     - menghitung `keparahan` (indeks 1-5) dan `rumah_terdampak` dari
       kolom korban jiwa & rumah rusak/terancam/terendam
2. Format sederhana (skema ringkas): tanggal, jenis_bencana, kecamatan,
   [lat, lon opsional], [meninggal, mengungsi, rumah_terdampak,
   keparahan, status opsional].
Apabila CSV yang diunggah tidak cocok dengan kedua format di atas, atau
tidak ada file yang diunggah, dashboard memakai DATA SIMULASI.

DATA METEOROLOGI (BISA LEBIH DARI SATU FILE, ATAU SATU FOLDER)
----------------------------------------------------------------
Dapat diunggah sebagai SATU FILE, BEBERAPA FILE CSV/Excel sekaligus, ATAU
SATU FOLDER berisi banyak file, tanpa perlu digabung terlebih dahulu.
Setiap file:
    - boleh berisi satu kecamatan saja (nama kecamatan ditebak dari
      nama file, mis. "cibinong.csv", "data_ch_Cibinong_2026.csv";
      bila tidak bisa ditebak otomatis, dashboard meminta dipilih
      manual lewat dropdown di sidebar), ATAU
    - berisi banyak kecamatan sekaligus (membutuhkan kolom kecamatan).
    - kolom WAJIB: curah hujan (nama kolom fleksibel — "curah_hujan",
      "curah hujan", "ch", "rr", "rainfall", dst semua dikenali,
      lihat ALIAS_KOLOM_METEO). Kolom opsional: suhu, kelembaban,
      kecepatan angin (juga dengan alias fleksibel).
    - pemisah kolom (koma / titik koma) dan angka desimal (titik /
      koma) dideteksi otomatis.
    - apabila ada beberapa baris per kecamatan (mis. data harian),
      nilainya dirata-ratakan menjadi satu baris per kecamatan.
Semua file digabung (tanpa fallback ke data simulasi untuk kecamatan
yang tidak tercakup): dashboard HANYA menampilkan kecamatan yang
memiliki DATA KEJADIAN BENCANA *dan* DATA METEOROLOGI sekaligus (irisan
keduanya) — lihat variabel `kecamatan_aktif`. Apabila tidak ada file
meteorologi yang diunggah sama sekali, seluruh 40 kecamatan memakai
data simulasi bawaan.

Struktur file:
    1. Konfigurasi halaman & gaya (CSS + Design Tokens)
    2. Data referensi 40 kecamatan Kabupaten Bogor
    3. Parser koordinat & pembangkit data simulasi
    3.5 Hover meteorologi di titik peta & interpretasi kejadian x meteorologi
    4. Pemuatan data: deteksi format BPBD / format sederhana / simulasi
       (multi-file) + pemuatan data meteorologi multi-file
    5. Sidebar: unggah file (bencana & meteorologi: file atau folder),
       override kecamatan manual, irisan kecamatan aktif, filter
    5.5 Bar logo tunggal IPB (kiri atas, sejajar tab), halaman Beranda interaktif,
        peta interaktif, dan peta analisis
    6. Baris KPI ringkasan
    7. Peta sebaran titik kejadian interaktif (OpenStreetMap / Carto)
    8. Tren bulanan & komposisi interaktif
    10. Indikator meteorologi interaktif per kecamatan
    11. Log kejadian terbaru interaktif + panel inspeksi detail
"""

import base64
from html import escape
from io import StringIO
import os
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------------------
# 1. KONFIGURASI HALAMAN & GAYA (DESIGN SYSTEM & COLOR PALETTE)
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Dashboard Pemantauan Kejadian Multibencana — Kabupaten Bogor",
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

# Palet Warna Hydrometeorology & Disaster Intelligence (WCAG AA & Semantik)
PALETTE = {
    "Banjir": "#0284C7",          # Ocean Blue (Hidrologi / Banjir)
    "Tanah Longsor": "#B45309",   # Terracotta Earth (Longsor)
    "Karhutla": "#EA580C",        # Ember Orange (Kebakaran Hutan & Lahan)
    "Angin Kencang": "#4F46E5",   # Atmospheric Indigo (Angin / Cuaca Ekstrem)
    "Kekeringan": "#D97706",      # Arid Ochre Gold (Kekeringan)
    "Gerakan Tanah": "#78350F",   # Deep Umber (Gerakan Tanah)
    "Gempa Bumi": "#DC2626",      # Seismic Crimson (Gempabumi)
    "Non Alam": "#475569",        # Slate Steel (Non Alam)
    "Tidak Diketahui": "#64748B", # Muted Slate
}

PALETTE_INTENSITAS_HUJAN = {
    "Tidak Hujan/Berawan": "#94A3B8",
    "Ringan": "#38BDF8",
    "Sedang": "#0D9488",
    "Lebat": "#F59E0B",
    "Sangat Lebat": "#DC2626",
    "Tidak Diketahui": "#64748B",
}

# Jenis bencana -> parameter meteorologi pemicu utamanya (dipakai untuk
# interpretasi di bawah peta). Gempa Bumi / Non Alam tidak dikaitkan cuaca.
PEMICU_METEO = {
    "Banjir": "hujan",
    "Tanah Longsor": "hujan",
    "Gerakan Tanah": "hujan",
    "Angin Kencang": "angin",
    "Kekeringan": "kering",
    "Karhutla": "kering",
}

KOLOM_METEO_NILAI = [
    "curah_hujan_mm_hari",
    "suhu_c",
    "kelembaban_persen",
    "kecepatan_angin_kmh",
]

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500&display=swap');
:root {
    --brand-primary: #0F766E;
    --brand-primary-bright: #14B8A6;
    --brand-navy: #1E3A5F;
    --brand-sky: #0284C7;
    --brand-amber: #D97706;
    --brand-crimson: #DC2626;
    --surface-subtle: rgba(15, 118, 110, 0.045);
    --surface-hover: rgba(15, 118, 110, 0.095);
    --surface-glass: rgba(148, 163, 184, 0.08);
    --border-default: rgba(100, 116, 139, 0.24);
    --border-active: rgba(20, 184, 166, 0.65);
    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 16px;
    --shadow-card: 0 2px 10px rgba(15, 23, 42, 0.04);
    --shadow-hover: 0 8px 24px rgba(15, 118, 110, 0.12);
    --transition-ui: all 0.22s cubic-bezier(0.16, 1, 0.3, 1);
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        transition: none !important;
        animation: none !important;
    }
}

html, body, .stApp { font-family: 'Plus Jakarta Sans', 'IBM Plex Sans', sans-serif; }

/* Navigasi Tab Utama */
button[data-baseweb="tab"] {
    white-space: nowrap !important;
    height: auto !important;
    min-height: 44px !important;
    transition: var(--transition-ui);
    border-radius: 8px 8px 0 0;
}
button[data-baseweb="tab"]:hover {
    background: var(--surface-subtle) !important;
    color: var(--brand-primary-bright) !important;
}
[data-baseweb="tab-list"] {
    overflow-x: auto !important;
    flex-wrap: nowrap !important;
    height: auto !important;
}
[data-baseweb="tab-highlight"] {
    height: 3px !important;
    background-color: var(--brand-primary-bright) !important;
}

/* Tab utama dipindah ke header Streamlit (bar paling atas yang selalu terlihat
   saat scroll), di kiri tombol Fork/Deploy dan titik tiga. Tab di dalam tab
   (mis. "Curah hujan per kecamatan") tidak ikut dipindah. */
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
[role="tablist"]:not([role="tabpanel"] [role="tablist"])::before,
[role="tablist"]:not([role="tabpanel"] [role="tablist"])::after {
    display: none !important;
}
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"] {
    height: 3.75rem !important;
    min-height: 0 !important;
    padding: 0 14px !important;
}

.block-container {
    padding-top: 4.5rem;
    padding-bottom: 3rem;
    max-width: 1360px;
    padding-left: 3rem;
    padding-right: 3rem;
    position: relative;
}

/* Logo IPB di ujung kiri header */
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

.stApp:has([data-testid="stSidebar"][data-collapsed="false"]) div[data-testid="stElementContainer"]:has(.logo-bar),
.stApp:has([data-testid="stSidebar"][data-collapsed="false"]) .element-container:has(.logo-bar) {
    display: none;
}

.logo-bar {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    gap: 12px;
    height: 3.75rem;
}
.logo-bar img {
    height: 34px;
    width: auto;
    object-fit: contain;
}

/* KPI Metric Cards Interaktif */
div[data-testid="stMetric"] {
    background: var(--surface-subtle);
    border: 1px solid var(--border-default);
    border-left: 4px solid var(--brand-primary);
    border-radius: var(--radius-md);
    padding: 14px 16px 10px;
    box-shadow: var(--shadow-card);
    transition: var(--transition-ui);
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    background: var(--surface-hover);
    border-color: var(--border-active);
    box-shadow: var(--shadow-hover);
}
div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricLabel"] div {
    font-size: 0.8rem;
    opacity: 0.8;
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    line-height: 1.25;
    font-weight: 500;
}
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: clip !important;
    line-height: 1.2;
    font-weight: 700;
}

/* Container Bordered Cards Interaktif */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: var(--radius-md) !important;
    border-color: var(--border-default) !important;
    transition: var(--transition-ui);
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: var(--border-active) !important;
    box-shadow: var(--shadow-hover);
}

h1, h2, h3 { font-family: 'Plus Jakarta Sans', 'IBM Plex Sans', sans-serif; font-weight: 700; letter-spacing: -0.015em; }
.dash-caption { color: rgba(127,127,127,0.92); font-size: 0.86rem; margin-top: -8px; }
.proto-note {
    border: 1px solid rgba(15, 118, 110, 0.35);
    border-left: 4px solid var(--brand-primary-bright);
    background: var(--surface-subtle);
    border-radius: var(--radius-md);
    padding: 11px 16px;
    font-size: 0.86rem;
    opacity: 0.94;
    margin-bottom: 1rem;
}

/* Halaman Beranda (Hero & Interactive Elements) */
.hero {
    border: 1px solid rgba(20, 184, 166, 0.32);
    border-radius: var(--radius-lg);
    padding: 32px 34px 28px;
    margin: 0.4rem 0 1.4rem;
    background: linear-gradient(
        135deg,
        rgba(15, 118, 110, 0.16) 0%,
        rgba(30, 58, 95, 0.12) 55%,
        rgba(2, 132, 199, 0.08) 100%
    );
    box-shadow: var(--shadow-card);
    position: relative;
    overflow: hidden;
    transition: var(--transition-ui);
}
.hero:hover {
    border-color: rgba(20, 184, 166, 0.58);
    box-shadow: var(--shadow-hover);
}
.hero-kicker {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--brand-primary-bright);
    background: rgba(15, 118, 110, 0.12);
    border: 1px solid rgba(20, 184, 166, 0.3);
    padding: 4px 12px;
    border-radius: 999px;
    margin-bottom: 10px;
}
.hero-title { font-size: 2.15rem; font-weight: 700; line-height: 1.18; margin-bottom: 10px; }
.hero-sub { font-size: 1.02rem; opacity: 0.88; max-width: 66ch; line-height: 1.58; }
.hero-chips { margin-top: 18px; display: flex; flex-wrap: wrap; gap: 10px; }
.hero-chips span {
    font-size: 0.82rem;
    padding: 6px 14px;
    border-radius: 999px;
    border: 1px solid rgba(20, 184, 166, 0.38);
    background: rgba(15, 118, 110, 0.08);
    font-weight: 600;
    transition: var(--transition-ui);
    cursor: default;
}
.hero-chips span:hover {
    transform: translateY(-2px);
    background: rgba(15, 118, 110, 0.18);
    border-color: var(--brand-primary-bright);
}

/* Interactive Section & Step Cards */
.interactive-panel {
    border: 1px solid var(--border-default);
    border-left: 4px solid var(--brand-primary);
    border-radius: var(--radius-md);
    padding: 16px 18px;
    background: var(--surface-subtle);
    transition: var(--transition-ui);
    margin-bottom: 0.6rem;
}
.interactive-panel:hover {
    background: var(--surface-hover);
    border-color: var(--border-active);
    transform: translateY(-2px);
}
.step-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 999px;
    background: var(--brand-primary);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.85rem;
    margin-right: 8px;
}
.pill-badge {
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 999px;
    border: 1px solid var(--border-default);
    background: var(--surface-glass);
    margin: 2px 4px 2px 0;
    transition: var(--transition-ui);
}
.pill-badge:hover {
    border-color: var(--brand-primary-bright);
    background: var(--surface-hover);
}

.mini-stat-label { font-size: 0.86rem; opacity: 0.82; margin-bottom: 6px; font-weight: 500; }
div[data-testid="stVerticalBlockBorderWrapper"]:has(.mini-stat-card) {
    padding: 16px 18px 22px !important;
    border-top: 3px solid var(--brand-primary) !important;
}
.mini-stat-value {
    font-size: 1.25rem;
    font-weight: 700;
    line-height: 1.3;
    word-break: break-word;
    overflow-wrap: break-word;
}
.home-footer { text-align: center; opacity: 0.7; font-size: 0.82rem; padding: 8px 0 2px; }

/* Selection & Detail Inspector Card (Dashboard) */
.inspector-card {
    border: 1px solid rgba(20, 184, 166, 0.45);
    border-left: 4px solid var(--brand-primary-bright);
    border-radius: var(--radius-md);
    padding: 14px 18px;
    background: var(--surface-subtle);
    margin-top: 0.6rem;
}

/* Tab Peta Interaktif (gaya panel peta BNPB, selaras palet baru) */
.bn-card {
    border: 2px solid var(--brand-primary); border-radius: 12px; padding: 12px 16px;
    background: var(--surface-subtle); margin-bottom: 12px;
    transition: var(--transition-ui);
}
.bn-title { text-align: center; font-weight: 600; font-size: 0.95rem; line-height: 1.3; margin-bottom: 6px; }
.bn-sub { text-align: center; font-size: 0.85rem; opacity: 0.8; margin-bottom: 8px; }
.bn-big { text-align: center; font-size: 2.1rem; font-weight: 600; line-height: 1.2; color: var(--brand-primary-bright); }
.bn-row { display: flex; align-items: center; gap: 10px; padding: 3px 0; font-size: 0.92rem; }
.bn-row .ik { width: 26px; text-align: center; font-size: 1.1rem; }
.bn-row .no { min-width: 56px; text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
.bn-row .nm { flex: 1; opacity: 0.92; }
.bn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 18px; }
.bn-sec { border: 1.5px solid var(--brand-primary); border-radius: 10px; padding: 8px 12px; margin-top: 8px; }
.bn-sec-h { font-size: 0.78rem; font-weight: 600; opacity: 0.82; margin-bottom: 2px; }
.bn-tot { display: flex; justify-content: space-between; border-top: 1px solid rgba(127,127,127,0.3);
    margin-top: 6px; padding-top: 5px; font-size: 0.9rem; }
.bn-tot b { font-size: 1.1rem; }
.st-key-bn_map { position: relative; }
.st-key-bn_map .bn-over { position: absolute; z-index: 30; margin: 0; }
.st-key-bn_map .bn-over, .st-key-bn_map .bn-over * { color: #0F172A; }
.st-key-bn_map .bn-over .bn-card { background: rgba(255,255,255,0.95); margin: 0; box-shadow: 0 4px 16px rgba(15, 23, 42, 0.12); }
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

/* Tab Buku Saku & Kartu QR Code */
.buku-saku-banner {
    border: 1px solid rgba(20, 184, 166, 0.32);
    border-radius: var(--radius-lg);
    padding: 22px 26px 20px;
    margin: 0.2rem 0 1.2rem;
    background: linear-gradient(
        135deg,
        rgba(15, 118, 110, 0.14) 0%,
        rgba(30, 58, 95, 0.10) 58%,
        rgba(2, 132, 199, 0.08) 100%
    );
    box-shadow: var(--shadow-card);
}
.buku-saku-title {
    font-size: 1.55rem;
    font-weight: 700;
    line-height: 1.25;
    margin-bottom: 6px;
}
.buku-saku-desc {
    font-size: 0.94rem;
    opacity: 0.88;
    max-width: 72ch;
    line-height: 1.55;
}
.qr-showcase-box {
    background: #FFFFFF;
    color: #0F172A;
    border: 1px solid rgba(15, 23, 42, 0.15);
    border-radius: var(--radius-md);
    padding: 18px 16px 14px;
    text-align: center;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.07);
    margin: 0.4rem 0 0.85rem;
}
.qr-showcase-box img {
    width: min(230px, 76%);
    height: auto;
    aspect-ratio: 1 / 1;
    object-fit: contain;
    display: block;
    margin: 0 auto 10px;
    image-rendering: pixelated;
}
.qr-showcase-label {
    font-size: 0.84rem;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: 0.01em;
}
.qr-showcase-sub {
    font-size: 0.76rem;
    color: #475569;
    margin-top: 2px;
}
.iframe-shell {
    border: 1px solid var(--border-default);
    border-radius: var(--radius-md);
    overflow: hidden;
    background: var(--surface-subtle);
}

/* Responsif layar kecil (HP) */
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
        height: 26px;
    }
    .hero { padding: 20px 18px 18px; }
    .hero-title { font-size: 1.5rem; }
}

/* =====================================================================
   MODERN UI LAYER — lapisan tampilan (tidak mengubah isi maupun peta)
   Prinsip: kartu bersih, hierarki tipografi jelas, aksen teal konsisten,
   kontras >= 4.5:1, fokus keyboard terlihat, aman untuk mode gelap.
   ===================================================================== */
:root {
    --brand-grad: linear-gradient(135deg, #0F766E 0%, #0EA5A4 45%, #0284C7 100%);
    --ink-muted: rgba(100, 116, 139, 0.98);
    --card-bg: rgba(255, 255, 255, 0.72);
    --card-border: rgba(148, 163, 184, 0.28);
    --shadow-soft: 0 1px 2px rgba(15, 23, 42, 0.04), 0 6px 20px -8px rgba(15, 23, 42, 0.10);
    --shadow-lift: 0 2px 4px rgba(15, 23, 42, 0.05), 0 16px 32px -12px rgba(15, 118, 110, 0.22);
    --focus-ring: 0 0 0 3px rgba(20, 184, 166, 0.35);
}
@media (prefers-color-scheme: dark) {
    :root { --card-bg: rgba(30, 41, 59, 0.55); --card-border: rgba(148, 163, 184, 0.20); }
}
[data-theme="dark"], .stApp[data-theme="dark"] { --card-bg: rgba(30, 41, 59, 0.55); }

/* Latar aplikasi: gradien sangat halus agar kartu "mengapung" */
.stApp {
    background:
        radial-gradient(1200px 500px at 100% -10%, rgba(20, 184, 166, 0.07), transparent 60%),
        radial-gradient(900px 420px at -10% 10%, rgba(2, 132, 199, 0.06), transparent 60%);
}
[data-testid="stHeader"] {
    background: color-mix(in srgb, Canvas 82%, transparent) !important;
    backdrop-filter: saturate(160%) blur(12px);
    -webkit-backdrop-filter: saturate(160%) blur(12px);
    border-bottom: 1px solid var(--card-border);
}

/* Tipografi & judul bagian */
.block-container h2 { font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em; }
.block-container h3 { font-size: 1.22rem; font-weight: 700; margin-top: 0.6rem; }
.block-container h4 {
    font-size: 1.02rem; font-weight: 700; letter-spacing: -0.01em;
    display: flex; align-items: center; gap: 10px; margin: 0.4rem 0 0.15rem;
}
.block-container h4::before {
    content: ""; width: 4px; height: 1.05em; border-radius: 4px;
    background: var(--brand-grad); flex: 0 0 auto;
}
.block-container h5 { font-size: 0.92rem; font-weight: 700; opacity: 0.9; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--ink-muted) !important; line-height: 1.5; }
hr { border: none !important; height: 1px !important; margin: 1.4rem 0 !important;
     background: linear-gradient(90deg, transparent, var(--card-border), transparent) !important; }

/* Navigasi tab utama: pil segmen di header */
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"] {
    height: 2.35rem !important; margin: auto 0; border-radius: 999px !important;
    padding: 0 16px !important; font-weight: 600; font-size: 0.9rem;
}
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [role="tab"][aria-selected="true"] {
    background: rgba(20, 184, 166, 0.14) !important; color: #0F766E !important;
    box-shadow: inset 0 0 0 1px rgba(20, 184, 166, 0.45);
}
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [data-baseweb="tab-highlight"],
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) [data-baseweb="tab-border"] { display: none !important; }
/* Tab dalam (sub-tab) */
[role="tabpanel"] [role="tablist"] { gap: 6px; border-bottom: 1px solid var(--card-border); }
[role="tabpanel"] [role="tab"] { font-weight: 600; font-size: 0.88rem; }
[role="tabpanel"] [role="tab"][aria-selected="true"] { color: #0F766E !important; }

/* Kartu KPI: aksen atas bergradien + angka tabular */
div[data-testid="stMetric"] {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-left: 1px solid var(--card-border);
    border-radius: 16px;
    padding: 16px 18px 14px;
    box-shadow: var(--shadow-soft);
    position: relative; overflow: hidden;
}
div[data-testid="stMetric"]::before {
    content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; background: var(--brand-grad);
}
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stMetric"]::before { background: linear-gradient(90deg,#DC2626,#F97316); }
div[data-testid="stColumn"]:nth-child(3) div[data-testid="stMetric"]::before { background: linear-gradient(90deg,#D97706,#FBBF24); }
div[data-testid="stColumn"]:nth-child(4) div[data-testid="stMetric"]::before { background: linear-gradient(90deg,#0284C7,#38BDF8); }
div[data-testid="stColumn"]:nth-child(5) div[data-testid="stMetric"]::before { background: linear-gradient(90deg,#4F46E5,#818CF8); }
div[data-testid="stMetric"]:hover { transform: translateY(-2px); box-shadow: var(--shadow-lift); border-color: var(--border-active); }
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {
    font-size: 0.74rem !important; text-transform: uppercase; letter-spacing: 0.06em;
    font-weight: 700 !important; opacity: 0.72;
}
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div {
    font-size: 1.85rem !important; font-weight: 800 !important; letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
}

/* Kontainer berbingkai = kartu */
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"]) ,
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 16px !important;
}
div[data-testid="stVerticalBlockBorderWrapper"][style*="border"],
div[data-testid="stLayoutWrapper"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--card-bg);
    box-shadow: var(--shadow-soft);
}
div[data-testid="stVerticalBlockBorderWrapper"]:hover { box-shadow: var(--shadow-lift); }

/* Grafik Plotly sebagai kartu (bukan peta) */
div[data-testid="stPlotlyChart"]:not(:has(.mapboxgl-map, .maplibregl-map)) {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 16px;
    padding: 10px 10px 4px;
    box-shadow: var(--shadow-soft);
}
div[data-testid="stPlotlyChart"] .modebar { border-radius: 10px; }

/* Hero beranda */
.hero { border-radius: 22px; padding: 38px 40px 32px; isolation: isolate; }
.hero::after {
    content: ""; position: absolute; right: -80px; top: -80px; width: 320px; height: 320px; z-index: -1;
    background: radial-gradient(circle, rgba(20,184,166,0.28), transparent 65%); border-radius: 50%;
}
.hero::before {
    content: ""; position: absolute; inset: 0; z-index: -1; opacity: 0.5;
    background-image: radial-gradient(rgba(15,118,110,0.18) 1px, transparent 1px);
    background-size: 18px 18px;
    mask-image: linear-gradient(90deg, transparent 40%, #000 100%);
    -webkit-mask-image: linear-gradient(90deg, transparent 40%, #000 100%);
}
.hero-title {
    font-size: 2.45rem; font-weight: 800; letter-spacing: -0.03em;
    background: linear-gradient(120deg, #0F766E 0%, #0284C7 70%);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
@media (prefers-color-scheme: dark) {
    .hero-title { background: linear-gradient(120deg, #5EEAD4 0%, #7DD3FC 70%); -webkit-background-clip: text; background-clip: text; }
}

/* Panel & badge */
.interactive-panel { border-radius: 14px; background: var(--card-bg); box-shadow: var(--shadow-soft); }
.step-badge { background: var(--brand-grad); box-shadow: 0 4px 10px -4px rgba(15,118,110,0.6); }
.pill-badge { padding: 4px 11px; background: rgba(20,184,166,0.08); border-color: rgba(20,184,166,0.3); }
.inspector-card { border-radius: 14px; background: var(--card-bg); box-shadow: var(--shadow-soft); }
.proto-note { border-radius: 14px; background: linear-gradient(90deg, rgba(20,184,166,0.10), rgba(2,132,199,0.04)); }
.mini-stat-value { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.015em; }

/* Kontrol formulir: radius, fokus keyboard terlihat */
div[data-baseweb="select"] > div, div[data-baseweb="input"], .stTextInput input, .stDateInput input {
    border-radius: 10px !important;
}
div[data-baseweb="select"] > div:focus-within, div[data-baseweb="input"]:focus-within {
    box-shadow: var(--focus-ring) !important; border-color: #14B8A6 !important;
}
/* Aksen widget bawaan → teal (cadangan bila .streamlit/config.toml tidak dipakai) */
span[data-baseweb="tag"], span[data-tag] { border-radius: 999px !important; background: #0F766E !important; color: #FFFFFF !important; font-weight: 600; }
.react-aria-SelectionIndicator { background: #14B8A6 !important; }
[role="tablist"]:not([role="tabpanel"] [role="tablist"]) .react-aria-SelectionIndicator { display: none !important; }
button[data-variant="segmented_control"][data-selected="true"] {
    background: rgba(20,184,166,0.12) !important; border-color: #0F766E !important; color: #0F766E !important;
}
button[data-variant="segmented_control"][data-selected="true"] * { color: #0F766E !important; }
input[type="radio"], input[type="checkbox"] { accent-color: #0F766E; }
button:focus-visible, [role="tab"]:focus-visible, a:focus-visible { outline: none !important; box-shadow: var(--focus-ring) !important; }

/* Tombol */
.stButton > button, .stDownloadButton > button, .stLinkButton > a {
    border-radius: 10px !important; font-weight: 600 !important; min-height: 42px;
    transition: var(--transition-ui);
}
.stButton > button[kind="primary"] { background: var(--brand-grad) !important; border: none !important; }
.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-1px); box-shadow: var(--shadow-lift); }
button[data-variant="segmented_control"] { font-weight: 600; }

/* Expander, progress, alert, tabel */
[data-testid="stExpander"] details { border-radius: 14px !important; border-color: var(--card-border) !important; background: var(--card-bg); }
[data-testid="stExpander"] summary { font-weight: 600; }
.stProgress > div > div > div > div { background: var(--brand-grad) !important; border-radius: 999px; }
[data-testid="stAlert"] { border-radius: 14px !important; }
[data-testid="stDataFrame"] { border-radius: 14px; overflow: hidden; border: 1px solid var(--card-border); box-shadow: var(--shadow-soft); }

/* Sidebar */
[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(180deg, rgba(20,184,166,0.07) 0%, transparent 38%);
}
[data-testid="stSidebar"] h3 {
    font-size: 0.74rem !important; text-transform: uppercase; letter-spacing: 0.09em;
    font-weight: 800 !important; color: #0F766E; margin-bottom: 0.4rem;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
    border-radius: 14px; border: 1.5px dashed rgba(20,184,166,0.45); background: rgba(20,184,166,0.04);
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]:hover { background: rgba(20,184,166,0.09); }

/* Panel peta BNPB: hanya bingkai kartu, isi & peta tidak diubah */
.bn-card { border-width: 1px; border-color: rgba(15,118,110,0.45); border-radius: 14px; box-shadow: var(--shadow-soft); }
.bn-sec { border-width: 1px; border-color: rgba(15,118,110,0.35); border-radius: 12px; }
.bn-big { font-weight: 800; letter-spacing: -0.02em; }

div[data-testid="stMetricLabel"] *, div[data-testid="stMetricLabel"] {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important; max-width: none !important;
}
div[data-testid="stMetric"] label, div[data-testid="stMetric"] label * {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _ui_segmented_control(label: str, options: list, default=None, key: str = None, label_visibility: str = "collapsed"):
    """Helper kontrol segmen interaktif dengan fallback otomatis ke radio horizontal
    apabila versi Streamlit belum mendukung `st.segmented_control`."""
    idx = options.index(default) if (default in options) else 0
    if hasattr(st, "segmented_control"):
        val = st.segmented_control(
            label,
            options,
            default=options[idx],
            key=key,
            label_visibility=label_visibility,
        )
        return val if val is not None else options[idx]
    return st.radio(
        label,
        options,
        index=idx,
        horizontal=True,
        key=key,
        label_visibility=label_visibility,
    )


# ---------------------------------------------------------------------------
# 2. DATA REFERENSI 40 KECAMATAN KABUPATEN BOGOR
# ---------------------------------------------------------------------------
# Nama mengikuti UU No. 102 Tahun 2024 tentang Kabupaten Bogor (Pasal 3).
# Koordinat adalah titik tengah referensi wilayah untuk fallback peta
# apabila koordinat kejadian tidak tersedia pada laporan.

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
LOGO_DIR = "logos"  # Mendukung logo_ipb.png di folder logos/ maupun sejajar dengan main.py


# ---------------------------------------------------------------------------
# 3. PARSER KOORDINAT & PEMBANGKIT DATA SIMULASI
# ---------------------------------------------------------------------------


def parse_koordinat(value, tipe: str) -> float:
    """Mengubah nilai koordinat mentah (format campur: derajat-menit-detik
    dengan berbagai simbol, desimal dengan/tanpa simbol derajat,
    dengan/tanpa huruf mata angin N/S/E/W) menjadi derajat desimal.

    `tipe` harus "lat" atau "lon" — dipakai untuk menentukan tanda
    (+/-) default ketika huruf mata angin tidak ada, dan untuk
    memvalidasi hasil ada di rentang wajar Kabupaten Bogor."""
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "" or s.lower() == "nan":
        return np.nan

    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("''", '"')

    hemisphere = None
    m_hem = re.search(r"([NSEWnsew])\s*$", s)
    if m_hem:
        hemisphere = m_hem.group(1).upper()
        s = s[: m_hem.start()].strip()
    valid_hem = {"N", "S"} if tipe == "lat" else {"E", "W"}
    if hemisphere not in valid_hem:
        hemisphere = None

    negative = s.strip().startswith("-")
    s_clean = s.lstrip("-").strip()

    decimal = None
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

    if tipe == "lat" and not (-8 <= decimal <= -5):
        return np.nan
    if tipe == "lon" and not (105 <= decimal <= 108):
        return np.nan
    return round(decimal, 6)


def isi_koordinat_otomatis(df_events: pd.DataFrame, rng_seed: int = 1) -> pd.DataFrame:
    """Mengisi lat/lon yang kosong/tidak valid dari titik tengah
    kecamatan (KECAMATAN_BOGOR), ditambah offset acak kecil supaya
    titik-titik di kecamatan yang sama tidak saling menumpuk di peta."""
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
    Bogor, memakai skema kolom yang sama dengan hasil parsing CSV asli."""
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
    """Data meteorologi simulasi per kecamatan. Dipakai apabila tidak ada
    file meteorologi yang diunggah sama sekali."""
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


def _normalisasi_nama_kecamatan(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s).strip().lower())


_KECAMATAN_NORM_LOOKUP = {_normalisasi_nama_kecamatan(k["n"]): k["n"] for k in KECAMATAN_BOGOR}
_KECAMATAN_NORM_LOOKUP["kelapanunggal"] = "Klapanunggal"


def cari_kecamatan_dari_nama_file(filename: str):
    """Menebak nama kecamatan dari nama file (mis. 'cibinong.csv' -> 'Cibinong')."""
    base = re.sub(r"\.(csv|xlsx|xls)$", "", filename, flags=re.IGNORECASE)
    norm = _normalisasi_nama_kecamatan(base)
    kandidat = [asli for key, asli in _KECAMATAN_NORM_LOOKUP.items() if key and key in norm]
    if not kandidat:
        return None
    return max(kandidat, key=len)


ALIAS_KOLOM_METEO = {
    "kecamatan": {"kecamatan", "kec", "nama_kecamatan"},
    "curah_hujan_mm_hari": {
        "curah_hujan_mm_hari",
        "curah_hujan",
        "curah_hujan_mm",
        "curah_hujan_mmhari",
        "curahhujan",
        "hujan",
        "rainfall",
        "precipitation",
        "ch",
        "rr",
        "curah",
    },
    "suhu_c": {"suhu_c", "suhu", "temperature", "temp", "suhu_celcius", "suhu_udara"},
    "kelembaban_persen": {"kelembaban_persen", "kelembaban", "kelembapan", "humidity", "rh"},
    "kecepatan_angin_kmh": {
        "kecepatan_angin_kmh",
        "kecepatan_angin",
        "angin",
        "wind_speed",
        "windspeed",
        "kecepatan_angin_km_jam",
        "ws",
    },
}


def _normalisasi_nama_kolom(nama: str) -> str:
    s = str(nama).strip().lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def _petakan_kolom_meteo(df_csv: pd.DataFrame) -> pd.DataFrame:
    kolom_ternormalisasi = {_normalisasi_nama_kolom(c): c for c in df_csv.columns}
    peta_ganti_nama = {}
    for nama_baku, alias_set in ALIAS_KOLOM_METEO.items():
        for alias in alias_set:
            if alias in kolom_ternormalisasi:
                peta_ganti_nama[kolom_ternormalisasi[alias]] = nama_baku
                break
    return df_csv.rename(columns=peta_ganti_nama)


def _baca_csv_fleksibel(uploaded_file) -> pd.DataFrame:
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
    nama = uploaded_file.name.lower()
    if nama.endswith((".xlsx", ".xls")):
        uploaded_file.seek(0)
        tabel = pd.read_excel(uploaded_file, sheet_name=None)
        uploaded_file.seek(0)
        return {str(k): v for k, v in tabel.items()}
    return {None: _baca_csv_fleksibel(uploaded_file)}


def _parse_angka(value) -> float:
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    if s == "":
        return np.nan
    try:
        return float(s)
    except ValueError:
        pass
    s2 = s.replace(".", "").replace(",", ".")
    try:
        return float(s2)
    except ValueError:
        return np.nan


KOLOM_NILAI_METEO = ["curah_hujan_mm_hari", "suhu_c", "kelembaban_persen", "kecepatan_angin_kmh"]
_KOLOM_TANGGAL = {"date", "tanggal", "tgl", "waktu", "time", "datetime"}


def _format_lebar(df: pd.DataFrame) -> bool:
    if df.shape[1] < 2:
        return False
    if _normalisasi_nama_kolom(df.columns[0]) not in _KOLOM_TANGGAL:
        return False
    return any(_normalisasi_nama_kecamatan(c) in _KECAMATAN_NORM_LOOKUP for c in df.columns[1:])


def _deteksi_parameter(label: str):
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
    teks = seri.astype(str).str.strip().str.replace(",", ".", regex=False)
    angka = pd.to_numeric(teks, errors="coerce")
    sisa = angka.isna() & seri.notna() & (seri.astype(str).str.strip() != "")
    if sisa.any():
        angka.loc[sisa] = seri[sisa].apply(_parse_angka)
    return angka


def _agregasi_format_lebar(df: pd.DataFrame, parameter: str, faktor: float) -> pd.DataFrame:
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
    df_csv.columns = [str(c).strip() for c in df_csv.columns]
    df_csv = _petakan_kolom_meteo(df_csv)

    if not any(k in df_csv.columns for k in KOLOM_NILAI_METEO):
        return None, (
            f"File `{nama_file}` dilewati — tidak ada kolom meteorologi yang dikenali "
            '(mis. "curah_hujan", "ch", "suhu", "kelembaban", "angin"), dan bukan '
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
        return None, f"File `{uploaded_file.name}` dilewati — " + "; ".join(
            catatan or ["tidak ada data yang bisa dibaca."]
        )
    gabung = (
        pd.concat(bagian, ignore_index=True)
        .groupby("kecamatan", as_index=False)[KOLOM_NILAI_METEO]
        .mean()
    )
    return gabung, None


def load_meteo_data_multi(uploaded_files, kecamatan_override_map: dict):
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

    kolom_kosong = [
        "kecamatan",
        "lat",
        "lon",
        "curah_hujan_mm_hari",
        "kategori_intensitas",
        "suhu_c",
        "kelembaban_persen",
        "kecepatan_angin_kmh",
    ]
    if not semua_hasil:
        return pd.DataFrame(columns=kolom_kosong), pesan

    gabungan = pd.concat(semua_hasil, ignore_index=True)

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
    kurang = [
        n
        for k, n in [
            ("suhu_c", "suhu"),
            ("kelembaban_persen", "kelembaban"),
            ("kecepatan_angin_kmh", "kecepatan angin"),
        ]
        if gabungan[k].isna().all()
    ]
    if kurang:
        pesan.append(
            "Parameter belum ada di file yang diunggah (ditampilkan kosong): "
            + ", ".join(kurang)
            + "."
        )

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
    gabungan["kategori_intensitas"] = gabungan["curah_hujan_mm_hari"].apply(
        klasifikasi_curah_hujan
    )

    return gabungan[kolom_kosong].reset_index(drop=True), pesan


def compute_risk_index(
    df_events: pd.DataFrame, df_meteo: pd.DataFrame, daftar_kecamatan
) -> pd.DataFrame:
    """Indeks risiko komposit per kecamatan (0-100): gabungan frekuensi kejadian
    (45%), rata-rata keparahan (30%), dan curah hujan rata-rata (25%)."""
    agg = (
        df_events.groupby("kecamatan")
        .agg(jumlah_kejadian=("kecamatan", "size"), rata_keparahan=("keparahan", "mean"))
        .reset_index()
    )
    out = pd.DataFrame({"kecamatan": list(daftar_kecamatan)})
    out = out.merge(agg, on="kecamatan", how="left").fillna(
        {"jumlah_kejadian": 0, "rata_keparahan": 0}
    )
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


def _ada(v) -> bool:
    return v is not None and not pd.isna(v)


def _fmt(v, desimal=1) -> str:
    return "-" if not _ada(v) else f"{v:.{desimal}f}"


def teks_hover_titik(r, dengan_meteo: bool) -> str:
    baris = [
        f"<b>{escape(str(r['jenis_bencana']))}</b>",
        f"Tanggal: {r['tanggal'].strftime('%d %b %Y')}",
        f"Kecamatan: {escape(str(r['kecamatan']))}",
    ]
    if _ada(r.get("keparahan")):
        baris.append(f"Indeks keparahan: {float(r['keparahan']):.1f} / 5.0")
    if _ada(r.get("rumah_terdampak")):
        baris.append(f"Rumah terdampak: {int(r['rumah_terdampak']):,}".replace(",", "."))
    if _ada(r.get("status")):
        baris.append(f"Status: {escape(str(r['status']))}")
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
    if not (_ada(nilai) and _ada(rata)):
        return "tidak diketahui"
    if nilai > rata + selisih_min:
        return "di atas"
    if nilai < rata - selisih_min:
        return "di bawah"
    return "setara"


def posisi_meteo(m, rata) -> dict:
    return {
        "hujan": bandingkan(
            m["curah_hujan_mm_hari"],
            rata["curah_hujan_mm_hari"],
            _batas(rata["curah_hujan_mm_hari"], 1.0),
        ),
        "suhu": bandingkan(m["suhu_c"], rata["suhu_c"], 0.5),
        "lembab": bandingkan(m["kelembaban_persen"], rata["kelembaban_persen"], 2.0),
        "angin": bandingkan(
            m["kecepatan_angin_kmh"],
            rata["kecepatan_angin_kmh"],
            _batas(rata["kecepatan_angin_kmh"], 1.0),
        ),
    }


def kalimat_per_jenis(jenis: str, jumlah: int, pos: dict) -> str:
    pemicu = PEMICU_METEO.get(jenis)
    if pemicu == "hujan":
        if pos["hujan"] == "di atas":
            return (
                f"**{jenis}** ({jumlah} kejadian): curah hujan kecamatan ini di atas rata-rata, "
                "sejalan dengan hujan sebagai pemicu utama jenis bencana ini."
            )
        if pos["hujan"] == "di bawah":
            return (
                f"**{jenis}** ({jumlah} kejadian): curah hujan rata-rata kecamatan ini di bawah rata-rata, "
                "sehingga kejadiannya kemungkinan lebih dipengaruhi faktor lokal (topografi, tata guna lahan, "
                "drainase) atau hujan ekstrem sesaat yang tidak tertangkap agregat rata-rata."
            )
        return (
            f"**{jenis}** ({jumlah} kejadian): curah hujan kecamatan ini setara rata-rata; hubungannya "
            "dengan kejadian belum tampak menonjol dari agregat rata-rata."
        )
    if pemicu == "angin":
        if pos["angin"] == "di atas":
            return (
                f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata kecamatan ini di atas rata-rata, "
                "sejalan dengan kejadian angin kencang."
            )
        if pos["angin"] == "di bawah":
            return (
                f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata kecamatan ini di bawah rata-rata; "
                "angin kencang biasanya bersifat sesaat (mis. saat hujan lebat) sehingga tidak tampak pada rata-rata."
            )
        return f"**{jenis}** ({jumlah} kejadian): kecepatan angin rata-rata setara rata-rata kecamatan lain."
    if pemicu == "kering":
        ciri = []
        if pos["hujan"] == "di bawah":
            ciri.append("curah hujan di bawah rata-rata")
        if pos["suhu"] == "di atas":
            ciri.append("suhu di atas rata-rata")
        if pos["lembab"] == "di bawah":
            ciri.append("kelembaban di bawah rata-rata")
        if ciri:
            return (
                f"**{jenis}** ({jumlah} kejadian): kondisi kecamatan ini cenderung kering ("
                + ", ".join(ciri)
                + "), sejalan dengan jenis bencana ini."
            )
        return (
            f"**{jenis}** ({jumlah} kejadian): kondisi kecamatan ini belum menunjukkan ciri kering "
            "yang menonjol dibanding kecamatan lain."
        )
    return f"**{jenis}** ({jumlah} kejadian): jenis bencana ini tidak dikaitkan langsung dengan parameter cuaca."


def susun_interpretasi(df_kec, nama_kec, m, rata, rank, total) -> list:
    out = []
    n = len(df_kec)
    jenis_hit = df_kec["jenis_bencana"].value_counts()
    top = ", ".join(f"{j} ({c})" for j, c in jenis_hit.head(3).items())
    out.append(
        f"Kecamatan **{nama_kec}** mencatat **{n} kejadian** pada periode/filter terpilih. Terbanyak: {top}."
    )

    if m is None:
        out.append(
            "Data meteorologi belum diunggah, sehingga analisis keterkaitan cuaca belum ditampilkan."
        )
        return out

    out.append(
        f"Meteorologi rata-rata kecamatan: curah hujan {_fmt(m['curah_hujan_mm_hari'])} mm/hari "
        f"({m['kategori_intensitas']}), suhu {_fmt(m['suhu_c'])} °C, kelembaban {_fmt(m['kelembaban_persen'], 0)}%, "
        f"angin {_fmt(m['kecepatan_angin_kmh'])} km/jam."
    )
    if rank is not None:
        out.append(
            f"Curah hujan kecamatan ini menempati peringkat **{rank} dari {total}** kecamatan pada data meteorologi (1 = tertinggi)."
        )

    pos = posisi_meteo(m, rata)
    for jenis, c in jenis_hit.items():
        out.append(kalimat_per_jenis(jenis, int(c), pos))

    out.append(
        "*Catatan metodologi: nilai meteorologi merupakan agregat rata-rata per kecamatan dari dataset aktif, "
        "sehingga perbandingannya bersifat deskriptif antar-wilayah.*"
    )
    return out


# ---------------------------------------------------------------------------
# 4. PEMUATAN DATA KEJADIAN BENCANA
# ---------------------------------------------------------------------------


def _cari_baris_header(uploaded_file):
    uploaded_file.seek(0)
    preview = pd.read_csv(uploaded_file, header=None, nrows=5, dtype=str)
    for i in range(len(preview)):
        nilai_baris = set(str(v).strip().upper() for v in preview.iloc[i].tolist())
        if "KECAMATAN" in nilai_baris and "BANJIR" in nilai_baris:
            return i
    return None


def _parse_format_bpbd(uploaded_file):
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

    ind_df = pd.DataFrame(index=df_raw.index)
    for raw_key, display in TYPE_COLUMN_MAP.items():
        if raw_key in col_lookup:
            ind_df[display] = pd.to_numeric(df_raw[col_lookup[raw_key]], errors="coerce").fillna(0)
    if ind_df.shape[1] == 0:
        return None
    has_any = ind_df.sum(axis=1) > 0
    jenis = ind_df.idxmax(axis=1).where(has_any, "Tidak Diketahui")

    tanggal_col = col_lookup["TANGGAL KEJADIAN"]
    tanggal = pd.to_datetime(df_raw[tanggal_col], format="%m/%d/%Y", errors="coerce")
    mask_gagal = tanggal.isna() & df_raw[tanggal_col].notna()
    if mask_gagal.any():
        tanggal.loc[mask_gagal] = pd.to_datetime(
            df_raw.loc[mask_gagal, tanggal_col], errors="coerce"
        )

    lon_col = col_lookup.get("LONGITUDE")
    lat_col = col_lookup.get("LATITUDE")
    lon_parsed = (
        df_raw[lon_col].apply(lambda v: parse_koordinat(v, "lon"))
        if lon_col
        else pd.Series(np.nan, index=df_raw.index)
    )
    lat_parsed = (
        df_raw[lat_col].apply(lambda v: parse_koordinat(v, "lat"))
        if lat_col
        else pd.Series(np.nan, index=df_raw.index)
    )
    tidak_valid = lon_parsed.isna() | lat_parsed.isna()
    lon_parsed[tidak_valid] = np.nan
    lat_parsed[tidak_valid] = np.nan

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
    rumah_terdampak = (
        rumah_ringan + rumah_sedang + rumah_berat + rumah_terancam + rumah_terendam
    )

    dampak_score = (
        meninggal * 5
        + luka_berat * 3
        + luka_sedang * 2
        + luka_ringan * 1
        + rumah_berat * 2
        + rumah_sedang * 1
        + rumah_ringan * 0.5
        + rumah_terendam * 0.5
        + rumah_terancam * 0.3
        + mengungsi_jiwa * 0.02
    )
    max_score = dampak_score.max()
    if max_score > 0:
        keparahan = (1 + 4 * np.log1p(dampak_score) / np.log1p(max_score)).clip(1, 5)
    else:
        keparahan = pd.Series(1.0, index=df_raw.index)

    status_key = "STATUS KEADAAN DARURAT BENCANA"
    if status_key in col_lookup:
        status = (
            df_raw[col_lookup[status_key]]
            .fillna("Tidak Diketahui")
            .astype(str)
            .str.strip()
            .str.upper()
        )
        status = status.replace({"TANGGAP DARUAT": "TANGGAP DARUAT", "": "TIDAK DIKETAHUI"})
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
    uploaded_file.seek(0)
    try:
        df_csv = pd.read_csv(uploaded_file, parse_dates=["tanggal"])
    except (ValueError, KeyError):
        return None
    if not {"tanggal", "jenis_bencana", "kecamatan"}.issubset(df_csv.columns):
        return None

    df_csv = isi_koordinat_otomatis(df_csv)
    for kol, default in [
        ("meninggal", 0),
        ("mengungsi", 0),
        ("rumah_terdampak", 0),
        ("keparahan", 2.5),
        ("status", "Tidak Diketahui"),
    ]:
        if kol not in df_csv.columns:
            df_csv[kol] = default
    return df_csv


def load_data(uploaded_files) -> pd.DataFrame:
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
            "memakai format laporan BPBD Kabupaten Bogor, atau skema ringkas (kolom "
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
    "format ringkas (kolom tanggal, jenis_bencana, kecamatan). Boleh lebih dari satu "
    "file (mis. satu file per bulan) — semuanya digabung. Kosongkan untuk memakai "
    "data simulasi."
)

BANTUAN_METEO = (
    "FORMAT HARIAN (mis. ERA5/CHIRPS): kolom pertama date, kolom lainnya nama kecamatan, "
    "satu file = satu parameter. Parameter dikenali dari NAMA FILE: Curah_Hujan.csv, "
    "Suhu_Udara.csv, Kelembaban.csv, Kecepatan_Angin.csv (angin dianggap m/s, otomatis "
    "dikonversi ke km/jam). File Excel (.xlsx) dengan satu sheet per parameter juga didukung "
    "(dikenali dari nama sheet). Nilai dirata-ratakan seluruh periode. "
    "FORMAT LAIN: tiap file boleh berisi satu kecamatan (nama kecamatan dikenali dari nama "
    'filenya, mis. "cibinong.csv", atau dari kolom kecamatan di dalam file) atau '
    "beberapa kecamatan sekaligus (butuh kolom kecamatan). Nama kolom fleksibel: "
    '"curah hujan", "ch", "rr", "curah_hujan_mm_hari" semua dikenali. '
    "Pemisah kolom (koma/titik koma) dan format angka desimal (titik/koma) "
    "terdeteksi otomatis. Kecamatan yang tidak tercakup di data meteorologi "
    "tidak akan tampil di dashboard."
)


def widget_unggah_csv(
    kunci, label_mode, label_file, label_folder, label_cadangan, bantuan, tipe=None
):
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
                help="Pilih SATU FOLDER; semua file di dalamnya ikut terunggah. " + bantuan,
            )
        except Exception:
            st.warning(
                "Versi Streamlit ini belum mendukung unggah folder. Pilih beberapa "
                "file sekaligus di bawah ini."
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
        file_perlu_override = [
            f for f in uploaded_meteo_files if _perlu_pilih_manual_kecamatan(f)
        ]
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
        df_meteo_real, pesan_meteo = load_meteo_data_multi(
            uploaded_meteo_files, kecamatan_override_map
        )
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

    tahun_opsi = (
        sorted(df_all["tanggal"].dt.year.unique(), reverse=True) if not df_all.empty else []
    )
    tahun_pilih = st.multiselect("Tahun", tahun_opsi, default=tahun_opsi)

    NAMA_BULAN = {
        1: "Januari",
        2: "Februari",
        3: "Maret",
        4: "April",
        5: "Mei",
        6: "Juni",
        7: "Juli",
        8: "Agustus",
        9: "September",
        10: "Oktober",
        11: "November",
        12: "Desember",
    }
    df_untuk_opsi_bulan = (
        df_all[df_all["tanggal"].dt.year.isin(tahun_pilih)] if tahun_pilih else df_all
    )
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
        "Departemen Geofisika dan Meteorologi, IPB University · Cakupan: Kabupaten Bogor."
    )

if not kecamatan_aktif:
    st.error(
        "Tidak ada kecamatan yang memiliki data kejadian bencana DAN data meteorologi "
        "sekaligus, sehingga dashboard tidak dapat ditampilkan. Periksa kecocokan nama "
        "kecamatan antara file kejadian bencana dan file meteorologi di sidebar "
        "(atau kosongkan salah satunya untuk memakai data simulasi)."
    )
    st.stop()

df = df_all[
    df_all["tanggal"].dt.year.isin(tahun_pilih) & df_all["jenis_bencana"].isin(jenis_pilih)
]
if bulan_pilih_angka:
    df = df[df["tanggal"].dt.month.isin(bulan_pilih_angka)]
if kecamatan_pilih:
    df = df[df["kecamatan"].isin(kecamatan_pilih)]

df_risk = compute_risk_index(df, df_meteo, kecamatan_aktif)


# ---------------------------------------------------------------------------
# 5.5 BAR LOGO TUNGGAL IPB (kiri atas, sejajar tab), HALAMAN BERANDA INTERAKTIF
# ---------------------------------------------------------------------------


def html_logo_bar() -> str:
    """Menampilkan logo tunggal IPB University (`logo_ipb.png`) di kiri atas
    sejajar tombol tab. Mencari berkas `logo_ipb` di folder `logos/` maupun
    di direktori kerja utama."""
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}
    for folder in [LOGO_DIR, "."]:
        for ext in ["png", "jpg", "jpeg"]:
            path = os.path.join(folder, f"logo_ipb.{ext}")
            if os.path.exists(path):
                with open(path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode()
                return (
                    '<div class="logo-bar">'
                    f'<img src="data:{mime[ext]};base64,{b64}" '
                    'alt="Logo Institut Pertanian Bogor" title="Institut Pertanian Bogor (IPB University)">'
                    "</div>"
                )
    return ""


_logo_html = html_logo_bar()
if _logo_html:
    st.markdown(_logo_html, unsafe_allow_html=True)


# Konfigurasi opsional untuk informasi tim & kontak
TIM_PENYUSUN = []
KONTAK_EMAIL = ""


def halaman_home(df_data, kecamatan_aktif, ada_data_bencana, ada_data_meteo):
    """Halaman beranda berorientasi produk: seluruh bagian informasi utama
    (Tentang Platform, Kapabilitas Utama, Modul & Fitur Utama, Sumber Data &
    Metode) ditampilkan langsung tanpa pemilih, disertai Alur Penggunaan
    interaktif dengan tombol Sebelumnya/Selanjutnya yang sinkron."""
    bulan_singkat = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "Mei",
        "Jun",
        "Jul",
        "Agu",
        "Sep",
        "Okt",
        "Nov",
        "Des",
    ]

    # --- Hero ---
    st.markdown(
        f"""
<div class="hero">
  <div class="hero-kicker">🛰️ Departemen Geofisika dan Meteorologi · IPB University</div>
  <div class="hero-title">Dashboard Pemantauan Bencana<br>Kabupaten Bogor</div>
  <div class="hero-sub">Platform pemantauan kebencanaan terpadu yang mengintegrasikan
  catatan kejadian bencana dengan parameter meteorologi di seluruh kecamatan
  untuk mendukung mitigasi berbasis data.</div>
  <div class="hero-chips">
    <span>🗺️ {len(KECAMATAN_BOGOR)} Kecamatan</span>
    <span>⚠️ {len(TYPE_COLUMN_MAP)} Jenis Bencana</span>
    <span>🧭 Peta Analisis</span>
    <span>📖 Buku Saku Digital</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )
    st.caption(
        "Gunakan panel pengaturan di sidebar untuk mengunggah dataset dan menyesuaikan filter, "
        "lalu buka tab **Dashboard**, **Peta Interaktif**, **Peta Analisis**, atau **Buku Saku**."
    )

    # --- Tentang Platform & Kapabilitas Utama (Langsung Tampil Semua) ---
    st.markdown("### Tentang Platform & Kapabilitas Utama")
    kiri, kanan = st.columns([1.05, 1.15], gap="medium")
    with kiri:
        with st.container(border=True):
            st.markdown("#### Tentang Platform")
            st.markdown(
                """
Tingginya dinamika cuaca dan variasi topografi di 40 kecamatan Kabupaten Bogor
menuntut pemantauan kebencanaan yang cepat dan terintegrasi. Platform ini
menghubungkan catatan kejadian bencana dengan parameter meteorologi wilayah
untuk mendukung pemetaan kerawanan dan perencanaan mitigasi berbasis data.
"""
            )
            st.markdown(
                '<div class="interactive-panel">'
                "<b>🔗 Integrasi Multi-Sumber:</b> Menggabungkan log kejadian lapangan dengan data "
                "observasi maupun reanalisis cuaca secara otomatis dalam satu alur kerja."
                "</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                '<div class="interactive-panel" style="border-left-color:#0284C7;">'
                "<b>📍 Evaluasi Berbasis Wilayah:</b> Menyajikan perbandingan kondisi cuaca dan "
                "frekuensi kejadian secara komparatif hingga tingkat kecamatan."
                "</div>",
                unsafe_allow_html=True,
            )

    with kanan:
        with st.container(border=True):
            st.markdown("#### Kapabilitas Utama")
            kapabilitas_items = [
                (
                    "Pemetaan Spasial & Temporal",
                    "🗺️",
                    "#0F766E",
                    "Visualisasi sebaran kejadian berdasarkan jenis bencana, rentang waktu, dan tingkat keparahan dampak.",
                ),
                (
                    "Analisis Keterkaitan Cuaca",
                    "🌦️",
                    "#0284C7",
                    "Evaluasi kondisi curah hujan, suhu, kelembapan, dan angin terhadap kejadian hidrometeorologi per kecamatan.",
                ),
                (
                    "Indeks Risiko Komposit",
                    "📊",
                    "#D97706",
                    "Pemeringkatan tingkat kerawanan antar-kecamatan untuk menentukan prioritas pemantauan.",
                ),
                (
                    "Peta Analisis Multibencana",
                    "🧭",
                    "#4F46E5",
                    "Penyajian peta tematik terpadu untuk evaluasi spasial bulanan.",
                ),
            ]
            for judul_k, ikon_k, warna_k, desc_k in kapabilitas_items:
                st.markdown(
                    f'<div class="interactive-panel" style="border-left-color:{warna_k}; padding:11px 14px;">'
                    f"<b>{ikon_k} {escape(judul_k)}:</b> {escape(desc_k)}"
                    f"</div>",
                    unsafe_allow_html=True,
                )

    # --- Modul & Fitur Utama (Langsung Tampil Semua + Ringkasan Kontekstual) ---
    st.markdown("### Modul & Fitur Utama")
    jml_peta_ada = sum(1 for (t, b) in PERIODE_PETA if cari_file_peta(b, t)[0] is not None)
    rata_kep_str = f"{df_data['keparahan'].mean():.2f} / 5.0" if len(df_data) > 0 else "-"
    top_j_str = (
        f"Dominan: {df_data['jenis_bencana'].value_counts().idxmax()}"
        if len(df_data) > 0
        else "8 kategori bencana"
    )

    fitur = [
        (
            "Sebaran Kejadian",
            "📍",
            "Peta titik kejadian per jenis bencana, dengan ukuran penanda yang merepresentasikan indeks keparahan dampak.",
            f"{len(df_data):,} titik · Rata-rata keparahan {rata_kep_str}".replace(",", "."),
        ),
        (
            "Tren & Komposisi",
            "📈",
            "Dinamika frekuensi kejadian bulanan, proporsi jenis bencana, serta pemeringkatan wilayah dengan kejadian tertinggi.",
            f"{top_j_str} ({df_data['jenis_bencana'].nunique() if len(df_data) else 0} jenis)",
        ),
        (
            "Meteorologi di Titik Kejadian",
            "🌡️",
            "Sorot titik pada peta untuk meninjau jenis bencana, tanggal kejadian, kecamatan, dan profil parameter meteorologinya.",
            f"4 parameter cuaca · {len(kecamatan_aktif)} kecamatan aktif",
        ),
        (
            "Peta Analisis",
            "🗂️",
            "Peta analisis spasial multibencana terpadu yang dikurasi secara bulanan (Sep 2024 – Des 2025).",
            f"{jml_peta_ada} peta tematik tersedia di direktori",
        ),
    ]
    for kolom, (judul, ikon, isi, meta_badge) in zip(st.columns(len(fitur)), fitur):
        with kolom:
            with st.container(border=True):
                st.markdown(f"**{ikon} {judul}**")
                st.caption(isi)
                st.markdown(f'<span class="pill-badge">{escape(meta_badge)}</span>', unsafe_allow_html=True)

    # --- Alur Penggunaan (Navigasi Sebelumnya & Selanjutnya Tersinkronisasi Penuh) ---
    st.markdown("### Alur Penggunaan")
    langkah_alur = [
        (
            "Siapkan data",
            "Pada panel sidebar, unggah berkas CSV kejadian bencana (format laporan BPBD Kabupaten Bogor) "
            "dan berkas meteorologi (CSV/Excel). Mendukung unggahan satu file, banyak file, maupun satu folder, "
            "atau gunakan dataset simulasi bawaan.",
        ),
        (
            "Atur filter",
            "Sesuaikan parameter tahun, bulan, jenis bencana, dan cakupan wilayah kecamatan di sidebar.",
        ),
        (
            "Eksplorasi analisis",
            "Buka tab **Dashboard** untuk meninjau peta sebaran OpenStreetMap, interpretasi cuaca per kecamatan, "
            "tren bulanan, dan indikator meteorologi.",
        ),
        (
            "Tinjau peta interaktif dan peta analisis",
            "Tab **Peta Interaktif** menampilkan jumlah kejadian per kecamatan (klik kecamatan untuk fokus, "
            "panel dampak mengikuti pilihan). Lalu buka tab **Peta Analisis** dan pilih periode bulan untuk "
            "evaluasi spasial multibencana.",
        ),
    ]

    total_langkah = len(langkah_alur)
    step_labels = [f"Langkah {i + 1}: {judul}" for i, (judul, _) in enumerate(langkah_alur)]

    if "home_step_idx" not in st.session_state:
        st.session_state["home_step_idx"] = 0
    st.session_state["home_step_idx"] = max(0, min(st.session_state["home_step_idx"], total_langkah - 1))

    if "home_step_seg" not in st.session_state or st.session_state["home_step_seg"] not in step_labels:
        st.session_state["home_step_seg"] = step_labels[st.session_state["home_step_idx"]]

    def _on_step_seg_change():
        pilihan = st.session_state.get("home_step_seg")
        if pilihan in step_labels:
            st.session_state["home_step_idx"] = step_labels.index(pilihan)

    def _on_step_prev():
        baru = max(0, st.session_state.get("home_step_idx", 0) - 1)
        st.session_state["home_step_idx"] = baru
        st.session_state["home_step_seg"] = step_labels[baru]

    def _on_step_next():
        baru = min(total_langkah - 1, st.session_state.get("home_step_idx", 0) + 1)
        st.session_state["home_step_idx"] = baru
        st.session_state["home_step_seg"] = step_labels[baru]

    if hasattr(st, "segmented_control"):
        st.segmented_control(
            "Pilih Langkah",
            step_labels,
            key="home_step_seg",
            on_change=_on_step_seg_change,
            label_visibility="collapsed",
        )
    else:
        st.radio(
            "Pilih Langkah",
            step_labels,
            horizontal=True,
            key="home_step_seg",
            on_change=_on_step_seg_change,
            label_visibility="collapsed",
        )

    idx_s = st.session_state["home_step_idx"]
    st.progress((idx_s + 1) / total_langkah, text=f"Tahap {idx_s + 1} dari {total_langkah}")
    judul_s, isi_s = langkah_alur[idx_s]
    with st.container(border=True):
        st.markdown(
            f'<span class="step-badge">{idx_s + 1}</span> <b>{judul_s}.</b> {isi_s}',
            unsafe_allow_html=True,
        )
        nav1, nav2, _ = st.columns([1.2, 1.2, 3.6])
        nav1.button(
            "← Sebelumnya",
            disabled=(idx_s == 0),
            key="home_step_prev",
            on_click=_on_step_prev,
            use_container_width=True,
        )
        nav2.button(
            "Selanjutnya →",
            disabled=(idx_s == total_langkah - 1),
            key="home_step_next",
            on_click=_on_step_next,
            type="primary",
            use_container_width=True,
        )

    # --- Sekilas Data ---
    st.markdown("### Sekilas Data")
    if ada_data_bencana:
        st.caption(
            "Ringkasan agregat seluruh periode dari dataset kejadian bencana yang diunggah (kecamatan aktif)."
        )
    else:
        st.caption(
            "Ringkasan agregat seluruh periode pada dataset simulasi bawaan. Unggah CSV kejadian bencana di sidebar untuk menampilkan data operasional."
        )
    if len(df_data) > 0:
        tgl_min, tgl_max = df_data["tanggal"].min(), df_data["tanggal"].max()
        periode = f"{bulan_singkat[tgl_min.month - 1]} {tgl_min.year} – {bulan_singkat[tgl_max.month - 1]} {tgl_max.year}"
        jenis_top = df_data["jenis_bencana"].value_counts().idxmax()
        kec_top = df_data["kecamatan"].value_counts().idxmax()
        stat_items = [
            ("📊 Total kejadian", f"{len(df_data):,}".replace(",", ".")),
            ("⚠️ Jenis terbanyak", jenis_top),
            ("📍 Kecamatan terbanyak", kec_top),
            ("🗓️ Periode data", periode),
        ]
        for kolom, (label, value) in zip(st.columns(4), stat_items):
            with kolom:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="mini-stat-card">'
                        f'<div class="mini-stat-label">{label}</div>'
                        f'<div class="mini-stat-value">{value}</div>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )

    # --- Sumber Data dan Metode (Langsung Tampil Semua) ---
    st.markdown("### Sumber Data dan Metode")
    m1, m2 = st.columns(2, gap="medium")
    with m1:
        with st.container(border=True):
            st.markdown("**Sumber Data**")
            st.markdown(
                "- **Kejadian bencana:** catatan laporan kejadian bencana BPBD Kabupaten Bogor "
                "(jenis, waktu, koordinat lokasi, korban jiwa, dan rumah terdampak).\n"
                "- **Meteorologi:** parameter curah hujan, suhu udara, kelembapan relatif, dan kecepatan angin per kecamatan.\n"
                "- **Peta analisis:** hasil pemodelan dan analisis spasial multibencana per bulan."
            )
    with m2:
        with st.container(border=True):
            st.markdown("**Metodologi Perhitungan**")
            st.markdown(
                "- **Intensitas hujan:** klasifikasi harian standar BMKG (ringan 5–20, sedang 20–50, "
                "lebat 50–100, sangat lebat di atas 100 mm/hari).\n"
                "- **Indeks keparahan (1–5):** skala komposit dampak terhadap korban jiwa, luka-luka, kerusakan rumah, "
                "dan jumlah pengungsi.\n"
                "- **Indeks risiko (0–100):** pembobotan gabungan frekuensi kejadian (45%), rata-rata keparahan (30%), "
                "dan curah hujan wilayah (25%)."
            )
            st.markdown(
                '<span class="pill-badge" style="border-color:#38BDF8;">Ringan: 5–20 mm/hari</span>'
                '<span class="pill-badge" style="border-color:#0D9488;">Sedang: 20–50 mm/hari</span>'
                '<span class="pill-badge" style="border-color:#F59E0B;">Lebat: 50–100 mm/hari</span>'
                '<span class="pill-badge" style="border-color:#DC2626;">Sangat Lebat: >100 mm/hari</span>',
                unsafe_allow_html=True,
            )

    # --- FAQ (Interaktif dengan Pencarian & Buka Semua) ---
    st.markdown("### Pertanyaan yang Sering Diajukan")
    faq_list = [
        (
            "Apa arti ukuran titik pada peta sebaran kejadian?",
            "Ukuran titik merepresentasikan indeks keparahan, yakni indikator dampak kejadian terhadap "
            "penduduk dan bangunan rumah. Ukuran ini menunjukkan besaran dampak relatif, bukan luas cakupan "
            "fisik genangan atau area terdampak.",
        ),
        (
            "Bagaimana perbandingan indeks risiko ini dengan IRBI BNPB?",
            "Indeks risiko pada platform ini merupakan indikator komposit tingkat kecamatan untuk pemeringkatan "
            "komparatif internal. Indeks Risiko Bencana Indonesia (IRBI) resmi dari BNPB disusun pada level "
            "kabupaten/kota menggunakan parameter bahaya, kerentanan, dan kapasitas daerah.",
        ),
        (
            "Mengapa beberapa kecamatan tidak tampil saat data meteorologi diunggah?",
            "Untuk menjaga konsistensi analisis keterkaitan cuaca, sistem hanya menampilkan irisan kecamatan "
            "yang memiliki catatan kejadian bencana sekaligus data meteorologi yang valid. Daftar kecamatan "
            "yang belum lengkap diinformasikan pada panel sidebar.",
        ),
        (
            "Format berkas data apa saja yang didukung oleh sistem?",
            "Sistem mendukung berkas CSV format standar laporan BPBD Kabupaten Bogor maupun tabel ringkas "
            "(kolom tanggal, jenis_bencana, kecamatan). Data meteorologi mendukung format CSV maupun Excel (.xlsx), "
            "baik struktur harian per parameter (ERA5/CHIRPS) maupun rekap per kecamatan.",
        ),
        (
            "Apa perbedaan tab Dashboard dan Peta Analisis?",
            "Dashboard menyajikan visualisasi dinamis yang diolah langsung dari data unggahan dan merespons "
            "filter pengguna. Peta Analisis menampilkan peta hasil analisis spasial multibencana terkurasi "
            "untuk masing-masing bulan.",
        ),
    ]

    faq_col1, faq_col2 = st.columns([3, 1])
    kata_kunci_faq = faq_col1.text_input(
        "Cari pertanyaan",
        placeholder="Cari topik pertanyaan (mis. IRBI, titik, format, meteorologi)...",
        label_visibility="collapsed",
        key="home_faq_search",
    )
    buka_semua_faq = faq_col2.toggle("Buka semua", value=False, key="home_faq_expand_all")

    faq_terfilter = [
        (tanya, jawab)
        for tanya, jawab in faq_list
        if not kata_kunci_faq.strip()
        or kata_kunci_faq.strip().lower() in tanya.lower()
        or kata_kunci_faq.strip().lower() in jawab.lower()
    ]
    if not faq_terfilter:
        st.caption("Tidak ada pertanyaan yang cocok dengan kata kunci pencarian.")
    else:
        for tanya, jawab in faq_terfilter:
            with st.expander(tanya, expanded=buka_semua_faq):
                st.write(jawab)

    # --- Catatan Metodologi & Cakupan Data ---
    st.info(
        "**Catatan Metodologi & Cakupan Data:** Koordinat titik tengah kecamatan digunakan sebagai referensi "
        "spasial cadangan apabila koordinat lokasi kejadian tidak tersedia pada laporan. Nilai indeks keparahan "
        "dan indeks risiko merupakan metrik komposit untuk pemeringkatan komparatif antar-wilayah, dan dapat "
        "disesuaikan dengan parameter kajian teknis lanjutan untuk kebutuhan pelaporan resmi."
    )

    # --- Kolaborasi & Rujukan Data ---
    st.markdown("### Kolaborasi & Rujukan Data")
    st.markdown(
        "Dikembangkan oleh tim **Departemen Geofisika dan Meteorologi, IPB University** dengan rujukan "
        "data operasional dari **BPBD Kabupaten Bogor** (pencatatan kejadian bencana) serta standar "
        "klasifikasi meteorologi dari **BMKG**."
    )
    st.markdown(
        '<span class="pill-badge">🎓 Departemen Geofisika dan Meteorologi · IPB University</span>'
        '<span class="pill-badge">🛡️ BPBD Kabupaten Bogor</span>'
        '<span class="pill-badge">🌦️ Standar Klasifikasi BMKG</span>',
        unsafe_allow_html=True,
    )
    if TIM_PENYUSUN:
        st.markdown("**Tim pengembang:**\n" + "\n".join(f"- {nama}" for nama in TIM_PENYUSUN))
    if KONTAK_EMAIL:
        st.markdown(f"**Kontak:** {KONTAK_EMAIL}")

    st.markdown("---")
    st.markdown(
        '<div class="home-footer">© 2026 Departemen Geofisika dan Meteorologi, IPB University · '
        "Sistem Informasi Pemantauan Kebencanaan Kabupaten Bogor</div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# TAB PETA INTERAKTIF (gaya peta BNPB, khusus Kabupaten Bogor)
# ---------------------------------------------------------------------------

GEO_KECAMATAN_PATH = os.path.join("geo", "kecamatan_kab_bogor.geojson")
PETA_BASEMAP = os.environ.get("PETA_BASEMAP", "carto-positron")
_GEO_ALIAS = {"kelapanunggal": "Klapanunggal", "bojonggede": "Bojonggede",
              "rancabungur": "Rancabungur", "tajurhalang": "Tajurhalang"}
JENIS_IKON = {
    "Banjir": "🌊", "Tanah Longsor": "⛰️", "Karhutla": "🔥", "Angin Kencang": "🌪️",
    "Kekeringan": "🏜️", "Gerakan Tanah": "🪨", "Gempa Bumi": "📳", "Non Alam": "🦠",
}
KELAS_PETA = [
    (0, 0, "#E2E8F0", "0"),
    (1, 5, "#10B981", "1 – 5"),
    (6, 15, "#F59E0B", "6 – 15"),
    (16, 10**9, "#DC2626", "> 15"),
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
    st.markdown("## Peta Interaktif Kejadian Multibencana — Kabupaten Bogor")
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
                marker=dict(opacity=0.76, line=dict(color="#ffffff", width=1)),
                selected=dict(marker=dict(opacity=0.76)), unselected=dict(marker=dict(opacity=0.76)),
                name="Kecamatan",
            ))
            if fokus != "Semua kecamatan" and fokus in nama_geo:
                fig.add_trace(go.Choroplethmap(
                    geojson=gj, locations=[fokus], z=[0], featureidkey="id",
                    colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                    marker=dict(opacity=1, line=dict(color="#0F766E", width=3.5)),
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
        except TypeError:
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


PETA_ANALISIS_DIR = "peta_analisis"
NAMA_BULAN_LIST = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
                   "September", "Oktober", "November", "Desember"]
PERIODE_PETA = [(2024, m) for m in NAMA_BULAN_LIST[8:]] + [(2025, m) for m in NAMA_BULAN_LIST]


def slug_bulan_peta(nama: str) -> str:
    return nama.strip().lower().replace(" ", "_")


def cari_file_peta(bulan: str, tahun: int):
    slug = slug_bulan_peta(bulan)
    for ext in ["png", "jpg", "jpeg", "html"]:
        path = os.path.join(PETA_ANALISIS_DIR, f"peta_multi_bencana_{slug}_{tahun}.{ext}")
        if os.path.exists(path):
            return path, ext
    return None, None


BUKU_SAKU_URL = "https://heyzine.com/flip-book/c4310aa4ab.html"
QR_BUKU_SAKU_B64 = (
    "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"
)


def muat_qr_buku_saku() -> tuple[str, bytes]:
    """Mengembalikan (base64_str, raw_bytes) untuk QR code Buku Saku.
    Memprioritaskan berkas lokal `qr_buku_saku.png/.jpg` di folder `logos/` atau
    direktori utama apabila tersedia, dengan fallback otomatis ke QR bawaan."""
    for folder in [LOGO_DIR, "."]:
        for ext in ["png", "jpg", "jpeg"]:
            path = os.path.join(folder, f"qr_buku_saku.{ext}")
            if os.path.exists(path):
                with open(path, "rb") as f:
                    raw = f.read()
                return base64.b64encode(raw).decode("ascii"), raw
    return QR_BUKU_SAKU_B64, base64.b64decode(QR_BUKU_SAKU_B64)


def halaman_buku_saku():
    """Halaman tab Buku Saku: menampilkan flipbook interaktif Heyzine secara
    tertanam (embedded) beserta kartu QR code kontras tinggi untuk akses cepat
    di perangkat seluler dan keperluan sosialisasi lapangan."""
    st.markdown(
        """
<div class="buku-saku-banner">
  <div class="hero-kicker">📖 Panduan Lapangan & Edukasi Kebencanaan</div>
  <div class="buku-saku-title">Buku Saku Kesiapsiagaan &amp; Mitigasi Bencana</div>
  <div class="buku-saku-desc">
    Baca buku saku digital secara interaktif langsung dari dashboard atau pindai QR code
    di samping untuk membuka versi seluler (mobile) di lapangan tanpa perlu menginstal aplikasi tambahan.
  </div>
  <div class="hero-chips" style="margin-top:12px;">
    <span>📑 Flipbook Interaktif (Heyzine)</span>
    <span>📱 Akses Cepat via QR Code</span>
    <span>🌧️ Kabupaten Bogor</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    kol_flipbook, kol_qr = st.columns([1.85, 1.0], gap="large")

    with kol_flipbook:
        with st.container(border=True):
            hdr_kiri, hdr_kanan = st.columns([1.3, 1.0], vertical_alignment="center")
            with hdr_kiri:
                st.markdown("#### 📘 Pratinjau Buku Saku Interaktif")
                st.caption("Klik tepi halaman atau gunakan tombol panah untuk membalik halaman.")
            with hdr_kanan:
                opsi_tinggi = {
                    "Ringkas (540 px)": 540,
                    "Standar (660 px)": 660,
                    "Lega (780 px)": 780,
                }
                pilihan_tinggi = _ui_segmented_control(
                    "Tinggi Tampilan Flipbook",
                    list(opsi_tinggi.keys()),
                    default="Standar (660 px)",
                    key="buku_saku_tinggi_seg",
                )
                tinggi_iframe = opsi_tinggi.get(pilihan_tinggi, 660)

            st.components.v1.iframe(BUKU_SAKU_URL, height=tinggi_iframe, scrolling=True)

            act_kiri, act_kanan = st.columns([1.35, 1.0], vertical_alignment="center")
            with act_kiri:
                st.caption(
                    "Apabila pratinjau tidak termuat karena pembatasan jaringan atau peramban, "
                    "buka buku saku langsung pada tab baru."
                )
            with act_kanan:
                st.link_button(
                    "🔗 Buka Layar Penuh di Tab Baru",
                    BUKU_SAKU_URL,
                    use_container_width=True,
                )

    with kol_qr:
        with st.container(border=True):
            st.markdown("#### 📱 Akses Cepat QR Code")
            st.caption("Pindai kode QR menggunakan kamera ponsel untuk membuka buku saku.")

            qr_b64_aktif, qr_bytes_aktif = muat_qr_buku_saku()
            st.markdown(
                f"""
<div class="qr-showcase-box">
  <img src="data:image/png;base64,{qr_b64_aktif}"
       alt="QR Code Buku Saku Kesiapsiagaan Bencana menuju flipbook Heyzine"
       title="Pindai QR Code untuk membuka Buku Saku Digital">
  <div class="qr-showcase-label">PINDAI UNTUK MEMBUKA BUKU SAKU</div>
  <div class="qr-showcase-sub">Heyzine Digital Flipbook · Kompatibel iOS &amp; Android</div>
</div>
""",
                unsafe_allow_html=True,
            )

            st.download_button(
                "⬇️ Unduh QR Code (PNG)",
                data=qr_bytes_aktif,
                file_name="qr_buku_saku_kebencanaan.png",
                mime="image/png",
                use_container_width=True,
                key="download_qr_buku_saku",
            )

            st.markdown("**Tautan Langsung:**")
            st.code(BUKU_SAKU_URL, language=None)

            langkah_qr = [
                ("Pindai QR Code", "Arahkan kamera ponsel atau pemindai QR ke gambar di atas."),
                ("Buka Flipbook", "Ketuk tautan yang muncul untuk membaca langsung di peramban."),
                ("Siap Dibagikan", "Gunakan berkas PNG hasil unduhan untuk poster, laporan, atau paparan."),
            ]
            for idx, (judul_s, desc_s) in enumerate(langkah_qr, start=1):
                st.markdown(
                    f'<div class="interactive-panel" style="padding:10px 12px; margin-bottom:8px;">'
                    f'<span class="step-badge" style="width:22px; height:22px; font-size:0.76rem;">{idx}</span>'
                    f"<b>{escape(judul_s)}:</b> {escape(desc_s)}"
                    f"</div>",
                    unsafe_allow_html=True,
                )


tab_home, tab_utama, tab_peta_interaktif, tab_peta_analisis, tab_buku_saku = st.tabs(
    ["Beranda", "Dashboard", "Peta Interaktif", "Peta Analisis", "Buku Saku"]
)

with tab_home:
    halaman_home(df_all, kecamatan_aktif, ada_data_bencana, ada_data_meteo)

_PLOTLY_CONFIG = {"displayModeBar": "hover", "displaylogo": False, "responsive": True}

# Konfigurasi khusus grafik (bukan peta): toolbar ringkas + ekspor PNG resolusi tinggi.
_PLOTLY_CONFIG_CHART = {
    "displayModeBar": "hover",
    "displaylogo": False,
    "responsive": True,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"],
    "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "grafik_multibencana_bogor"},
}

# Token warna grafik (selaras CSS) — dipakai seluruh grafik non-peta.
CHART_FONT = "Plus Jakarta Sans, IBM Plex Sans, Inter, sans-serif"
CHART_MUTED = "rgba(100, 116, 139, 0.95)"
CHART_GRID = "rgba(148, 163, 184, 0.18)"
CHART_ACCENT = "#14B8A6"


def _hex_rgba(hex_warna: str, alpha: float) -> str:
    """Mengubah #RRGGBB menjadi rgba(r,g,b,a) untuk isian area transparan."""
    h = str(hex_warna).lstrip("#")
    if len(h) != 6:
        return f"rgba(100,116,139,{alpha})"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _gaya_plotly_modern(fig, height: int = 310, show_legend: bool = True, x_grid: bool = False, y_grid: bool = True):
    """Gaya visual grafik modern: latar transparan (adaptif light/dark), tipografi
    Plus Jakarta Sans, kisi titik-titik halus, legenda berbentuk pil, tooltip gelap
    mengambang, dan transisi halus saat data berubah."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=CHART_FONT, size=12),
        margin=dict(l=8, r=18, t=36 if show_legend else 14, b=10),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            bgcolor="rgba(0,0,0,0)",
            title_text="",
            font=dict(size=11.5),
            itemsizing="constant",
            itemwidth=30,
            itemclick="toggleothers",
            itemdoubleclick="toggle",
        ),
        hoverlabel=dict(
            bgcolor="rgba(15, 23, 42, 0.96)",
            bordercolor="rgba(45, 212, 191, 0.6)",
            font=dict(color="#F8FAFC", size=12.5, family=CHART_FONT),
            align="left",
            namelength=-1,
        ),
        transition=dict(duration=350, easing="cubic-in-out"),
        uniformtext=dict(minsize=10, mode="hide"),
        bargap=0.32,
    )
    fig.update_xaxes(
        showgrid=x_grid,
        gridcolor=CHART_GRID,
        griddash="dot",
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=11, color=CHART_MUTED),
        title_font=dict(size=11.5, color=CHART_MUTED),
        automargin=True,
    )
    fig.update_yaxes(
        showgrid=y_grid,
        gridcolor=CHART_GRID,
        griddash="dot",
        zeroline=False,
        showline=False,
        ticks="",
        tickfont=dict(size=11, color=CHART_MUTED),
        title_font=dict(size=11.5, color=CHART_MUTED),
        automargin=True,
    )
    return fig


with tab_utama:
    # ---------------------------------------------------------------------------
    # 6. HEADER & BARIS KPI
    # ---------------------------------------------------------------------------

    st.markdown("## Pemantauan Kejadian Multibencana — Kabupaten Bogor")
    st.markdown(
        '<p class="dash-caption">Departemen Geofisika dan Meteorologi, IPB '
        "University · Cakupan Kabupaten Bogor.</p>",
        unsafe_allow_html=True,
    )
    if not ada_data_bencana or not ada_data_meteo:
        bagian_kurang = []
        if not ada_data_bencana:
            bagian_kurang.append("kejadian bencana")
        if not ada_data_meteo:
            bagian_kurang.append("meteorologi")
        st.markdown(
            '<div class="proto-note">📌 Dataset '
            + " & ".join(bagian_kurang)
            + " saat ini menggunakan <b>data simulasi bawaan</b>. Unggah berkas CSV/Excel "
            "di sidebar untuk menampilkan data operasional.</div>",
            unsafe_allow_html=True,
        )
    elif len(kecamatan_aktif) < len(KECAMATAN_BOGOR):
        st.markdown(
            f'<div class="proto-note">📌 Dashboard menampilkan '
            f"<b>{len(kecamatan_aktif)} dari {len(KECAMATAN_BOGOR)} kecamatan</b> — "
            "wilayah lainnya belum memiliki kelengkapan data kejadian bencana <i>dan</i> data "
            "meteorologi sekaligus (lihat rincian di sidebar).</div>",
            unsafe_allow_html=True,
        )

    # Banner status filter interaktif dari klik grafik (jika ada)
    filter_grafik_jenis = st.session_state.get("dash_chart_filter_jenis")
    if filter_grafik_jenis and filter_grafik_jenis in df["jenis_bencana"].unique():
        fg_c1, fg_c2 = st.columns([4, 1])
        fg_c1.info(f"🔎 Sorotan interaktif grafik aktif pada jenis bencana: **{filter_grafik_jenis}**")
        if fg_c2.button("Reset Sorotan", key="reset_chart_filter_jenis", use_container_width=True):
            st.session_state["dash_chart_filter_jenis"] = None
            st.rerun()
        df_view = df[df["jenis_bencana"] == filter_grafik_jenis]
    else:
        st.session_state["dash_chart_filter_jenis"] = None
        df_view = df

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric(
        "Total kejadian",
        f"{len(df_view):,}".replace(",", "."),
        help="Jumlah total kejadian bencana sesuai filter aktif.",
    )
    col2.metric(
        "Korban meninggal",
        f"{int(df_view['meninggal'].sum()):,}".replace(",", "."),
        help="Akumulasi korban meninggal dunia (jiwa).",
    )
    col3.metric(
        "Korban mengungsi",
        f"{int(df_view['mengungsi'].sum()):,}".replace(",", "."),
        help="Akumulasi penduduk mengungsi (jiwa).",
    )
    col4.metric(
        "Rumah terdampak",
        f"{int(df_view['rumah_terdampak'].sum()):,}".replace(",", "."),
        help="Total unit rumah rusak ringan, sedang, berat, terendam, dan terancam.",
    )
    n_tinggi = int((df_risk["kategori_risiko"] == "Tinggi").sum())
    col5.metric(
        "Kecamatan risiko tinggi",
        f"{n_tinggi} / {len(kecamatan_aktif)}",
        help="Kecamatan dengan indeks risiko komposit > 66 (skala 0–100).",
    )

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 7 & 8. PETA SEBARAN INTERAKTIF + TREN & KOMPOSISI MODERN
    # ---------------------------------------------------------------------------

    left, right = st.columns([1.55, 1], gap="medium")

    with left:
        st.markdown("#### Sebaran kejadian multibencana")
        st.caption(
            "Ukuran titik = indeks keparahan relatif kejadian. Arahkan kursor ke titik untuk meninjau "
            "jenis bencana, tanggal, kecamatan, dan parameter meteorologi rata-ratanya."
        )

        # Opsi penanda titik pusat referensi kecamatan
        tampil_centroid = st.checkbox(
            "Tampilkan titik pusat kecamatan referensi",
            value=False,
            key="dash_map_centroid",
            help="Menandai titik tengah administratif 40 kecamatan pada peta.",
        )

        if meteo_dari_file:
            df_peta = df_view.merge(
                df_meteo[
                    [
                        "kecamatan",
                        "curah_hujan_mm_hari",
                        "kategori_intensitas",
                        "suhu_c",
                        "kelembaban_persen",
                        "kecepatan_angin_kmh",
                    ]
                ],
                on="kecamatan",
                how="left",
            )
        else:
            df_peta = df_view.copy()
        df_peta["_hover"] = [
            teks_hover_titik(r, meteo_dari_file) for _, r in df_peta.iterrows()
        ]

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
                    customdata=np.stack(
                        [
                            sub["kecamatan"].astype(str),
                            sub["jenis_bencana"].astype(str),
                            sub["tanggal"].dt.strftime("%d %b %Y"),
                            sub["keparahan"].astype(str),
                        ],
                        axis=-1,
                    ),
                    hoverinfo="text",
                    marker=dict(
                        size=sub["keparahan"] * 3.2 + 6,
                        color=PALETTE.get(jenis, "#64748B"),
                        opacity=0.86,
                    ),
                )
            )

        if tampil_centroid:
            df_cent = pd.DataFrame(
                [k for k in KECAMATAN_BOGOR if k["n"] in set(kecamatan_aktif)]
            )
            if not df_cent.empty:
                fig_map.add_trace(
                    go.Scattermap(
                        lat=df_cent["lat"],
                        lon=df_cent["lon"],
                        mode="markers",
                        name="Pusat Kecamatan",
                        text=[f"<b>Pusat Kec. {escape(n)}</b>" for n in df_cent["n"]],
                        hoverinfo="text",
                        marker=dict(size=6, color="#0F766E", opacity=0.75),
                    )
                )

        fig_map.update_layout(
            map=dict(
                style="open-street-map",
                center=MAP_CENTER,
                zoom=MAP_ZOOM,
            ),
            margin=dict(l=0, r=0, t=0, b=0),
            height=430,
            legend=dict(orientation="h", y=-0.03),
            hoverlabel=dict(
                bgcolor="rgba(15, 23, 42, 0.94)",
                bordercolor="rgba(20, 184, 166, 0.55)",
                font=dict(color="#F8FAFC", size=12),
                align="left",
            ),
        )

        try:
            map_selection = st.plotly_chart(
                fig_map,
                use_container_width=True,
                key="dash_scatter_map",
                on_select="rerun",
                selection_mode=["points", "box", "lasso"],
                config=_PLOTLY_CONFIG,
            )
        except TypeError:
            st.plotly_chart(fig_map, use_container_width=True, config=_PLOTLY_CONFIG)
            map_selection = None

        # Ringkasan interaktif titik yang dipilih/di-lasso di peta
        selected_pts = []
        if map_selection and isinstance(map_selection, dict):
            selected_pts = map_selection.get("selection", {}).get("points", [])
        if selected_pts:
            kec_terpilih_peta = sorted(
                {
                    p["customdata"][0]
                    for p in selected_pts
                    if isinstance(p.get("customdata"), (list, tuple)) and len(p["customdata"]) >= 1
                }
            )
            st.markdown(
                f'<div class="inspector-card">'
                f"<b>📍 Titik Terpilih pada Peta:</b> {len(selected_pts)} kejadian"
                + (
                    f" di kecamatan: <b>{', '.join(escape(k) for k in kec_terpilih_peta)}</b>"
                    if kec_terpilih_peta
                    else ""
                )
                + "</div>",
                unsafe_allow_html=True,
            )

        st.markdown("##### Interpretasi kejadian dan meteorologi")
        if df_view.empty:
            st.info("Tidak ada kejadian pada filter saat ini.")
        else:
            st.caption(
                "Pilih kecamatan (atau klik batang kecamatan pada grafik) untuk meninjau "
                "keterkaitan kejadian bencana dengan kondisi meteorologinya."
            )
            daftar_kec_interp = list(df_view["kecamatan"].value_counts().index)
            default_idx_interp = 0

            # Sinkronisasi jika user mengklik kecamatan dari grafik batang
            kec_dari_grafik = st.session_state.get("dash_clicked_kec")
            if kec_dari_grafik and kec_dari_grafik in daftar_kec_interp:
                default_idx_interp = daftar_kec_interp.index(kec_dari_grafik)
                st.session_state["dash_kec_interp"] = kec_dari_grafik
                st.session_state["dash_clicked_kec"] = None
            elif selected_pts:
                for p in selected_pts:
                    cd = p.get("customdata")
                    if isinstance(cd, (list, tuple)) and len(cd) >= 1 and cd[0] in daftar_kec_interp:
                        default_idx_interp = daftar_kec_interp.index(cd[0])
                        break

            kec_interp = st.selectbox(
                "Pilih kecamatan",
                daftar_kec_interp,
                index=default_idx_interp,
                key="dash_kec_interp",
            )
            df_kec = df_view[df_view["kecamatan"] == kec_interp]
            rata_meteo = df_meteo[KOLOM_METEO_NILAI].mean()
            m_kec = None
            rank_hujan = None
            if meteo_dari_file:
                baris_m = df_meteo[df_meteo["kecamatan"] == kec_interp]
                if len(baris_m):
                    m_kec = baris_m.iloc[0]
                    urut = df_meteo["curah_hujan_mm_hari"].rank(ascending=False, method="min")
                    rank_hujan = int(urut[baris_m.index[0]])
            with st.container(border=True):
                st.markdown(
                    "\n".join(
                        f"- {k}"
                        for k in susun_interpretasi(
                            df_kec, kec_interp, m_kec, rata_meteo, rank_hujan, len(df_meteo)
                        )
                    )
                )

        # --- Grafik Tren Bulanan Modern & Interaktif ---
        st.markdown("#### Dinamika & tren kejadian")
        st.caption(
            "Arahkan kursor untuk membandingkan seluruh jenis bencana sekaligus, atau klik item legenda untuk mengisolasi kategori."
        )

        tc1, tc2, tc3 = st.columns([1.3, 1, 1])
        tipe_tren = tc1.selectbox(
            "Model Grafik",
            ["Area Gradien (Spline)", "Batang Membulat", "Garis Spline"],
            index=0,
            key="dash_trend_type",
        )
        periode_tren = tc2.selectbox(
            "Agregasi Waktu",
            ["Bulanan", "Kuartalan", "Tahunan"],
            index=0,
            key="dash_trend_period",
        )
        tampil_rata_tren = tc3.checkbox(
            "Garis Rata-Rata",
            value=True,
            key="dash_trend_avg",
        )

        df_trend = df_view.copy()
        if not df_trend.empty:
            if periode_tren == "Bulanan":
                df_trend["periode"] = df_trend["tanggal"].dt.to_period("M").astype(str)
            elif periode_tren == "Kuartalan":
                df_trend["periode"] = df_trend["tanggal"].dt.to_period("Q").astype(str)
            else:
                df_trend["periode"] = df_trend["tanggal"].dt.year.astype(str)

            trend_agg = (
                df_trend.groupby(["periode", "jenis_bencana"])
                .size()
                .reset_index(name="jumlah")
                .sort_values("periode")
            )
            labels_tren = {"periode": "", "jumlah": "Jumlah kejadian", "jenis_bencana": "Jenis"}

            if tipe_tren == "Area Gradien (Spline)":
                fig_trend = px.area(
                    trend_agg,
                    x="periode",
                    y="jumlah",
                    color="jenis_bencana",
                    color_discrete_map=PALETTE,
                    labels=labels_tren,
                )
                fig_trend.update_traces(
                    mode="lines+markers",
                    line=dict(width=2.6, shape="spline"),
                    marker=dict(size=6.5, line=dict(width=1.4, color="#FFFFFF")),
                    hovertemplate="<b>%{fullData.name}</b>: %{y} kejadian<extra></extra>",
                )
                for tr in fig_trend.data:
                    tr.fillcolor = _hex_rgba(PALETTE.get(tr.name, "#64748B"), 0.16)
            elif tipe_tren == "Batang Membulat":
                fig_trend = px.bar(
                    trend_agg,
                    x="periode",
                    y="jumlah",
                    color="jenis_bencana",
                    color_discrete_map=PALETTE,
                    labels=labels_tren,
                )
                fig_trend.update_traces(
                    marker_cornerradius=6,
                    marker_line_width=0,
                    hovertemplate="<b>%{fullData.name}</b>: %{y} kejadian<extra></extra>",
                )
                fig_trend.update_layout(bargap=0.28)
            else:
                fig_trend = px.line(
                    trend_agg,
                    x="periode",
                    y="jumlah",
                    color="jenis_bencana",
                    markers=True,
                    color_discrete_map=PALETTE,
                    labels=labels_tren,
                )
                fig_trend.update_traces(
                    line=dict(width=2.8, shape="spline"),
                    marker=dict(size=7, line=dict(width=1.5, color="#FFFFFF")),
                    hovertemplate="<b>%{fullData.name}</b>: %{y} kejadian<extra></extra>",
                )

            if tampil_rata_tren and not trend_agg.empty:
                rata_per_periode = trend_agg.groupby("periode")["jumlah"].sum().mean()
                fig_trend.add_hline(
                    y=rata_per_periode,
                    line_dash="dot",
                    line_width=1.8,
                    line_color="#14B8A6",
                    annotation_text=f"Rata-rata total: {rata_per_periode:.1f}/periode",
                    annotation_position="top left",
                    annotation_font=dict(size=11, color="#0F766E"),
                    annotation_bgcolor="rgba(20, 184, 166, 0.12)",
                    annotation_bordercolor="rgba(20, 184, 166, 0.45)",
                    annotation_borderpad=3,
                )

            _gaya_plotly_modern(fig_trend, height=315, show_legend=True)
            fig_trend.update_layout(hovermode="x unified", hoverlabel=dict(bgcolor="rgba(15, 23, 42, 0.96)"))
            fig_trend.update_xaxes(
                showspikes=True,
                spikemode="across",
                spikesnap="cursor",
                spikedash="dot",
                spikethickness=1,
                spikecolor="#14B8A6",
            )
            st.plotly_chart(fig_trend, use_container_width=True, key="dash_trend_chart", config=_PLOTLY_CONFIG_CHART)
        else:
            st.info("Tidak ada data tren pada filter saat ini.")

    with right:
        # --- Grafik Komposisi Jenis Bencana Modern & Interaktif ---
        st.markdown("#### Komposisi jenis bencana")
        tipe_comp = _ui_segmented_control(
            "Tipe Visualisasi Komposisi",
            ["Donut Ring", "Treemap", "Batang Membulat"],
            default="Donut Ring",
            key="dash_comp_type",
        )
        comp = df["jenis_bencana"].value_counts().reset_index()
        comp.columns = ["jenis_bencana", "jumlah"]

        if not comp.empty:
            total_comp = int(comp["jumlah"].sum())
            if tipe_comp == "Donut Ring":
                fig_comp = go.Figure(
                    data=[
                        go.Pie(
                            labels=comp["jenis_bencana"],
                            values=comp["jumlah"],
                            hole=0.68,
                            sort=True,
                            direction="clockwise",
                            rotation=90,
                            pull=[0.04] + [0] * (len(comp) - 1),
                            marker=dict(
                                colors=[PALETTE.get(k, "#64748B") for k in comp["jenis_bencana"]],
                                line=dict(color="rgba(255,255,255,0.85)", width=2),
                            ),
                            textposition="inside",
                            textinfo="percent",
                            textfont=dict(color="#FFFFFF", size=11),
                            insidetextorientation="horizontal",
                            hovertemplate=(
                                "<b>%{label}</b><br>"
                                "Jumlah: <b>%{value}</b> kejadian<br>"
                                "Proporsi: %{percent}<extra></extra>"
                            ),
                        )
                    ]
                )
                fig_comp.update_layout(
                    annotations=[
                        dict(
                            text=f"<b>{total_comp:,}</b><br><span style='font-size:11px;opacity:0.75'>Kejadian</span>".replace(",", "."),
                            x=0.5,
                            y=0.5,
                            font=dict(size=20, family="IBM Plex Sans, sans-serif"),
                            showarrow=False,
                        )
                    ]
                )
            elif tipe_comp == "Treemap":
                fig_comp = px.treemap(
                    comp,
                    path=["jenis_bencana"],
                    values="jumlah",
                    color="jenis_bencana",
                    color_discrete_map=PALETTE,
                )
                fig_comp.update_traces(
                    textinfo="label+value+percent root",
                    marker=dict(cornerradius=10, line=dict(width=3, color="rgba(255,255,255,0.9)")),
                    textfont=dict(color="#FFFFFF", size=13),
                    tiling=dict(pad=4),
                    hovertemplate="<b>%{label}</b><br>Jumlah: %{value}<br>Proporsi: %{percentRoot:.1%}<extra></extra>",
                )
            else:
                comp_sorted = comp.sort_values("jumlah", ascending=True)
                fig_comp = go.Figure(
                    go.Bar(
                        x=comp_sorted["jumlah"],
                        y=comp_sorted["jenis_bencana"],
                        orientation="h",
                        marker=dict(
                            color=[PALETTE.get(k, "#64748B") for k in comp_sorted["jenis_bencana"]],
                            cornerradius=8,
                        ),
                        text=comp_sorted["jumlah"],
                        textposition="outside",
                        cliponaxis=False,
                        hovertemplate="<b>%{y}</b>: %{x} kejadian<extra></extra>",
                    )
                )

            _gaya_plotly_modern(
                fig_comp,
                height=265,
                show_legend=(tipe_comp == "Donut Ring"),
                x_grid=False,
                y_grid=False,
            )
            if tipe_comp == "Donut Ring":
                fig_comp.update_layout(
                    height=350,
                    legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5, font=dict(size=11)),
                    margin=dict(l=4, r=4, t=8, b=100),
                )
            if tipe_comp == "Batang Membulat":
                fig_comp.update_xaxes(showticklabels=False, linecolor="rgba(0,0,0,0)")
                fig_comp.update_yaxes(linecolor="rgba(0,0,0,0)")

            try:
                comp_sel = st.plotly_chart(
                    fig_comp,
                    use_container_width=True,
                    key="dash_comp_chart",
                    on_select="rerun",
                    selection_mode="points",
                    config=_PLOTLY_CONFIG_CHART,
                )
            except TypeError:
                st.plotly_chart(fig_comp, use_container_width=True, config=_PLOTLY_CONFIG_CHART)
                comp_sel = None

            if comp_sel and isinstance(comp_sel, dict):
                pts_c = comp_sel.get("selection", {}).get("points", [])
                if pts_c:
                    klik_j = pts_c[0].get("label") or pts_c[0].get("y")
                    if klik_j in comp["jenis_bencana"].values and klik_j != st.session_state.get("dash_chart_filter_jenis"):
                        st.session_state["dash_chart_filter_jenis"] = klik_j
                        st.rerun()
            st.caption("Klik segmen/batang grafik untuk menyorot jenis bencana tertentu di seluruh dashboard.")
        else:
            st.info("Belum ada data komposisi jenis bencana.")

        # --- Grafik Sebaran per Kecamatan Modern & Interaktif ---
        st.markdown("#### Peringkat wilayah terdampak")
        st.caption("Klik batang kecamatan untuk langsung membuka analisis meteorologinya di panel kiri.")

        kc1, kc2 = st.columns([1.25, 1])
        metrik_kec = kc1.selectbox(
            "Metrik Peringkat",
            ["Jumlah Kejadian", "Indeks Risiko", "Rumah Terdampak"],
            index=0,
            key="dash_kec_metric",
        )
        limit_kec = kc2.selectbox(
            "Jumlah Tampil",
            ["Top 10", "Top 15", "Semua"],
            index=0,
            key="dash_kec_limit",
        )

        if not df_view.empty:
            agg_kec = (
                df_view.groupby("kecamatan")
                .agg(
                    jumlah=("kecamatan", "size"),
                    rumah_terdampak=("rumah_terdampak", "sum"),
                )
                .reset_index()
                .merge(
                    df_risk[["kecamatan", "indeks_risiko", "kategori_risiko"]],
                    on="kecamatan",
                    how="left",
                )
            )
            kol_sort = {
                "Jumlah Kejadian": "jumlah",
                "Indeks Risiko": "indeks_risiko",
                "Rumah Terdampak": "rumah_terdampak",
            }[metrik_kec]

            agg_kec = agg_kec.sort_values(kol_sort, ascending=False)
            if limit_kec == "Top 10":
                agg_kec = agg_kec.head(10)
            elif limit_kec == "Top 15":
                agg_kec = agg_kec.head(15)
            agg_kec = agg_kec.sort_values(kol_sort, ascending=True)

            val_fmt = "%{x:.1f}" if kol_sort == "indeks_risiko" else "%{x:,}"
            fig_kec = go.Figure(
                go.Bar(
                    x=agg_kec[kol_sort],
                    y=agg_kec["kecamatan"],
                    orientation="h",
                    marker=dict(
                        color=agg_kec[kol_sort],
                        colorscale=[[0.0, "#38BDF8"], [0.45, "#0D9488"], [0.8, "#F59E0B"], [1.0, "#DC2626"]],
                        cornerradius=8,
                    ),
                    text=agg_kec[kol_sort],
                    texttemplate=val_fmt,
                    textposition="outside",
                    cliponaxis=False,
                    customdata=np.stack(
                        [
                            agg_kec["jumlah"].astype(str),
                            agg_kec["indeks_risiko"].astype(str),
                            agg_kec["kategori_risiko"].astype(str),
                            agg_kec["rumah_terdampak"].astype(str),
                        ],
                        axis=-1,
                    ),
                    hovertemplate=(
                        "<b>Kecamatan %{y}</b><br>"
                        "Jumlah kejadian: <b>%{customdata[0]}</b><br>"
                        "Indeks risiko: <b>%{customdata[1]}</b> (%{customdata[2]})<br>"
                        "Rumah terdampak: <b>%{customdata[3]}</b> unit<extra></extra>"
                    ),
                )
            )
            _gaya_plotly_modern(
                fig_kec,
                height=max(320, 29 * len(agg_kec)),
                show_legend=False,
                x_grid=False,
                y_grid=False,
            )
            fig_kec.update_xaxes(showticklabels=False, linecolor="rgba(0,0,0,0)")
            fig_kec.update_yaxes(linecolor="rgba(0,0,0,0)")

            try:
                kec_sel = st.plotly_chart(
                    fig_kec,
                    use_container_width=True,
                    key="dash_kec_chart",
                    on_select="rerun",
                    selection_mode="points",
                    config=_PLOTLY_CONFIG_CHART,
                )
            except TypeError:
                st.plotly_chart(fig_kec, use_container_width=True, config=_PLOTLY_CONFIG_CHART)
                kec_sel = None

            if kec_sel and isinstance(kec_sel, dict):
                pts_k = kec_sel.get("selection", {}).get("points", [])
                if pts_k:
                    klik_kec = pts_k[0].get("y")
                    if klik_kec and klik_kec in df_view["kecamatan"].values:
                        st.session_state["dash_clicked_kec"] = klik_kec
                        st.rerun()
        else:
            st.info("Tidak ada data kecamatan pada filter saat ini.")

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 10. INDIKATOR METEOROLOGI INTERAKTIF PER KECAMATAN
    # ---------------------------------------------------------------------------

    st.markdown("#### Indikator meteorologi")
    st.caption(
        f"Nilai rata-rata untuk {len(kecamatan_aktif)} kecamatan aktif."
        if meteo_dari_file
        else "Nilai rata-rata seluruh kecamatan (dataset simulasi)."
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Curah Hujan (mm/hari)", _fmt(df_meteo["curah_hujan_mm_hari"].mean(), 1))
    m2.metric("Suhu (°C)", _fmt(df_meteo["suhu_c"].mean(), 1))
    m3.metric("Kelembaban (%)", _fmt(df_meteo["kelembaban_persen"].mean(), 0))
    m4.metric("Kecepatan Angin (km/jam)", _fmt(df_meteo["kecepatan_angin_kmh"].mean(), 1))

    tab1, tab2 = st.tabs(["Curah hujan per kecamatan", "Tabel indikator lengkap"])

    with tab1:
        pm1, pm2 = st.columns([2.2, 1])
        param_meteo_opsi = {
            "Curah Hujan (mm/hari)": ("curah_hujan_mm_hari", "mm/hari"),
            "Suhu (°C)": ("suhu_c", "°C"),
            "Kelembaban (%)": ("kelembaban_persen", "%"),
            "Kecepatan Angin (km/jam)": ("kecepatan_angin_kmh", "km/jam"),
        }
        param_meteo_pilih = pm1.selectbox(
            "Parameter meteorologi yang divisualisasikan",
            list(param_meteo_opsi.keys()),
            index=0,
            key="dash_meteo_param",
        )
        tampil_garis_meteo = pm2.checkbox(
            "Tampilkan garis rata-rata wilayah",
            value=True,
            key="dash_meteo_avg_line",
        )
        kol_m_aktif, satuan_m = param_meteo_opsi[param_meteo_pilih]
        meteo_sorted = df_meteo.dropna(subset=[kol_m_aktif]).sort_values(
            kol_m_aktif, ascending=True
        )

        if not meteo_sorted.empty:
            custom_m = np.stack(
                [
                    meteo_sorted["curah_hujan_mm_hari"].apply(lambda v: _fmt(v, 1)),
                    meteo_sorted["kategori_intensitas"].astype(str),
                    meteo_sorted["suhu_c"].apply(lambda v: _fmt(v, 1)),
                    meteo_sorted["kelembaban_persen"].apply(lambda v: _fmt(v, 0)),
                    meteo_sorted["kecepatan_angin_kmh"].apply(lambda v: _fmt(v, 1)),
                ],
                axis=-1,
            )
            hover_m = (
                "<b>Kecamatan %{y}</b><br>"
                "Curah hujan: <b>%{customdata[0]} mm/hari</b> (%{customdata[1]})<br>"
                "Suhu udara: %{customdata[2]} °C · Kelembaban: %{customdata[3]}%<br>"
                "Kecepatan angin: %{customdata[4]} km/jam<extra></extra>"
            )

            if kol_m_aktif == "curah_hujan_mm_hari":
                fig_meteo = go.Figure()
                for kat_nama, kat_warna in PALETTE_INTENSITAS_HUJAN.items():
                    sub_m = meteo_sorted[meteo_sorted["kategori_intensitas"] == kat_nama]
                    if sub_m.empty:
                        continue
                    sub_custom = np.stack(
                        [
                            sub_m["curah_hujan_mm_hari"].apply(lambda v: _fmt(v, 1)),
                            sub_m["kategori_intensitas"].astype(str),
                            sub_m["suhu_c"].apply(lambda v: _fmt(v, 1)),
                            sub_m["kelembaban_persen"].apply(lambda v: _fmt(v, 0)),
                            sub_m["kecepatan_angin_kmh"].apply(lambda v: _fmt(v, 1)),
                        ],
                        axis=-1,
                    )
                    fig_meteo.add_trace(
                        go.Bar(
                            x=sub_m[kol_m_aktif],
                            y=sub_m["kecamatan"],
                            orientation="h",
                            name=kat_nama,
                            marker=dict(color=kat_warna, cornerradius=7),
                            text=sub_m[kol_m_aktif],
                            texttemplate="%{x:.1f}",
                            textposition="outside",
                            cliponaxis=False,
                            customdata=sub_custom,
                            hovertemplate=hover_m,
                        )
                    )
                fig_meteo.update_layout(
                    barmode="overlay",
                    yaxis=dict(categoryorder="array", categoryarray=meteo_sorted["kecamatan"].tolist()),
                )
            else:
                skala_param = (
                    [[0.0, "#38BDF8"], [0.45, "#0D9488"], [0.8, "#F59E0B"], [1.0, "#DC2626"]]
                    if kol_m_aktif in ("suhu_c", "kecepatan_angin_kmh")
                    else [[0.0, "#F59E0B"], [0.5, "#0D9488"], [1.0, "#0284C7"]]
                )
                fig_meteo = go.Figure(
                    go.Bar(
                        x=meteo_sorted[kol_m_aktif],
                        y=meteo_sorted["kecamatan"],
                        orientation="h",
                        marker=dict(
                            color=meteo_sorted[kol_m_aktif],
                            colorscale=skala_param,
                            cornerradius=7,
                        ),
                        text=meteo_sorted[kol_m_aktif],
                        texttemplate="%{x:.1f}",
                        textposition="outside",
                        cliponaxis=False,
                        customdata=custom_m,
                        hovertemplate=hover_m,
                    )
                )

            if tampil_garis_meteo:
                rata_m_val = meteo_sorted[kol_m_aktif].mean()
                fig_meteo.add_vline(
                    x=rata_m_val,
                    line_dash="dot",
                    line_width=1.8,
                    line_color="#14B8A6",
                    annotation_text=f"Rata-rata: {rata_m_val:.1f} {satuan_m}",
                    annotation_position="top right",
                    annotation_font=dict(size=11, color="#0F766E"),
                    annotation_yshift=26,
                    annotation_bgcolor="rgba(20, 184, 166, 0.12)",
                    annotation_bordercolor="rgba(20, 184, 166, 0.45)",
                    annotation_borderpad=3,
                )

            _gaya_plotly_modern(
                fig_meteo,
                height=max(260, 32 * len(meteo_sorted)),
                show_legend=(kol_m_aktif == "curah_hujan_mm_hari"),
                x_grid=False,
                y_grid=False,
            )
            fig_meteo.update_xaxes(showticklabels=False, linecolor="rgba(0,0,0,0)")
            fig_meteo.update_layout(margin=dict(t=64 if tampil_garis_meteo else 40))
            fig_meteo.update_yaxes(linecolor="rgba(0,0,0,0)")
            st.plotly_chart(fig_meteo, use_container_width=True, key="dash_meteo_bar", config=_PLOTLY_CONFIG_CHART)
        else:
            st.info(f"Data {param_meteo_pilih} belum tersedia pada dataset aktif.")

    with tab2:
        tm_c1, tm_c2 = st.columns([2, 1.2])
        cari_kec_meteo = tm_c1.text_input(
            "Cari kecamatan",
            placeholder="Ketik nama kecamatan...",
            key="dash_meteo_table_search",
        )
        kat_meteo_opsi = ["Semua kategori"] + sorted(
            df_meteo["kategori_intensitas"].dropna().unique().tolist()
        )
        kat_meteo_pilih = tm_c2.selectbox(
            "Filter kategori hujan",
            kat_meteo_opsi,
            index=0,
            key="dash_meteo_table_cat",
        )

        tabel_meteo = df_meteo[
            [
                "kecamatan",
                "curah_hujan_mm_hari",
                "kategori_intensitas",
                "suhu_c",
                "kelembaban_persen",
                "kecepatan_angin_kmh",
            ]
        ].sort_values("curah_hujan_mm_hari", ascending=False).copy()

        if cari_kec_meteo.strip():
            tabel_meteo = tabel_meteo[
                tabel_meteo["kecamatan"].str.contains(cari_kec_meteo.strip(), case=False, na=False)
            ]
        if kat_meteo_pilih != "Semua kategori":
            tabel_meteo = tabel_meteo[tabel_meteo["kategori_intensitas"] == kat_meteo_pilih]

        tabel_meteo.columns = [
            "Kecamatan",
            "Curah Hujan (mm/hari)",
            "Kategori",
            "Suhu (°C)",
            "Kelembaban (%)",
            "Angin (km/jam)",
        ]

        col_cfg_meteo = {}
        if hasattr(st, "column_config"):
            max_ch = float(max(1.0, df_meteo["curah_hujan_mm_hari"].max(skipna=True) or 100.0))
            col_cfg_meteo = {
                "Curah Hujan (mm/hari)": st.column_config.ProgressColumn(
                    "Curah Hujan (mm/hari)",
                    format="%.1f",
                    min_value=0.0,
                    max_value=max_ch,
                ),
                "Kelembaban (%)": st.column_config.ProgressColumn(
                    "Kelembaban (%)",
                    format="%.0f%%",
                    min_value=0.0,
                    max_value=100.0,
                ),
            }

        st.dataframe(
            tabel_meteo,
            use_container_width=True,
            hide_index=True,
            column_config=col_cfg_meteo,
        )

    st.markdown("---")

    # ---------------------------------------------------------------------------
    # 11. LOG KEJADIAN TERBARU INTERAKTIF + PANEL DETAIL KEJADIAN
    # ---------------------------------------------------------------------------

    st.markdown("#### Log kejadian terbaru")
    st.caption(
        "Gunakan pencarian, filter status, dan pengurutan di bawah ini. Klik salah satu baris "
        "kejadian untuk meninjau detail koordinat, dampak, dan kondisi meteorologi kecamatannya."
    )

    lg1, lg2, lg3, lg4 = st.columns([1.8, 1.3, 1.1, 0.9])
    cari_log = lg1.text_input(
        "Cari di log kejadian",
        placeholder="Cari kecamatan, jenis bencana, atau status...",
        key="dash_log_search",
    )
    status_tersedia = sorted(df_view["status"].dropna().unique().tolist())
    status_log_pilih = lg2.multiselect(
        "Filter Status",
        status_tersedia,
        default=[],
        placeholder="Semua status",
        key="dash_log_status",
    )
    urut_log = lg3.selectbox(
        "Urutkan",
        ["Terbaru", "Terlama", "Keparahan Tertinggi", "Rumah Terdampak Terbanyak"],
        index=0,
        key="dash_log_sort",
    )
    jumlah_baris_log = lg4.selectbox(
        "Tampilkan",
        ["30 baris", "50 baris", "100 baris", "Semua"],
        index=0,
        key="dash_log_limit",
    )

    df_log_src = df_view.copy()
    if cari_log.strip():
        q_log = cari_log.strip()
        mask_log = (
            df_log_src["kecamatan"].str.contains(q_log, case=False, na=False)
            | df_log_src["jenis_bencana"].str.contains(q_log, case=False, na=False)
            | df_log_src["status"].str.contains(q_log, case=False, na=False)
        )
        df_log_src = df_log_src[mask_log]
    if status_log_pilih:
        df_log_src = df_log_src[df_log_src["status"].isin(status_log_pilih)]

    if urut_log == "Terbaru":
        df_log_src = df_log_src.sort_values("tanggal", ascending=False)
    elif urut_log == "Terlama":
        df_log_src = df_log_src.sort_values("tanggal", ascending=True)
    elif urut_log == "Keparahan Tertinggi":
        df_log_src = df_log_src.sort_values(["keparahan", "tanggal"], ascending=[False, False])
    else:
        df_log_src = df_log_src.sort_values(["rumah_terdampak", "tanggal"], ascending=[False, False])

    if jumlah_baris_log != "Semua":
        n_lim = int(jumlah_baris_log.split()[0])
        df_log_src = df_log_src.head(n_lim)

    df_log_src = df_log_src.reset_index(drop=True)

    log_cols = [
        "tanggal",
        "jenis_bencana",
        "kecamatan",
        "meninggal",
        "mengungsi",
        "rumah_terdampak",
        "keparahan",
        "status",
    ]
    df_log = df_log_src[log_cols].copy()
    df_log["tanggal"] = df_log["tanggal"].dt.strftime("%d %b %Y")
    df_log.columns = [
        "Tanggal",
        "Jenis",
        "Kecamatan",
        "Meninggal",
        "Mengungsi",
        "Rumah Terdampak",
        "Keparahan",
        "Status",
    ]

    col_cfg_log = {}
    if hasattr(st, "column_config"):
        col_cfg_log = {
            "Keparahan": st.column_config.ProgressColumn(
                "Keparahan (1–5)",
                format="%.1f",
                min_value=0.0,
                max_value=5.0,
            ),
            "Meninggal": st.column_config.NumberColumn("Meninggal", format="%d"),
            "Mengungsi": st.column_config.NumberColumn("Mengungsi", format="%d"),
            "Rumah Terdampak": st.column_config.NumberColumn("Rumah Terdampak", format="%d"),
        }

    try:
        log_sel = st.dataframe(
            df_log,
            use_container_width=True,
            hide_index=True,
            column_config=col_cfg_log,
            key="dash_log_table",
            on_select="rerun",
            selection_mode="single-row",
        )
    except TypeError:
        st.dataframe(df_log, use_container_width=True, hide_index=True)
        log_sel = None

    # Panel Inspeksi Detail Baris Terpilih pada Log Kejadian
    selected_rows = []
    if log_sel and isinstance(log_sel, dict):
        selected_rows = log_sel.get("selection", {}).get("rows", [])
    if selected_rows and 0 <= selected_rows[0] < len(df_log_src):
        row_detail = df_log_src.iloc[selected_rows[0]]
        kec_row = str(row_detail["kecamatan"])
        meteo_row = df_meteo[df_meteo["kecamatan"] == kec_row]
        meteo_info_str = "Data meteorologi simulasi/tidak tersedia."
        if len(meteo_row):
            mr = meteo_row.iloc[0]
            meteo_info_str = (
                f"Curah hujan: <b>{_fmt(mr['curah_hujan_mm_hari'])} mm/hari</b> ({mr['kategori_intensitas']}) · "
                f"Suhu: <b>{_fmt(mr['suhu_c'])} °C</b> · "
                f"Kelembaban: <b>{_fmt(mr['kelembaban_persen'], 0)}%</b> · "
                f"Angin: <b>{_fmt(mr['kecepatan_angin_kmh'])} km/jam</b>"
            )
        st.markdown(
            f'<div class="inspector-card">'
            f'<div style="font-size:1rem; font-weight:700; margin-bottom:6px;">'
            f"🔍 Detail Kejadian Terpilih — {escape(str(row_detail['jenis_bencana']))} di Kecamatan {escape(kec_row)}"
            f"</div>"
            f'<div style="font-size:0.88rem; line-height:1.6;">'
            f"<b>Tanggal:</b> {row_detail['tanggal'].strftime('%d %B %Y')} · "
            f"<b>Status:</b> {escape(str(row_detail['status']))} · "
            f"<b>Indeks Keparahan:</b> {float(row_detail['keparahan']):.1f} / 5.0 · "
            f"<b>Koordinat:</b> {float(row_detail['lat']):.4f}, {float(row_detail['lon']):.4f}<br>"
            f"<b>Dampak:</b> Meninggal {int(row_detail['meninggal'])} jiwa · "
            f"Mengungsi {int(row_detail['mengungsi'])} jiwa · "
            f"Rumah terdampak {int(row_detail['rumah_terdampak'])} unit<br>"
            f"<b>Profil Meteorologi Kecamatan:</b> {meteo_info_str}"
            f"</div></div>",
            unsafe_allow_html=True,
        )

    dl_c1, dl_c2 = st.columns([3, 1])
    dl_c1.caption(
        f"Menampilkan {len(df_log)} kejadian. Indeks risiko disusun sebagai metrik komposit "
        "tingkat kecamatan untuk pemeringkatan komparatif antar-wilayah."
    )
    if not df_log.empty:
        csv_log = df_log.to_csv(index=False).encode("utf-8-sig")
        dl_c2.download_button(
            "⬇️ Unduh Log (CSV)",
            data=csv_log,
            file_name="log_kejadian_multibencana_bogor.csv",
            mime="text/csv",
            key="download_log_csv",
        )

with tab_peta_interaktif:
    halaman_peta_interaktif(df_all, kecamatan_aktif)

with tab_peta_analisis:
    st.markdown("### Peta Hasil Analisis Multibencana")
    st.caption(
        "Peta hasil analisis kebencanaan Kabupaten Bogor yang memuat seluruh jenis bencana "
        "secara terpadu per bulan (September 2024 – Desember 2025). Pilih tahun dan bulan di bawah ini."
    )

    periode_ada = [(t, b) for (t, b) in PERIODE_PETA if cari_file_peta(b, t)[0] is not None] or PERIODE_PETA
    tahun_opsi_peta = sorted({t for t, _ in periode_ada})

    kol_t, kol_b, _ = st.columns([1, 1, 2])
    with kol_t:
        tahun_peta_pilih = st.selectbox("Tahun", tahun_opsi_peta, index=0, key="peta_analisis_tahun")
    bulan_opsi_peta = [b for t, b in periode_ada if t == tahun_peta_pilih]
    with kol_b:
        bulan_peta_pilih = st.selectbox("Bulan", bulan_opsi_peta, index=0, key=f"peta_analisis_bulan_{tahun_peta_pilih}")

    path_peta, ext_peta = cari_file_peta(bulan_peta_pilih, tahun_peta_pilih)
    if path_peta is None:
        st.warning(
            f"Berkas peta multibencana bulan **{bulan_peta_pilih}** belum ditemukan. Taruh "
            f"file peta di folder `{PETA_ANALISIS_DIR}/` (sejajar dengan main.py) "
            f"dengan nama `peta_multi_bencana_{slug_bulan_peta(bulan_peta_pilih)}_{tahun_peta_pilih}.png` (atau "
            ".jpg/.jpeg untuk gambar statis, .html untuk peta interaktif hasil ekspor "
            "Folium/Kepler.gl/dst.)."
        )
    elif ext_peta == "html":
        with open(path_peta, "r", encoding="utf-8") as f:
            html_peta = f.read()
        if hasattr(st, "iframe"):
            st.iframe(html_peta, height=650)
        else:
            st.components.v1.html(html_peta, height=650, scrolling=True)
    else:
        st.image(
            path_peta,
            caption=f"Peta multibencana {bulan_peta_pilih} {tahun_peta_pilih} — Kabupaten Bogor",
            use_container_width=True,
        )

with tab_buku_saku:
    halaman_buku_saku()
