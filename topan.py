import streamlit as st
import pandas as pd
import ast
from datetime import datetime, timedelta
from fpdf import FPDF
import os
import gspread
from google.oauth2.service_account import Credentials
import io
import time
import hashlib
from streamlit_searchbox import st_searchbox
from rapidfuzz import process, fuzz

COMPANY_NAME = "PT. THEA THEO STATIONARY"
SLOGAN = "Office & School Supplies Solution"
ADDR = "Komp. Ruko Modernland Cipondoh Blok. AR No. 27, Tangerang"
OFFICE_PHONE = "(021) 55780659"

# ── Akun Sales & Marketing (login per-orang, password beda-beda) ──
# Idealnya diisi lewat st.secrets["users"] di Streamlit Cloud, contoh format
# .streamlit/secrets.toml:
#
# [users.asin]
# password = "xxxxx"
# name = "Asin"
# title = "Koordinator Sales & Marketing"
# wa = "0815-8199-775"
# email = "alattulis.tts@gmail.com"
#
# [users.artini]
# password = "yyyyy"
# name = "Artini"
# title = "Sales Executive"
# wa = "08xx-xxxx-xxxx"
# email = "artini.tts@gmail.com"
#
# [users.topan]
# password = "zzzzz"
# name = "Topan"
# title = "Sales Executive"
# wa = "08xx-xxxx-xxxx"
# email = "topan.@gmail.com"
def _load_users():
    if "users" in st.secrets:
        return {uname: dict(cfg) for uname, cfg in st.secrets["users"].items()}
    # Fallback dev-only kalau secrets belum diisi. GANTI password ini sebelum deploy!
    return {
        "asin": {
            "password": "asin123", "name": "Asin", "title": "Koordinator Sales & Marketing",
            "wa": "0815-8199-775", "email": "alattulis.tts@gmail.com",
        },
        "artini": {
            "password": "artini123", "name": "Artini", "title": "Sales Executive",
            "wa": "08xx-xxxx-xxxx", "email": "artini.tts@gmail.com",
        },
        "topan": {
            "password": "topan123", "name": "Topan", "title": "Sales Executive",
            "wa": "08xx-xxxx-xxxx", "email": "topan.tts@gmail.com",
        },
    }

USERS = _load_users()

COLOR_NAVY = (0, 40, 85)
COLOR_GOLD = (184, 134, 11)
COLOR_TEXT = (30, 30, 30)

st.set_page_config(
    page_title=COMPANY_NAME,
    layout="wide",
    page_icon="📎",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Playfair+Display:wght@700&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
    -webkit-tap-highlight-color: transparent;
    -webkit-text-size-adjust: 100%;
}
#MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}

.stApp {
    background: linear-gradient(135deg, #f0f4f8 0%, #e8edf5 50%, #f5f0e8 100%);
    min-height: 100vh;
}

.block-container {
    padding: 0.6rem 0.8rem 3rem 0.8rem !important;
    max-width: 100% !important;
}
@media (min-width: 768px) {
    .block-container {
        padding: 1.2rem 2.5rem 3rem 2.5rem !important;
        max-width: 1280px !important;
        margin: 0 auto !important;
    }
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #002855 0%, #003d7a 40%, #001f42 100%) !important;
    border-right: 3px solid #B8860B;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span:not([data-baseweb]),
[data-testid="stSidebar"] label { color: #e8edf5 !important; }

.topnav-container {
    background: linear-gradient(135deg, #002855 0%, #003d7a 100%);
    border-radius: 14px;
    padding: 10px;
    margin-bottom: 18px;
    border-bottom: 3px solid #B8860B;
    box-shadow: 0 6px 20px rgba(0,40,85,0.3);
}

.top-header {
    background: linear-gradient(135deg, #002855 0%, #004080 60%, #002855 100%);
    border-radius: 12px; padding: 16px 18px; margin-bottom: 16px;
    border-bottom: 4px solid #B8860B;
    box-shadow: 0 8px 32px rgba(0,40,85,0.3); position: relative; overflow: hidden;
}
.top-header-title {
    font-family: 'Playfair Display', serif; font-size: 1.25rem;
    font-weight: 700; color: white; margin: 0; line-height: 1.2;
}
.top-header-subtitle {
    font-size: 0.68rem; color: #B8860B; letter-spacing: 0.1em;
    text-transform: uppercase; font-weight: 600; margin-top: 3px;
}
.top-header-badge {
    display: inline-block; background: rgba(184,134,11,0.2);
    border: 1px solid #B8860B; color: #f0c040; padding: 4px 12px;
    border-radius: 20px; font-size: 0.7rem; font-weight: 600;
    letter-spacing: 0.06em; margin-top: 8px;
}
@media (min-width: 768px) {
    .top-header { padding: 28px 36px; border-radius: 16px; margin-bottom: 28px; }
    .top-header-title { font-size: 1.85rem; }
}

.section-title {
    font-family: 'Playfair Display', serif; font-size: 1rem;
    color: #002855; font-weight: 700; border-left: 4px solid #B8860B;
    padding-left: 10px; margin: 14px 0 10px 0;
}

.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stTextArea > div > div > textarea {
    color: #1e1e1e !important;
    border-radius: 10px !important;
    border: 1.5px solid #c8d6e5 !important;
    background: white !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-size: 1rem !important;
    padding: 12px 14px !important;
    min-height: 48px !important;
    -webkit-appearance: none;
}
.stTextInput > div > div > input::placeholder,
.stNumberInput > div > div > input::placeholder,
.stTextArea > div > div > textarea::placeholder {
    color: #9fb3c8 !important;
    opacity: 1 !important;
}
.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: #002855 !important;
    box-shadow: 0 0 0 3px rgba(0,40,85,0.1) !important;
    outline: none !important;
}

[data-testid="stSelectbox"] > div > div {
    border-radius: 10px !important; border: 1.5px solid #c8d6e5 !important;
    background: white !important; color: #1e1e1e !important; min-height: 48px !important;
}
[data-testid="stMultiSelect"] > div > div {
    border-radius: 10px !important; border: 1.5px solid #c8d6e5 !important;
    background: white !important; color: #1e1e1e !important; min-height: 48px !important;
}
[data-testid="stSelectbox"] span,
[data-testid="stMultiSelect"] span { color: #1e1e1e !important; }

[data-testid="stSelectbox"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSelectbox"] div[role="combobox"] p,
[data-baseweb="select"] div[data-testid="stMarkdownContainer"] p {
    color: #1e1e1e !important;
}

[data-baseweb="select"] [data-baseweb="option"],
[data-baseweb="popover"] li,
ul[role="listbox"] li {
    color: #1e1e1e !important; background: white !important;
    padding: 12px 16px !important; font-size: 0.95rem !important;
}

/* ── FIX: teks pencarian di dropdown (selectbox/multiselect) jadi putih/samar ──
   BaseWeb kadang nge-set warna teks input pakai -webkit-text-fill-color yang
   menang duluan dibanding `color` biasa, jadi harus ditimpa juga. */
[data-baseweb="select"] input,
[data-baseweb="select"] input[type="text"],
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input,
div[data-baseweb="select"] div input {
    color: #1e1e1e !important;
    -webkit-text-fill-color: #1e1e1e !important;
    background: white !important;
    caret-color: #1e1e1e !important;
}
[data-baseweb="select"] input::placeholder,
[data-testid="stSelectbox"] input::placeholder,
[data-testid="stMultiSelect"] input::placeholder {
    color: #9fb3c8 !important;
    -webkit-text-fill-color: #9fb3c8 !important;
}

section.main .stTextInput > label,
section.main .stTextInput label,
section.main .stSelectbox > label,
section.main .stSelectbox label,
section.main .stNumberInput > label,
section.main .stNumberInput label,
section.main .stMultiSelect > label,
section.main .stMultiSelect label,
section.main .stCheckbox > label,
section.main .stCheckbox label,
section.main .stTextArea > label,
section.main .stTextArea label,
div[data-testid="stForm"] label,
div[class*="stTextInput"] label,
div[class*="stSelectbox"] label,
div[class*="stNumberInput"] label,
div[class*="stMultiSelect"] label {
    font-weight: 600 !important;
    font-size: 0.78rem !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
    color: #002855 !important;
    opacity: 1 !important;
    visibility: visible !important;
}

.stButton > button {
    min-height: 48px !important; border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700 !important; font-size: 0.85rem !important;
    letter-spacing: 0.06em !important; text-transform: uppercase !important;
    transition: all 0.2s ease !important;
    cursor: pointer !important; -webkit-tap-highlight-color: transparent;
    width: 100% !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #002855 0%, #004080 100%) !important;
    color: white !important; border: none !important;
    box-shadow: 0 4px 14px rgba(0,40,85,0.3) !important;
    border-bottom: 3px solid #B8860B !important;
}
.stButton > button:not([kind="primary"]) {
    background: white !important; color: #002855 !important;
    border: 1.5px solid #002855 !important;
}
@media (min-width: 768px) {
    .stButton > button { width: auto !important; }
}

.stDownloadButton > button {
    min-height: 48px !important; border-radius: 10px !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    font-weight: 700 !important; font-size: 0.82rem !important;
    letter-spacing: 0.06em !important; text-transform: uppercase !important;
    width: 100% !important; transition: all 0.2s ease !important;
}
@media (min-width: 768px) {
    .stDownloadButton > button { width: auto !important; }
}

.streamlit-expanderHeader {
    background: linear-gradient(135deg, #f8fafd 0%, #f0f5fc 100%) !important;
    border-radius: 12px !important; font-weight: 700 !important;
    color: #002855 !important; font-size: 0.88rem !important;
    border: 1.5px solid #dce8f0 !important; padding: 14px 16px !important;
    min-height: 48px !important;
}

[data-testid="stMetric"] {
    background: white !important; border: 1px solid #e0e8f0 !important;
    border-radius: 14px !important; padding: 12px 14px !important;
    box-shadow: 0 2px 12px rgba(0,40,85,0.07) !important;
    border-top: 3px solid #B8860B !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.68rem !important; font-weight: 600 !important;
    letter-spacing: 0.08em !important; text-transform: uppercase !important;
    color: #5a7a9a !important;
}
[data-testid="stMetricValue"] {
    font-weight: 800 !important; color: #002855 !important; font-size: 1.1rem !important;
}
@media (min-width: 768px) {
    [data-testid="stMetricValue"] { font-size: 1.6rem !important; }
}

section.main .stMarkdown p,
section.main .stMarkdown strong,
section.main [data-testid="stMarkdownContainer"] p,
section.main [data-testid="stMarkdownContainer"] strong { color: #1e1e1e !important; }
section.main [data-testid="stCaptionContainer"] p,
section.main .stCaption p { color: #5a7a9a !important; }
section.main [data-testid="stExpander"] p,
section.main [data-testid="stExpander"] span,
section.main [data-testid="stExpander"] strong,
section.main [data-testid="stExpander"] li { color: #1e1e1e !important; }

hr {
    border: none !important;
    background: linear-gradient(90deg, transparent, #B8860B, transparent) !important;
    height: 2px !important; margin: 14px 0 !important;
}
[data-testid="stToast"] {
    background: #002855 !important; color: white !important;
    border-left: 4px solid #B8860B !important; border-radius: 10px !important;
    font-weight: 600 !important;
}
[data-testid="stAlert"] { border-radius: 10px !important; font-size: 0.88rem !important; }

.price-info-box {
    background: linear-gradient(135deg, #002855, #004080); color: white;
    border-radius: 12px; padding: 12px 16px; font-weight: 700; font-size: 0.88rem;
    border-left: 4px solid #B8860B; box-shadow: 0 4px 16px rgba(0,40,85,0.25);
    margin: 8px 0; line-height: 1.8;
}
.price-info-box span { color: #f0c040; font-size: 1rem; }

.feature-card {
    background: white; border-radius: 14px; padding: 18px 14px;
    border: 1px solid #e0e8f0; border-top: 3px solid #B8860B;
    box-shadow: 0 4px 16px rgba(0,40,85,0.08); text-align: center;
    margin-bottom: 12px;
}
.feature-card .icon { font-size: 2rem; margin-bottom: 8px; }
.feature-card h4 { color: #002855; font-weight: 700; font-size: 0.95rem; margin-bottom: 4px; }
.feature-card p { color: #7a9ab8; font-size: 0.78rem; line-height: 1.5; margin: 0; }

.pwd-box {
    background: white; border-radius: 16px; padding: 28px 24px;
    border: 1px solid #e0e8f0; border-top: 4px solid #B8860B;
    box-shadow: 0 6px 24px rgba(0,40,85,0.12);
}

[data-testid="column"] { padding: 0 4px !important; }
@media (min-width: 768px) { [data-testid="column"] { padding: 0 8px !important; } }

::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-thumb { background: rgba(0,40,85,0.2); border-radius: 4px; }

@supports (padding-bottom: env(safe-area-inset-bottom)) {
    .stApp { padding-bottom: env(safe-area-inset-bottom); }
}
</style>
""", unsafe_allow_html=True)


# ── Helpers ──
def render_header(title, subtitle="", right_badge=""):
    badge_html = f'<div class="top-header-badge">{right_badge}</div>' if right_badge else ""
    st.markdown(f"""
    <div class="top-header">
        <div>
            <div class="top-header-title">{title}</div>
            <div class="top-header-subtitle">{subtitle if subtitle else SLOGAN}</div>
            {badge_html}
        </div>
    </div>
    """, unsafe_allow_html=True)

def render_section_title(text):
    st.markdown(f'<div class="section-title">{text}</div>', unsafe_allow_html=True)

def _norm_name(s):
    """Normalisasi nama barang untuk cek duplikat (abaikan kapital & spasi pinggir/ganda)."""
    return " ".join(str(s).lower().split())

def dedupe_items(items):
    """Gabungkan item kembar (nama sama): Qty dijumlahkan, field lain ikut item pertama.
    Return (list_baru, daftar_nama_yang_digabung)."""
    merged = {}
    order = []
    dup_names = []
    for it in items:
        k = _norm_name(it.get('Nama Barang', ''))
        if k in merged:
            merged[k]['Qty'] = int(merged[k].get('Qty', 0)) + int(it.get('Qty', 0))
            if it.get('Nama Barang') not in dup_names:
                dup_names.append(it.get('Nama Barang'))
        else:
            merged[k] = dict(it)
            order.append(k)
    result = []
    for k in order:
        it = merged[k]
        try:
            it['Total_Row'] = float(it.get('Qty', 0)) * float(it.get('Harga', 0))
        except Exception:
            pass
        result.append(it)
    return result, dup_names

def add_to_cart(item):
    """Masukkan item ke keranjang (item lama dengan nama sama dibuang dulu)."""
    st.session_state.cart = [
        x for x in st.session_state.cart
        if _norm_name(x['Nama Barang']) != _norm_name(item['Nama Barang'])
    ]
    st.session_state.cart.append(item)
    st.session_state.widget_id += 1
    st.toast(f"✅ Ditambahkan: {item['Nama Barang']}")
    time.sleep(0.2)
    st.rerun()

def get_creds():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    return Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=scope)

SHEET_HEADERS = ["Waktu", "Customer", "UP", "WA", "Pesanan", "Status", "Sales"]

@st.cache_resource(show_spinner=False)
def get_user_worksheet(username):
    """Buka (atau buat baru kalau belum ada) tab Google Sheets khusus milik `username`.
    Data lama di 'Sheet1' TIDAK ikut dipindah/disentuh — tab baru mulai kosong.
    Di-cache per-username, jadi gak nembak API Google Sheets berulang tiap rerun."""
    try:
        client = gspread.authorize(get_creds())
        spreadsheet = client.open("Antrean Penawaran TTS")
    except Exception as e:
        st.error(f"Koneksi GSheets Gagal: {e}")
        return None

    cfg = USERS.get(username, {})
    display_name = str(cfg.get("name", username)).strip().replace(" ", "_")
    sheet_title = f"Antrean_{display_name}"

    try:
        ws = spreadsheet.worksheet(sheet_title)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=sheet_title, rows=500, cols=len(SHEET_HEADERS))
        ws.append_row(SHEET_HEADERS)

    if not ws.get_all_values():
        ws.append_row(SHEET_HEADERS)

    return ws

REQUIRED_DB_COLS = ['Nama Barang', 'Harga', 'Satuan']

def _normalize_col(c):
    # buang BOM, spasi berlebih, underscore -> spasi, lalu title-case biar konsisten
    c = str(c).replace('\ufeff', '').strip()
    c = c.replace('_', ' ')
    c = ' '.join(c.split())
    return c

def _try_read_csv(path, sep):
    kwargs = dict(engine='python', on_bad_lines='skip')
    if sep is not None:
        kwargs['sep'] = sep
    else:
        kwargs['sep'] = None
    return pd.read_csv(path, **kwargs)

@st.cache_data(ttl=300)
def load_db():
    empty_df = pd.DataFrame(columns=REQUIRED_DB_COLS)
    if not os.path.exists("database_barang.csv"):
        return empty_df

    last_err = None
    # coba auto-detect delimiter dulu, lalu fallback ke delimiter umum
    for sep in (None, ',', ';', '\t'):
        try:
            df = _try_read_csv("database_barang.csv", sep)
            df.columns = [_normalize_col(c) for c in df.columns]

            # cocokkan nama kolom secara case-insensitive terhadap yang wajib ada
            col_map = {c.lower(): c for c in df.columns}
            rename_dict = {}
            for req in REQUIRED_DB_COLS:
                if req.lower() in col_map:
                    rename_dict[col_map[req.lower()]] = req
            df = df.rename(columns=rename_dict)

            if all(req in df.columns for req in REQUIRED_DB_COLS):
                df['Harga'] = pd.to_numeric(df['Harga'], errors='coerce').fillna(0)
                df['Nama Barang'] = df['Nama Barang'].astype(str).str.strip()
                df['Satuan'] = df['Satuan'].astype(str).str.strip()
                return df
        except Exception as e:
            last_err = e
            continue

    # Semua percobaan gagal / kolom wajib tidak ketemu -> jangan crash,
    # tampilkan pesan yang jelas supaya gampang di-debug.
    try:
        preview_cols = list(pd.read_csv("database_barang.csv", sep=None, engine='python',
                                         on_bad_lines='skip', nrows=0).columns)
    except Exception:
        preview_cols = []
    st.error(
        "⚠️ Gagal membaca database_barang.csv: kolom wajib "
        f"{REQUIRED_DB_COLS} tidak ditemukan. Kolom yang terbaca: {preview_cols}. "
        "Pastikan header CSV persis bernama 'Nama Barang', 'Harga', 'Satuan' "
        "(boleh beda kapital, tapi ejaan & spasinya harus sama)."
    )
    return empty_df

df_barang = load_db()

# Daftar nama barang di-cache sekali di memori. Dipakai oleh search_barang()
# supaya st_searchbox gak perlu ngirim ribuan nama barang sekaligus ke browser
# tiap kali ada huruf baru yang diketik.
_ALL_NAMA_BARANG = df_barang['Nama Barang'].tolist()

def search_barang(searchterm: str):
    """Dipanggil st_searchbox setelah user berhenti ngetik sejenak (debounce).
    Prioritas: substring match (semua barang yang mengandung kata kuncinya
    ikut muncul, gak dipotong berdasar skor kemiripan). Fuzzy match dipakai
    cuma sebagai cadangan kalau gak ada yang match persis (typo dsb)."""
    if not searchterm or len(searchterm) < 2:
        return []
    kw = searchterm.strip().lower()

    substring_matches = [n for n in _ALL_NAMA_BARANG if kw in n.lower()]
    if substring_matches:
        return substring_matches[:100]

    fuzzy_matches = process.extract(searchterm, _ALL_NAMA_BARANG, scorer=fuzz.WRatio, limit=50)
    return [m[0] for m in fuzzy_matches if m[1] > 35]

def item_key(row_idx, nama_barang):
    h = hashlib.md5(nama_barang.encode()).hexdigest()[:8]
    return f"r{row_idx}_{h}"

def clear_row_state(real_row_idx):
    keys_to_del = [k for k in list(st.session_state.keys()) if k.startswith(f"r{real_row_idx}_")]
    for k in keys_to_del:
        del st.session_state[k]

def read_row_fresh(sheet, row_idx):
    try:
        vals = sheet.row_values(row_idx)
        if len(vals) > 4 and vals[4].strip():
            return ast.literal_eval(vals[4])
        return []
    except Exception as e:
        return []

def save_to_gsheet_verified(sheet, row_idx, save_data):
    try:
        sheet.update_cell(row_idx, 5, str(save_data))
        time.sleep(0.8)
        verify = sheet.row_values(row_idx)
        if len(verify) > 4:
            try:
                parsed = ast.literal_eval(verify[4])
                if len(parsed) == len(save_data):
                    return True, "OK"
                else:
                    return False, f"Jumlah item tidak cocok: {len(parsed)} vs {len(save_data)}"
            except:
                return False, "Gagal parse data setelah simpan"
        return False, "Row kosong setelah simpan"
    except Exception as e:
        return False, str(e)


# =========================================================
# SESSION STATE
# =========================================================
if "active_menu" not in st.session_state:
    st.session_state.active_menu = "🏠 Home"
if "cart" not in st.session_state:
    st.session_state.cart = []
if "auth_user" not in st.session_state:
    st.session_state.auth_user = None
if "widget_id" not in st.session_state:
    st.session_state.widget_id = 0
if "saved_items_cache" not in st.session_state:
    st.session_state.saved_items_cache = {}


# =========================================================
# AUTH: login per-orang (dipakai gerbang untuk Admin Sales & Dashboard)
# =========================================================
def current_profile():
    """Ambil identitas Sales yang lagi login. Kosong kalau belum login."""
    u = st.session_state.auth_user
    if u and u in USERS:
        cfg = USERS[u]
        return cfg.get("name", ""), cfg.get("title", ""), cfg.get("wa", ""), cfg.get("email", "")
    return "", "", "", ""

MARKETING_NAME, MARKETING_TITLE, MARKETING_WA, MARKETING_EMAIL = current_profile()

# File tanda tangan per user (taruh file .png-nya di folder utama app, sejajar logo.png).
# Kalau usernya belum punya file sendiri, fallback ke "ttd_clean.png" (punya Asin).
TTD_FILES = {
    "asin": "ttd_clean.png",
    "artini": "ttd_artini.png",
    "topan": "ttd_topan.png",
}
_ttd_candidate = TTD_FILES.get(st.session_state.auth_user, "ttd_clean.png")
TTD_PATH = _ttd_candidate if os.path.exists(_ttd_candidate) else "ttd_clean.png"

def require_login():
    """Tampilkan form login kalau belum ada yang login. Return True kalau sudah login.
    Satu login ini berlaku untuk Admin Sales maupun Dashboard (identitas yang sama)."""
    if st.session_state.auth_user:
        return True

    st.markdown("<br>", unsafe_allow_html=True)
    _, mid_col, _ = st.columns([1, 2, 1])
    with mid_col:
        st.markdown('<div class="pwd-box">', unsafe_allow_html=True)
        st.markdown("""
        <div style="text-align:center; margin-bottom:24px;">
            <div style="font-size:2.8rem;">🔐</div>
            <div style="font-family:'Playfair Display',serif;font-size:1.15rem;color:#002855;font-weight:700;margin-top:10px;">Login Sales</div>
            <div style="font-size:0.82rem;color:#7a9ab8;margin-top:6px;">Masuk dengan akun kamu untuk lanjut</div>
        </div>
        """, unsafe_allow_html=True)

        uname_input = st.text_input("👤 Username", placeholder="mis. asin", key="login_uname_field")
        pwd_input = st.text_input("🔑 Password", type="password", placeholder="Masukkan password...", key="login_pwd_field")

        if st.button("🚀 MASUK", use_container_width=True, type="primary", key="btn_login_unified"):
            uname_clean = uname_input.strip().lower()
            cfg = USERS.get(uname_clean)
            if cfg and pwd_input == cfg.get("password"):
                st.session_state.auth_user = uname_clean
                st.rerun()
            else:
                st.error("❌ Username / password salah. Coba lagi.")

        st.markdown('</div>', unsafe_allow_html=True)
    return False


# =========================================================
# TOP NAVIGATION BAR
# =========================================================
st.markdown('<div class="topnav-container">', unsafe_allow_html=True)
nc1, nc2, nc3 = st.columns(3)
with nc1:
    if st.button("🏠 Home", key="nav_home", use_container_width=True,
                 type="primary" if st.session_state.active_menu == "🏠 Home" else "secondary"):
        st.session_state.active_menu = "🏠 Home"
        st.rerun()
with nc2:
    if st.button("📝 Admin Sales", key="nav_admin", use_container_width=True,
                 type="primary" if st.session_state.active_menu == "📝 Admin Sales" else "secondary"):
        st.session_state.active_menu = "📝 Admin Sales"
        st.rerun()
with nc3:
    if st.button("📊 Dashboard", key="nav_dash", use_container_width=True,
                 type="primary" if st.session_state.active_menu == "👨‍💻 Sales Dashboard" else "secondary"):
        st.session_state.active_menu = "👨‍💻 Sales Dashboard"
        st.rerun()
st.markdown('</div>', unsafe_allow_html=True)

menu = st.session_state.active_menu


# =========================================================
# PDF GENERATOR
# =========================================================
class PenawaranPDF(FPDF):
    def __init__(self, total_pages=1):
        super().__init__()
        self.total_pages = total_pages

    def header(self):
        self.set_fill_color(*COLOR_NAVY)
        self.rect(0, 0, 210, 52, 'F')

        self.set_fill_color(255, 255, 255)
        self.rect(10, 6, 44, 40, 'F')

        self.set_fill_color(*COLOR_GOLD)
        self.rect(58, 0, 3, 52, 'F')

        if os.path.exists("logo.png"):
            self.image("logo.png", 13, 10, 38)

        self.set_y(10); self.set_x(66)
        self.set_font('Arial', 'B', 17)
        self.set_text_color(255, 255, 255)
        self.cell(0, 8, COMPANY_NAME, ln=1)

        self.set_x(66)
        self.set_font('Arial', 'B', 8.5)
        self.set_text_color(*COLOR_GOLD)
        self.cell(0, 5, "  ".join(SLOGAN.upper()), ln=1)

        self.set_fill_color(255, 255, 255)
        self.rect(66, 26, 132, 0.3, 'F')

        self.set_y(29); self.set_x(66)
        self.set_font('Arial', '', 7.5)
        self.set_text_color(210, 220, 235)
        self.cell(0, 4.5, ADDR, ln=1)
        self.set_x(66)
        self.cell(0, 4.5, f"Office: {OFFICE_PHONE}  |  WA: {MARKETING_WA}", ln=1)
        self.set_x(66)
        self.cell(0, 4.5, f"Email: {MARKETING_EMAIL}", ln=1)

        self.set_fill_color(*COLOR_GOLD)
        self.rect(0, 52, 210, 2.5, 'F')

        self.set_y(62)

    def footer(self):
        self.set_y(-18)
        self.set_fill_color(*COLOR_GOLD)
        self.rect(0, self.get_y(), 210, 1.5, 'F')

        self.set_fill_color(*COLOR_NAVY)
        self.rect(0, self.get_y() + 1.5, 210, 17, 'F')

        self.set_y(-14)
        self.set_font('Arial', 'B', 8)
        self.set_text_color(255, 255, 255)
        self.cell(0, 5, SLOGAN.upper(), 0, 1, 'C')

        self.set_font('Arial', '', 7)
        self.set_text_color(*COLOR_GOLD)
        self.cell(0, 4,
                  f"{COMPANY_NAME}  |  {ADDR}  |  Hal. {self.page_no()} / {self.total_pages}",
                  0, 0, 'C')


def draw_table_header(pdf):
    pdf.set_fill_color(*COLOR_NAVY)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font('Arial', 'B', 9)
    pdf.set_draw_color(*COLOR_GOLD)
    pdf.set_line_width(0.4)

    pdf.cell(10,  10, 'NO',          border=1, align='C', fill=True)
    pdf.cell(82,  10, 'DESKRIPSI',   border=1, align='C', fill=True)
    pdf.cell(18,  10, 'QTY',         border=1, align='C', fill=True)
    pdf.cell(20,  10, 'SATUAN',      border=1, align='C', fill=True)
    pdf.cell(30,  10, 'HARGA',       border=1, align='C', fill=True)
    pdf.cell(30,  10, 'TOTAL',       border=1, align='C', fill=True)
    pdf.ln()


def generate_pdf(no_surat, nama_cust, pic, df_order, subtotal, ppn, grand_total):
    def _render(pdf):
        pdf.set_margins(10, 70, 10)
        pdf.set_auto_page_break(auto=True, margin=28)
        pdf.add_page()

        pdf.set_y(62)
        pdf.set_font('Arial', 'B', 26)
        pdf.set_text_color(*COLOR_NAVY)
        pdf.cell(0, 10, "QUOTATION", ln=1, align='R')

        pdf.set_draw_color(*COLOR_GOLD)
        pdf.set_line_width(0.8)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)

        waktu_skrg  = datetime.utcnow() + timedelta(hours=7)
        expiry_date = waktu_skrg + timedelta(days=7)
        pdf.set_font('Arial', '', 8.5)
        pdf.set_text_color(100, 100, 100)
        pdf.cell(0, 5, f"No. Surat   : {no_surat}", ln=1, align='R')
        pdf.cell(0, 5, f"Tanggal      : {waktu_skrg.strftime('%d %B %Y')}", ln=1, align='R')
        pdf.cell(0, 5, f"Berlaku s/d  : {expiry_date.strftime('%d %B %Y')}", ln=1, align='R')
        pdf.ln(4)

        pdf.set_x(10)
        pdf.set_font('Arial', 'B', 7.5)
        pdf.set_text_color(*COLOR_GOLD)
        pdf.cell(90, 5, "DITUJUKAN KEPADA:", ln=1)

        pdf.set_x(10)
        pdf.set_font('Arial', 'B', 13)
        pdf.set_text_color(*COLOR_NAVY)
        pdf.cell(90, 7, str(nama_cust).upper(), ln=1)

        pdf.set_x(10)
        pdf.set_font('Arial', '', 9)
        pdf.set_text_color(*COLOR_TEXT)
        pdf.cell(90, 5, f"U/P: {pic}", ln=1)
        pdf.ln(6)

        draw_table_header(pdf)
        pdf.set_font('Arial', '', 9)
        pdf.set_text_color(*COLOR_TEXT)

        for i, row in df_order.iterrows():
            if pdf.get_y() > 170:
                pdf.add_page()
                draw_table_header(pdf)
                pdf.set_font('Arial', '', 9)
                pdf.set_text_color(*COLOR_TEXT)

            if i % 2 == 0:
                pdf.set_fill_color(240, 245, 252)
            else:
                pdf.set_fill_color(255, 255, 255)

            pdf.set_draw_color(180, 195, 215)
            pdf.set_line_width(0.2)

            pdf.cell(10, 8, str(i + 1),               border=1, align='C', fill=True)
            pdf.cell(82, 8, f" {str(row['Nama Barang'])}", border=1, align='L', fill=True)
            pdf.cell(18, 8, str(int(row['Qty'])),      border=1, align='C', fill=True)
            pdf.cell(20, 8, str(row['Satuan']),        border=1, align='C', fill=True)
            pdf.cell(30, 8, f"Rp {row['Harga']:,.0f}", border=1, align='R', fill=True)
            pdf.cell(30, 8, f"Rp {row['Total_Row']:,.0f}", border=1, align='R', fill=True)
            pdf.ln()

        pdf.ln(4)
        pdf.set_draw_color(*COLOR_GOLD)
        pdf.set_line_width(0.6)
        pdf.line(120, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

        pdf.set_font('Arial', '', 9)
        pdf.set_text_color(*COLOR_TEXT)
        pdf.set_x(120)
        pdf.cell(50, 7, "Sub Total", align='L')
        pdf.cell(30, 7, f"Rp {subtotal:,.0f}", align='R', ln=1)

        pdf.set_x(120)
        pdf.cell(50, 7, "PPN 11%", align='L')
        pdf.cell(30, 7, f"Rp {ppn:,.0f}", align='R', ln=1)

        pdf.set_draw_color(*COLOR_NAVY)
        pdf.set_line_width(0.4)
        pdf.line(120, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(1)

        pdf.set_fill_color(*COLOR_NAVY)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font('Arial', 'B', 10)
        pdf.set_x(120)
        pdf.cell(50, 10, "  GRAND TOTAL", border=0, align='L', fill=True)
        pdf.cell(30, 10, f"Rp {grand_total:,.0f}  ", border=0, align='R', fill=True, ln=1)

        pdf.set_draw_color(*COLOR_GOLD)
        pdf.set_line_width(0.8)
        pdf.line(120, pdf.get_y(), 200, pdf.get_y())

        TC_HEIGHT = 62
        BOTTOM_LIMIT = 297 - 28
        if pdf.get_y() + 10 + TC_HEIGHT > BOTTOM_LIMIT:
            pdf.add_page()
            pdf.set_y(68)
        else:
            pdf.ln(10)

        y_tc = pdf.get_y()

        pdf.set_fill_color(248, 250, 253)
        pdf.set_draw_color(*COLOR_NAVY)
        pdf.set_line_width(0.4)
        pdf.rect(10, y_tc, 120, TC_HEIGHT, 'DF')

        pdf.set_y(y_tc + 3)
        pdf.set_x(13)
        pdf.set_font('Arial', 'B', 9)
        pdf.set_text_color(*COLOR_NAVY)
        pdf.cell(116, 5, "SYARAT & KETENTUAN:", ln=1)

        pdf.set_draw_color(*COLOR_GOLD)
        pdf.set_line_width(0.5)
        pdf.line(13, pdf.get_y(), 127, pdf.get_y())
        pdf.ln(2)

        pdf.set_x(13)
        pdf.set_font('Arial', '', 8.5)
        pdf.set_text_color(50, 50, 50)
        terms = (
            "1. Harga dapat berubah sewaktu-waktu tanpa pemberitahuan.\n"
            "2. Penawaran berlaku 7 hari dari tanggal surat.\n"
            "3. Pengiriman 1 hari kerja setelah konfirmasi PO.\n"
            "4. Pembayaran ditransfer HANYA ke rekening berikut:\n"
            "   Bank       : Bank BCA\n"
            "   No. Rek    : 658 033 8818\n"
            "   Atas Nama  : PT THEA THEO STATIONARY"
        )
        pdf.set_x(13)
        pdf.multi_cell(114, 5.5, terms)

        # Info Marketing (kanan, sejajar T&C)
        pdf.set_y(y_tc + 3)
        pdf.set_x(138)
        pdf.set_font('Arial', 'B', 8.5)
        pdf.set_text_color(*COLOR_GOLD)
        pdf.cell(60, 5, "Hormat Kami,", ln=1)

        ttd_path = TTD_PATH
        # Batas ukuran tanda tangan di PDF (mm). Gambar di-scale proporsional
        # supaya PAS di dalam kotak ini — baik yang landscape (lebar) maupun
        # portrait (memanjang ke bawah) gak akan numpuk sama teks di bawahnya.
        TTD_MAX_W, TTD_MAX_H = 50, 45
        ttd_render_h = 0
        if os.path.exists(ttd_path):
            try:
                from PIL import Image as PILImage
                import numpy as _np
                ttd_img = PILImage.open(ttd_path).convert("RGBA")
                img_to_draw = ttd_path

                if os.path.exists("logo.png"):
                    logo_img = PILImage.open("logo.png").convert("RGBA")
                    lw = int(ttd_img.width * 0.75)
                    lh = int(logo_img.height * lw / logo_img.width)
                    logo_img = logo_img.resize((lw, lh), PILImage.LANCZOS)
                    logo_arr = _np.array(logo_img)
                    logo_arr[:,:,3] = (logo_arr[:,:,3] * 0.82).astype(_np.uint8)
                    logo_faded = PILImage.fromarray(logo_arr)
                    lx = (ttd_img.width - lw) // 2
                    ly = max(0, (ttd_img.height - lh) // 2)
                    canvas = ttd_img.copy()
                    canvas.paste(logo_faded, (lx, ly), logo_faded)
                    tmp_path = f"/tmp/ttd_stamp_combined_{os.path.splitext(os.path.basename(ttd_path))[0]}.png"
                    canvas.save(tmp_path)
                    img_to_draw = tmp_path

                # Hitung ukuran render supaya proporsional & muat di bounding box
                aspect_h_per_w = ttd_img.height / ttd_img.width
                render_w = TTD_MAX_W
                render_h = render_w * aspect_h_per_w
                if render_h > TTD_MAX_H:
                    render_h = TTD_MAX_H
                    render_w = render_h / aspect_h_per_w

                pdf.image(img_to_draw, x=133, y=pdf.get_y() + 1, w=render_w, h=render_h)
                ttd_render_h = render_h
            except Exception as _e:
                pdf.image(ttd_path, x=133, y=pdf.get_y() + 1, w=TTD_MAX_W)
                ttd_render_h = TTD_MAX_H
            pdf.set_y(pdf.get_y() + max(ttd_render_h, 10) + 4)
        else:
            pdf.ln(10)


        pdf.set_x(138)
        pdf.set_font('Arial', 'B', 12)
        pdf.set_text_color(*COLOR_NAVY)
        pdf.cell(60, 7, MARKETING_NAME.upper(), ln=1)

        # Jabatan
        pdf.set_x(138)
        pdf.set_font('Arial', 'I', 8.5)
        pdf.set_text_color(*COLOR_TEXT)
        pdf.cell(60, 4.5, MARKETING_TITLE, ln=1)

        pdf.set_x(138)
        pdf.set_font('Arial', '', 8.5)
        pdf.set_text_color(*COLOR_TEXT)
        pdf.cell(60, 5, f"WA    : {MARKETING_WA}", ln=1)
        pdf.set_x(138)
        pdf.cell(60, 5, f"Email : {MARKETING_EMAIL}", ln=1)

    # Pass 1: hitung jumlah halaman
    pdf1 = PenawaranPDF(total_pages=99)
    _render(pdf1)
    total_pages = pdf1.page

    # Pass 2: render final
    pdf2 = PenawaranPDF(total_pages=total_pages)
    _render(pdf2)

    return pdf2.output(dest='S').encode('latin-1')


# =========================================================
# EXCEL GENERATOR
# =========================================================
def generate_excel(no_surat, nama_cust, pic, df_order, subtotal, ppn, grand_total):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        workbook  = writer.book
        worksheet = workbook.add_worksheet('Quotation')
        fmt_navy_bg      = workbook.add_format({'bg_color': '#002855', 'font_color': 'white', 'bold': True, 'font_size': 18, 'valign': 'vcenter'})
        fmt_gold_text    = workbook.add_format({'font_color': '#B8860B', 'bold': True, 'font_size': 10})
        fmt_white_text   = workbook.add_format({'font_color': 'white', 'font_size': 9})
        fmt_header_table = workbook.add_format({'bg_color': '#002855', 'font_color': 'white', 'bold': True, 'border': 1, 'align': 'center'})
        fmt_border       = workbook.add_format({'border': 1})
        fmt_money        = workbook.add_format({'border': 1, 'num_format': '#,##0'})
        fmt_total_label  = workbook.add_format({'bold': True, 'align': 'right'})
        fmt_grand_total  = workbook.add_format({'bg_color': '#002855', 'font_color': 'white', 'bold': True, 'num_format': '#,##0', 'align': 'right'})
        worksheet.set_column('A:A', 5);  worksheet.set_column('B:B', 45); worksheet.set_column('C:C', 10)
        worksheet.set_column('D:D', 10); worksheet.set_column('E:E', 15); worksheet.set_column('F:F', 18)
        for r in range(0, 5): worksheet.write_blank(r, 0, '', fmt_navy_bg)
        worksheet.merge_range('B2:F2', COMPANY_NAME, fmt_navy_bg)
        worksheet.write('B3', "  ".join(SLOGAN.upper()), fmt_gold_text)
        worksheet.write('B4', f"{ADDR} | Office: {OFFICE_PHONE}", fmt_white_text)
        worksheet.write('B5', f"WhatsApp: {MARKETING_WA} | Email: {MARKETING_EMAIL}", fmt_white_text)
        worksheet.write('B7', "PREPARED FOR:", fmt_gold_text)
        worksheet.write('B8', nama_cust.upper(), workbook.add_format({'bold': True, 'font_size': 12}))
        worksheet.write('B9', f"Attention: {pic}")
        worksheet.write('F7', "QUOTATION", workbook.add_format({'bold': True, 'font_size': 20, 'align': 'right', 'font_color': '#002855'}))
        worksheet.write('F8', f"Ref: {no_surat}", workbook.add_format({'align': 'right'}))
        worksheet.write('F9', f"Date: {(datetime.utcnow() + timedelta(hours=7)).strftime('%d %B %Y')}", workbook.add_format({'align': 'right'}))
        header_row = 11
        for col_num, data in enumerate(['NO', 'DESCRIPTION', 'QTY', 'UNIT', 'PRICE', 'TOTAL']):
            worksheet.write(header_row, col_num, data, fmt_header_table)
        row_idx = 12
        for i, row in df_order.iterrows():
            worksheet.write(row_idx, 0, i+1, fmt_border); worksheet.write(row_idx, 1, row['Nama Barang'], fmt_border)
            worksheet.write(row_idx, 2, row['Qty'], fmt_border); worksheet.write(row_idx, 3, row['Satuan'], fmt_border)
            worksheet.write(row_idx, 4, row['Harga'], fmt_money); worksheet.write(row_idx, 5, row['Total_Row'], fmt_money)
            row_idx += 1
        row_idx += 1
        worksheet.write(row_idx, 4, "Sub Total", fmt_total_label); worksheet.write(row_idx, 5, subtotal, fmt_money); row_idx += 1
        worksheet.write(row_idx, 4, "VAT (PPN 11%)", fmt_total_label); worksheet.write(row_idx, 5, ppn, fmt_money); row_idx += 1
        worksheet.write(row_idx, 4, "GRAND TOTAL", fmt_total_label); worksheet.write(row_idx, 5, grand_total, fmt_grand_total)

        # Jabatan di Excel
        worksheet.write(row_idx + 3, 0, MARKETING_NAME, workbook.add_format({'bold': True}))
        worksheet.write(row_idx + 4, 0, MARKETING_TITLE, workbook.add_format({'italic': True, 'font_color': '#002855'}))

    return output.getvalue()


# =========================================================
# HOME
# =========================================================
if menu == "🏠 Home":
    render_header(COMPANY_NAME, SLOGAN, f"📍 {ADDR.split(',')[0]}")

    if st.session_state.auth_user:
        c1, c2 = st.columns(2)
        c1.metric("🧑‍💼 Login sebagai", f"{MARKETING_NAME} · {MARKETING_TITLE}")
        c2.metric("📞 WhatsApp", MARKETING_WA)
        c3, c4 = st.columns(2)
        c3.metric("📧 Email", MARKETING_EMAIL)
        c4.metric("🏢 Kantor", OFFICE_PHONE)
    else:
        c1, c2 = st.columns(2)
        c1.metric("🏢 Kantor", OFFICE_PHONE)
        c2.metric("📧 Email", "alattulis.tts")
        st.info("💡 Login diperlukan untuk membuka **Admin Sales** dan **Dashboard**.")

    st.markdown("<br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""<div class="feature-card"><div class="icon">📝</div><h4>Form Penawaran</h4><p>Buat daftar pesanan, cari barang, atur satuan & harga, kirim ke sales.</p></div>""", unsafe_allow_html=True)
    with col2:
        st.markdown("""<div class="feature-card"><div class="icon">📄</div><h4>Generate Quotation</h4><p>Unduh quotation PDF atau Excel siap kirim ke pelanggan.</p></div>""", unsafe_allow_html=True)
    with col3:
        st.markdown("""<div class="feature-card"><div class="icon">📊</div><h4>Sales Dashboard</h4><p>Kelola antrean, edit item, dan tandai penawaran selesai.</p></div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.info("💡 Ketuk tombol navigasi di atas untuk berpindah halaman.")


# =========================================================
# ADMIN SALES
# =========================================================
elif menu == "📝 Admin Sales":
    render_header("Form Penawaran", "Buat & kirim penawaran baru", "📋 Admin Sales")

    if not require_login():
        st.stop()

    col_who, col_out = st.columns([4, 1])
    col_who.success(f"✅ Login sebagai **{MARKETING_NAME}** — {MARKETING_TITLE}")
    if col_out.button("🚪 Logout", use_container_width=True, key="btn_logout_admin"):
        st.session_state.auth_user = None
        st.rerun()

    render_section_title("👤 Data Pelanggan")
    with st.container(border=True):
        col1, col2, col3 = st.columns(3)
        nama_toko = col1.text_input("🏢 Nama Perusahaan / Toko", placeholder="PT. Contoh Maju Bersama")
        up_nama   = col2.text_input("👤 Nama Penerima (UP)", placeholder="Bapak / Ibu ...")
        wa_nomor  = col3.text_input("📞 Nomor WhatsApp", placeholder="08xx-xxxx-xxxx")

    render_section_title("📦 Tambah Barang ke Keranjang")
    with st.container(border=True):
        pilihan_barang = st_searchbox(
            search_barang,
            placeholder="Ketik nama barang (min. 2 huruf)...",
            label="🔍 Cari & Pilih Nama Barang:",
            key=f"searchbox_brg_{st.session_state.widget_id}",
            clear_on_submit=False,
            style_overrides={
                "clear": {"width": 18, "height": 18, "icon": "cross", "clearable": "after-submit"},
                "dropdown": {"width": 26, "height": 26, "fill": "#002855"},
                "searchbox": {
                    "menuList": {"backgroundColor": "white"},
                    "singleValue": {"color": "#1e1e1e"},
                    "option": {
                        "color": "#1e1e1e",
                        "backgroundColor": "white",
                        "highlightColor": "#B8860B",
                    },
                },
            },
        )
        if pilihan_barang:
            row_m = df_barang[df_barang['Nama Barang'] == pilihan_barang].iloc[0]
            h_master = float(row_m['Harga']); satuan_db = str(row_m['Satuan']).strip()

            c1, c2 = st.columns(2)
            mode_c = c1.selectbox(f"Satuan (Default: {satuan_db})",
                                  ["Sesuai Database", "Lusin (12)", "Dus", "Box", "Pack", "Set"],
                                  key=f"m_c_{st.session_state.widget_id}")
            mult_c = 1; sat_final = satuan_db
            if mode_c == "Lusin (12)":
                mult_c = 12; sat_final = "Lusin"
            elif mode_c in ["Dus", "Box", "Pack", "Set"]:
                isi_c = st.number_input(f"Isi per {mode_c}", min_value=1, value=10,
                                        key=f"isi_c_{st.session_state.widget_id}")
                mult_c = isi_c; sat_final = mode_c

            qty_c    = c2.number_input(f"Jumlah ({sat_final})", min_value=1, value=1,
                                       key=f"qty_c_{st.session_state.widget_id}")
            h_jual_c = int(h_master * mult_c)

            st.markdown(f"""
            <div class="price-info-box">
                💰 Harga: <span>Rp {h_jual_c:,.0f}</span> / {sat_final}<br>
                🔢 Qty: <span>{int(qty_c)} {sat_final}</span> &nbsp;|&nbsp;
                💵 Total: <span>Rp {int(qty_c * h_jual_c):,.0f}</span>
            </div>
            """, unsafe_allow_html=True)
            st.markdown("<br>", unsafe_allow_html=True)

            item_baru = {
                "Nama Barang": pilihan_barang, "Qty": int(qty_c),
                "Harga": float(h_jual_c), "Satuan": sat_final,
                "Total_Row": float(qty_c * h_jual_c)
            }
            item_lama = next(
                (x for x in st.session_state.cart
                 if _norm_name(x['Nama Barang']) == _norm_name(pilihan_barang)), None
            )

            if item_lama:
                st.warning(
                    f"⚠️ **{pilihan_barang}** sudah ada di keranjang "
                    f"({item_lama['Qty']} {item_lama['Satuan']} @ Rp {item_lama['Harga']:,.0f}). "
                    f"Mau ditimpa dengan input baru ({int(qty_c)} {sat_final} @ Rp {h_jual_c:,.0f})?"
                )
                cy, cn = st.columns(2)
                if cy.button("🔄 Ya, Timpa", key="btn_timpa_dup", type="primary", use_container_width=True):
                    add_to_cart(item_baru)
                if cn.button("❌ Batal", key="btn_batal_dup", use_container_width=True):
                    st.session_state.widget_id += 1
                    st.rerun()
            else:
                if st.button("➕ Masukkan ke Keranjang", use_container_width=True, type="primary"):
                    add_to_cart(item_baru)
        else:
            st.markdown("""<div style="text-align:center; padding:20px 0; color:#7a9ab8;">
                <div style="font-size:2rem; margin-bottom:8px;">🔍</div>
                <div style="font-size:0.88rem; color:#5a7a9a;">Ketik atau klik dropdown di atas untuk mencari barang</div>
            </div>""", unsafe_allow_html=True)

    if st.session_state.cart:
        render_section_title(f"🛒 Keranjang ({len(st.session_state.cart)} item)")
        total_cart = sum(x['Total_Row'] for x in st.session_state.cart)
        tax_cart   = total_cart * 0.11
        grand_cart = total_cart + tax_cart

        m1, m2 = st.columns(2)
        m1.metric("📦 Item", f"{len(st.session_state.cart)} jenis")
        m2.metric("💵 Sub Total", f"Rp {total_cart:,.0f}")
        st.metric("🧾 Total + PPN", f"Rp {grand_cart:,.0f}")
        st.markdown("<br>", unsafe_allow_html=True)

        for i, item in enumerate(st.session_state.cart):
            with st.container(border=True):
                st.markdown(
                    f"<span style='color:#002855;font-weight:700;font-size:0.95rem;'>{item['Nama Barang']}</span><br>"
                    f"<span style='color:#5a7a9a;font-size:0.80rem;'>@ Rp {item['Harga']:,.0f} / {item['Satuan']}</span>",
                    unsafe_allow_html=True
                )
                ca, cb = st.columns([3, 1])
                ca.markdown(
                    f"<span style='color:#002855;font-weight:700;'>🔢 {item['Qty']} {item['Satuan']} &nbsp;·&nbsp; Rp {item['Total_Row']:,.0f}</span>",
                    unsafe_allow_html=True
                )
                if cb.button("✕ Hapus", key=f"del_item_{i}"):
                    st.session_state.cart.pop(i); st.rerun()

        st.divider()
        if st.button(f"🚀 KIRIM PENAWARAN KE PAK {MARKETING_NAME.upper()}", use_container_width=True, type="primary"):
            if not nama_toko:
                st.error("⚠️ Nama Toko/Perusahaan wajib diisi!")
            else:
                sheet = get_user_worksheet(st.session_state.auth_user)
                if sheet:
                    wkt = (datetime.utcnow() + timedelta(hours=7)).strftime("%Y-%m-%d %H:%M")
                    sheet.append_row([wkt, nama_toko, up_nama, wa_nomor, str(st.session_state.cart), "Pending", MARKETING_NAME])
                    st.session_state.pop("gs_all_vals", None)
                    st.balloons(); st.success(f"✅ Penawaran untuk **{nama_toko}** berhasil terkirim!")
                    st.session_state.cart = []; time.sleep(1); st.rerun()

        if st.button("🗑️ Kosongkan Keranjang", use_container_width=True):
            st.session_state.cart = []; st.rerun()


# =========================================================
# SALES DASHBOARD
# =========================================================
elif menu == "👨‍💻 Sales Dashboard":
    render_header("Sales Dashboard", "Kelola antrean penawaran", "🔐 Login Diperlukan")

    if not require_login():
        st.stop()

    if True:  # menjaga indentasi blok lama (dulu bagian 'else' dari cek password)
        col_inf, col_out, col_ref = st.columns([3, 1, 1])
        col_inf.success(f"✅ Login sebagai **{MARKETING_NAME}** — {MARKETING_TITLE}")
        if col_out.button("🚪 Logout", use_container_width=True, key="btn_logout"):
            st.session_state.auth_user = None
            st.rerun()
        if col_ref.button("🔄 Refresh", use_container_width=True, key="btn_refresh"):
            st.session_state.saved_items_cache = {}
            st.session_state.pop("gs_all_vals", None)
            st.cache_data.clear()
            st.rerun()

        if st.session_state.auth_user == "asin":
            with st.expander("📁 Update Database Barang (.csv)", expanded=False):
                st.caption("Upload file CSV baru untuk mengganti database produk.")
                up_f2 = st.file_uploader("Pilih file CSV baru:", type=["csv"], key="csv_up_login")
                if up_f2:
                    if st.button("🚀 Update Database Sekarang", key="btn_csv_login", type="primary"):
                        with open("database_barang.csv", "wb") as f:
                            f.write(up_f2.getbuffer())
                        st.cache_data.clear()
                        st.success("✅ Database berhasil diperbarui!")
                        time.sleep(1); st.rerun()

        sheet = get_user_worksheet(st.session_state.auth_user)
        if sheet:
            try:
                # Ambil semua baris HANYA sekali per sesi (bukan setiap rerun akibat
                # klik checkbox/qty/dsb). Cache dibuang manual lewat tombol Refresh,
                # atau otomatis setelah ada aksi yang mengubah data (simpan/selesai).
                if "gs_all_vals" not in st.session_state:
                    st.session_state.gs_all_vals = sheet.get_all_values()
                all_vals = st.session_state.gs_all_vals
                if len(all_vals) > 1:
                    raw_headers   = all_vals[0]
                    clean_headers = [h.strip().lstrip('\ufeff') for h in raw_headers]
                    required_cols = ["Waktu", "Customer", "UP", "WA", "Pesanan", "Status", "Sales"]
                    df_gs = pd.DataFrame(all_vals[1:], columns=clean_headers)
                    for col in required_cols:
                        if col not in df_gs.columns: df_gs[col] = ""
                    for col in required_cols:
                        df_gs[col] = df_gs[col].astype(str).str.strip()

                    # Tab ini sudah eksklusif milik user yang login (Antrean_<Nama>),
                    # jadi gak perlu filter kolom Sales lagi seperti waktu masih 1 sheet gabungan.
                    pending = df_gs[df_gs['Status'].str.lower() == 'pending']

                    total_all     = len(df_gs)
                    total_pending = len(pending)
                    total_done    = total_all - total_pending

                    dm1, dm2, dm3 = st.columns(3)
                    dm1.metric("📋 Total",  total_all)
                    dm2.metric("⏳ Pending", total_pending)
                    dm3.metric("✅ Selesai", total_done)
                    st.markdown("<br>", unsafe_allow_html=True)

                    if not pending.empty:
                        render_section_title(f"⏳ Antrean Pending ({total_pending})")

                        for idx, row in pending.iterrows():
                            real_row_idx = idx + 2
                            try:
                                items_preview = ast.literal_eval(str(row['Pesanan']))
                                n_items = len(items_preview)
                            except:
                                items_preview = []; n_items = 0

                            waktu_val    = row.get('Waktu', '')
                            customer_val = row.get('Customer', '')
                            up_val       = row.get('UP', '')
                            wa_val       = row.get('WA', '')

                            with st.expander(f"🏢 {customer_val} · {n_items} item · {waktu_val}", expanded=True):
                                st.info(f"🏢 **{customer_val}** &nbsp;|&nbsp; 👤 UP: **{up_val}** &nbsp;|&nbsp; 📞 **{wa_val}**")
                                st.markdown("---")

                                try:
                                    items_list = ast.literal_eval(str(row['Pesanan']))
                                except:
                                    items_list = []

                                if real_row_idx in st.session_state.saved_items_cache:
                                    items_list = st.session_state.saved_items_cache[real_row_idx]

                                # Data lama yang kebetulan sudah kembar di Sheets: gabungkan
                                # (Qty dijumlah) supaya tidak bentrok widget key. Tersimpan
                                # permanen setelah klik "SIMPAN PERUBAHAN DATA".
                                items_list, kembar_lama = dedupe_items(items_list)
                                if kembar_lama:
                                    st.warning(
                                        "⚠️ Ada barang dobel di penawaran ini dan sudah digabung otomatis "
                                        "(Qty dijumlahkan): " + ", ".join(f"**{k}**" for k in kembar_lama)
                                        + ". Cek Qty-nya lalu klik **Simpan Perubahan Data**."
                                    )

                                # ── PERBAIKAN: isi semua harga/satuan yang kosong (0) dari Master ──
                                # Qty, urutan, dan nama barang TIDAK berubah. Hasil langsung
                                # disimpan permanen ke Google Sheets.
                                # CATATAN: tombol ini membaca data yang SUDAH TERSIMPAN, jadi kalau
                                # ada Qty/urutan yang diubah tapi belum disimpan, klik
                                # "Simpan Perubahan Data" dulu sebelum pakai tombol ini.
                                kosong = [x for x in items_list if float(x.get('Harga', 0) or 0) == 0]
                                if kosong:
                                    st.warning(f"⚠️ {len(kosong)} barang harganya masih 0.")
                                    if st.button("💰 Isi semua harga dari Master",
                                                 key=f"fill_master_{real_row_idx}",
                                                 type="primary", use_container_width=True):
                                        fixed = []
                                        for x in items_list:
                                            rm = df_barang[df_barang['Nama Barang'] == x['Nama Barang']]
                                            h = float(x.get('Harga', 0) or 0)
                                            s = str(x.get('Satuan', '')).strip()
                                            if h == 0 and not rm.empty:
                                                h = float(rm['Harga'].values[0])
                                                s = s or str(rm['Satuan'].values[0]).strip()
                                            q = int(x.get('Qty', 1))
                                            fixed.append({
                                                "Nama Barang": x['Nama Barang'], "Qty": q,
                                                "Harga": h, "Satuan": s, "Total_Row": q * h
                                            })
                                        with st.spinner("Mengisi harga & menyimpan ke Google Sheets..."):
                                            ok_f, msg_f = save_to_gsheet_verified(sheet, real_row_idx, fixed)
                                        if ok_f:
                                            st.session_state.saved_items_cache[real_row_idx] = fixed
                                            st.session_state.pop("gs_all_vals", None)
                                            clear_row_state(real_row_idx)
                                            st.rerun()
                                        else:
                                            st.error(f"⚠️ Gagal menyimpan: {msg_f}")

                                render_section_title("📝 Edit Daftar Barang")
                                st.caption("💡 Ubah **Pos** untuk urutan. Centang 🗑️ untuk hapus.")

                                for i, r in enumerate(items_list):
                                    nama_item = r['Nama Barang']
                                    u_k = item_key(real_row_idx, nama_item)
                                    if f"h_{u_k}" not in st.session_state:
                                        st.session_state[f"h_{u_k}"] = int(float(r.get('Harga', 0)))
                                    if f"s_{u_k}" not in st.session_state:
                                        st.session_state[f"s_{u_k}"] = str(r.get('Satuan', 'Pcs')).strip()
                                    if f"q_{u_k}" not in st.session_state:
                                        st.session_state[f"q_{u_k}"] = int(r.get('Qty', 1))
                                    if f"p_{u_k}" not in st.session_state:
                                        st.session_state[f"p_{u_k}"] = float(i + 1)
                                    if f"m_{u_k}" not in st.session_state:
                                        st.session_state[f"m_{u_k}"] = "Pcs/Tetap"
                                    if f"isi_{u_k}" not in st.session_state:
                                        st.session_state[f"isi_{u_k}"] = 10

                                temp_up   = []
                                list_mode = ["Pcs/Tetap", "Lusin (12)", "Dus", "Box", "Pack", "Set", "Rim"]

                                for i, r in enumerate(items_list):
                                    nama_item    = r['Nama Barang']
                                    u_k          = item_key(real_row_idx, nama_item)
                                    row_master   = df_barang[df_barang['Nama Barang'] == nama_item]
                                    harga_master = float(row_master['Harga'].values[0]) if not row_master.empty else float(r.get('Harga', 0))
                                    satuan_master= str(row_master['Satuan'].values[0]).strip() if not row_master.empty else str(r.get('Satuan', 'Pcs'))

                                    with st.container(border=True):
                                        harga_tersimpan  = st.session_state.get(f"h_{u_k}", int(float(r.get('Harga', 0))))
                                        satuan_tersimpan = st.session_state.get(f"s_{u_k}", str(r.get('Satuan', '')))
                                        st.markdown(
                                            f"<span style='color:#002855;font-weight:700;font-size:0.95rem;'>{nama_item}</span><br>"
                                            f"<span style='color:#5a7a9a;font-size:0.75rem;'>📋 Master: Rp {harga_master:,.0f} / {satuan_master}</span><br>"
                                            f"<span style='color:#B8860B;font-size:0.75rem;font-weight:600;'>💾 Tersimpan: Rp {harga_tersimpan:,.0f} / {satuan_tersimpan}</span>",
                                            unsafe_allow_html=True
                                        )
                                        st.markdown("")
                                        c1, c2 = st.columns(2)
                                        mode = c1.selectbox("Kalkulasi", list_mode, key=f"m_{u_k}")
                                        nq   = c2.number_input("Qty", min_value=1, step=1, key=f"q_{u_k}")

                                        if mode in ["Dus", "Box", "Pack", "Set"]:
                                            st.number_input(f"Isi per {mode}", min_value=1, step=1, key=f"isi_{u_k}")

                                        if mode != "Pcs/Tetap":
                                            if mode == "Lusin (12)":
                                                harga_kalkulasi = int(harga_master * 12); sat_kalkulasi = "Lusin"
                                            elif mode == "Rim":
                                                harga_kalkulasi = int(harga_master); sat_kalkulasi = "Rim"
                                            else:
                                                isi_val = st.session_state.get(f"isi_{u_k}", 10)
                                                harga_kalkulasi = int(harga_master * isi_val); sat_kalkulasi = mode
                                            if st.button(f"▶ Apply {sat_kalkulasi} — Rp {harga_kalkulasi:,.0f}", key=f"apply_{u_k}", use_container_width=True):
                                                st.session_state[f"h_{u_k}"] = harga_kalkulasi
                                                st.session_state[f"s_{u_k}"] = sat_kalkulasi
                                                st.rerun()

                                        c3, c4 = st.columns(2)
                                        ns  = c3.text_input("Unit",        key=f"s_{u_k}")
                                        nh  = c4.number_input("Harga Jual", min_value=0, step=500, key=f"h_{u_k}", format="%d")
                                        c5, c6 = st.columns([2, 1])
                                        np_ = c5.number_input("Pos (urutan)", min_value=0.1, step=0.1, format="%.1f", key=f"p_{u_k}")
                                        td  = c6.checkbox("🗑️ Hapus", key=f"d_{u_k}")
                                        temp_up.append({"del": td, "pos": np_, "Nama": nama_item, "Qty": nq, "Harga": nh, "Sat": ns})

                                st.markdown("---")
                                add_b = st.multiselect(
                                    "➕ Tambah Barang Baru:",
                                    options=df_barang['Nama Barang'].tolist(),
                                    key=f"add_new_{real_row_idx}",
                                    placeholder="Pilih barang untuk ditambahkan..."
                                )

                                # Barang yang dipilih tapi sudah ada di penawaran ini akan
                                # OTOMATIS dilewati saat simpan (item yang dicentang 🗑️ Hapus
                                # tidak dihitung, jadi boleh ditambahkan lagi).
                                nama_aktif = {_norm_name(x['Nama']) for x in temp_up if not x['del']}
                                akan_dilewati = [p for p in add_b if _norm_name(p) in nama_aktif]
                                if akan_dilewati:
                                    st.info(
                                        "ℹ️ Sudah ada di penawaran, **tidak akan ditambahkan lagi**: "
                                        + ", ".join(f"**{d}**" for d in akan_dilewati)
                                        + ". Ubah Qty di item yang sudah ada kalau perlu."
                                    )

                                if st.button("💾 SIMPAN PERUBAHAN DATA", key=f"btn_save_{real_row_idx}", use_container_width=True):
                                    final = sorted([x for x in temp_up if not x['del']], key=lambda x: x['pos'])

                                    # Tambah barang baru — lewati yang sudah ada / dobel pilih
                                    nama_final = {_norm_name(x['Nama']) for x in final}
                                    dilewati = []
                                    for p in add_b:
                                        if _norm_name(p) in nama_final:
                                            dilewati.append(p)
                                            continue
                                        rb = df_barang[df_barang['Nama Barang'] == p].iloc[0]
                                        final.append({"Nama": p, "Qty": 1, "Harga": float(rb['Harga']), "Sat": str(rb['Satuan'])})
                                        nama_final.add(_norm_name(p))

                                    save_data = [
                                        {
                                            "Nama Barang": x['Nama'],
                                            "Qty": x['Qty'],
                                            "Harga": x['Harga'],
                                            "Satuan": x['Sat'],
                                            "Total_Row": x['Qty'] * x['Harga']
                                        }
                                        for x in final
                                    ]

                                    with st.spinner("Menyimpan ke Google Sheets..."):
                                        ok, msg = save_to_gsheet_verified(sheet, real_row_idx, save_data)

                                    if ok:
                                        st.session_state.saved_items_cache[real_row_idx] = save_data
                                        st.session_state.pop("gs_all_vals", None)
                                        clear_row_state(real_row_idx)
                                        st.session_state.pop(f"add_new_{real_row_idx}", None)  # kosongkan pilihan tambah barang
                                        st.success(f"✅ Tersimpan & terverifikasi! {len(save_data)} barang.")
                                        if dilewati:
                                            st.warning(
                                                "⚠️ Tidak ditambahkan karena sudah ada: "
                                                + ", ".join(f"**{d}**" for d in dilewati)
                                            )
                                            time.sleep(2.5)
                                        else:
                                            time.sleep(1)
                                        st.rerun()
                                    else:
                                        st.error(f"⚠️ Simpan gagal: {msg}. Coba lagi.")

                                if real_row_idx in st.session_state.saved_items_cache:
                                    current_items = st.session_state.saved_items_cache[real_row_idx]
                                else:
                                    current_items = read_row_fresh(sheet, real_row_idx)
                                    if not current_items:
                                        current_items = items_list
                                    # Simpan ke cache SEKARANG juga, supaya rerun berikutnya
                                    # (misal: klik checkbox/qty di item lain) tidak memicu
                                    # API call + baca ulang row ini dari Google Sheets lagi.
                                    st.session_state.saved_items_cache[real_row_idx] = current_items

                                if current_items:
                                    f_df = pd.DataFrame(current_items)
                                    subt = f_df['Total_Row'].sum(); tax = subt * 0.11; gtot = subt + tax

                                    st.markdown("---")
                                    render_section_title("🖨️ Download Quotation")
                                    t1, t2 = st.columns(2)
                                    t1.metric("Sub Total",   f"Rp {subt:,.0f}")
                                    t2.metric("Grand Total", f"Rp {gtot:,.0f}")
                                    st.metric("PPN 11%", f"Rp {tax:,.0f}")
                                    st.markdown("<br>", unsafe_allow_html=True)

                                    no_s = st.text_input("📄 Nomor Surat:", value="/S-TTS/XII/2026", key=f"ns_print_{real_row_idx}")

                                    # ── Timestamp buat bedain tiap file hasil revisi ──
                                    # Ditaruh di sini (bukan pas generate) supaya nama file
                                    # ke-lock ke waktu render terakhir, jadi tiap kali habis
                                    # klik Simpan Perubahan lalu download ulang, namanya beda.
                                    waktu_file = (datetime.utcnow() + timedelta(hours=7)).strftime("%d%m%y_%H%M")
                                    safe_cust  = "".join(
                                        c for c in str(customer_val) if c.isalnum() or c in (" ", "-", "_")
                                    ).strip().replace(" ", "_")

                                    b1, b2 = st.columns(2)
                                    pdf_data = generate_pdf(no_s, customer_val, up_val, f_df, subt, tax, gtot)
                                    b1.download_button(
                                        label="📩 PDF", data=pdf_data,
                                        file_name=f"Quo_{safe_cust}_{waktu_file}.pdf",
                                        key=f"btn_p_{real_row_idx}",
                                        use_container_width=True, type="primary"
                                    )
                                    xls_data = generate_excel(no_s, customer_val, up_val, f_df, subt, tax, gtot)
                                    b2.download_button(
                                        label="📊 Excel", data=xls_data,
                                        file_name=f"Quo_{safe_cust}_{waktu_file}.xlsx",
                                        key=f"btn_x_{real_row_idx}",
                                        use_container_width=True
                                    )

                                    st.markdown("<br>", unsafe_allow_html=True)
                                    if st.button("✅ TANDAI SELESAI & HAPUS DARI ANTREAN",
                                                 key=f"done_btn_{real_row_idx}",
                                                 type="primary", use_container_width=True):
                                        sheet.update_cell(real_row_idx, 6, "Processed")
                                        if real_row_idx in st.session_state.saved_items_cache:
                                            del st.session_state.saved_items_cache[real_row_idx]
                                        st.session_state.pop("gs_all_vals", None)
                                        st.success(f"✅ Penawaran {customer_val} selesai.")
                                        st.rerun()
                    else:
                        st.markdown(f"""<div style="text-align:center; padding:48px 20px; color:#7a9ab8;">
                            <div style="font-size:3rem; margin-bottom:12px;">🎉</div>
                            <div style="font-size:1.1rem; font-weight:700; color:#002855;">Antrean Bersih!</div>
                            <div style="font-size:0.85rem; margin-top:6px;">Semua penawaran sudah diproses, Pak {MARKETING_NAME}.</div>
                        </div>""", unsafe_allow_html=True)

            except Exception as e:
                st.error(f"❌ Error Sistem: {e}")
                import traceback
                st.code(traceback.format_exc(), language="python")
