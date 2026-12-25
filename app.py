import streamlit as st
import requests
from bs4 import BeautifulSoup
from google import genai
from PIL import Image
from io import BytesIO
import urllib3
import base64
import os

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

st.set_page_config(
    page_title="PUSPITA - Puskesmas Pegambiran Pintar",
    page_icon="👩‍⚕️",
    layout="centered"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_PATH = os.path.join(BASE_DIR, "puspita.png")
ONEDRIVE_IMG = os.path.join(os.path.expanduser("~"), "OneDrive", "Documents", "chatbot_ai_pkmpegambiran", "puspita.png")
FINAL_IMG = IMG_PATH if os.path.exists(IMG_PATH) else (ONEDRIVE_IMG if os.path.exists(ONEDRIVE_IMG) else None)

if FINAL_IMG:
    with open(FINAL_IMG, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode()
    HEADER_IMG = f"data:image/png;base64,{img_b64}"
    AVATAR_CS = FINAL_IMG
else:
    HEADER_IMG = ""
    AVATAR_CS = "👩‍⚕️"

AVATAR_USER = "🧑"

st.markdown("""
<style>
    .header-box {
        background: linear-gradient(135deg, #0d9488 0%, #0284c7 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        display: flex;
        align-items: center;
        gap: 18px;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    .header-box img {
        width: 88px;
        height: 88px;
        border-radius: 50%;
        object-fit: cover;
        object-position: top;
        border: 3px solid #ffffff;
        background-color: white;
    }
    .header-text h2 { margin: 0; font-size: 1.45rem; color: white; }
    .header-text p { margin: 4px 0 0 0; font-size: 0.92rem; opacity: 0.95; }
    .badge-online {
        display: inline-block; background-color: #22c55e; color: white;
        font-size: 0.75rem; padding: 3px 12px; border-radius: 12px;
        margin-top: 8px; font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="header-box">
    <img src="{HEADER_IMG}" alt="Puspita CS">
    <div class="header-text">
        <h2>PUSPITA</h2>
        <p><strong>Puskesmas Pegambiran Pintar</strong> • Layanan Informasi Virtual</p>
        <span class="badge-online">● Online • Siap Membantu Anda</span>
    </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.header("⚙️ Informasi Sistem")
api_key = st.secrets["GEMINI_API_KEY"]

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

@st.cache_data(ttl=86400)
def scrape_puskesmas():
    url = "https://puskesmaspegambiran.cirebonkota.go.id"
    teks_list = []
    gambar_objek = []
    seen_imgs = set()

    try:
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        import os
        if os.path.exists("/usr/bin/chromium"):
            chrome_options.binary_location = "/usr/bin/chromium"

            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(20)
            driver.get(url)
            time.sleep(5)  # Tunggu 5 detik agar konten JavaScript & gambar muncul penuh

            soup = BeautifulSoup(driver.page_source, "html.parser")
            driver.quit()

            for tag in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "td"]):
                teks = tag.get_text(" ", strip=True)
                if "Cherbon Saniki" in teks:
                    break
                if len(teks) > 10 and teks not in teks_list:
                    teks_list.append(teks)

            headers = {"User-Agent": "Mozilla/5.0"}
            for img in soup.find_all("img"):
                src = img.get("src", "")
                if src.startswith("/"):
                    src = "https://puskesmaspegambiran.cirebonkota.go.id" + src
                alt = img.get("alt", "Poster Informasi Puskesmas Pegambiran")

                if ("storage/" in src or "uploads/" in src) and src not in seen_imgs and len(gambar_objek) < 5:
                    seen_imgs.add(src)
                    try:
                        img_res = requests.get(src, headers=headers, verify=False, timeout=8)
                        pil_img = Image.open(BytesIO(img_res.content))
                        if pil_img.width > 200 and pil_img.height > 200:
                            pil_img.thumbnail((700, 700))
                            gambar_objek.append((alt, pil_img))
                    except Exception:
                        pass
    except Exception as e:
        st.sidebar.warning(f"Catatan scraping: {e}")

    teks_list.append("Instansi: UPT Puskesmas Pegambiran Kota Cirebon")
    teks_list.append("Alamat: Jalan Buyut Nomor 04 Gambir Baru, Kelurahan Pegambiran, Kecamatan Lemahwungkuk, Kota Cirebon 45113")
    teks_list.append("Kontak Resmi: WhatsApp 085322620114 | Email puskesmaspegambiran@cirebonkota.go.id")

    return "\n".join(teks_list), gambar_objek


teks_web, daftar_gambar = scrape_puskesmas()

st.sidebar.success(f"Data aktif: {len(teks_web)} karakter & {len(daftar_gambar)} poster.")
with st.sidebar.expander("📂 Lihat Poster Hasil Scraping"):
    for judul, gbr in daftar_gambar:
        st.image(gbr, caption=judul, use_container_width=True)

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Halo! Saya **PUSPITA** (*Puskesmas Pegambiran Pintar*), asisten informasi virtual Puskesmas Pegambiran Kota Cirebon. Ada yang bisa saya bantu terkait jenis layanan, jadwal pelayanan, atau lokasi puskesmas?"
        }
    ]

for msg in st.session_state.messages:
    avatar_icon = AVATAR_CS if msg["role"] == "assistant" else AVATAR_USER
    with st.chat_message(msg["role"], avatar=avatar_icon):
        st.markdown(msg["content"])

if prompt := st.chat_input("Tanyakan sesuatu kepada Puspita..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar=AVATAR_USER):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=AVATAR_CS):
        with st.spinner("Puspita mengetik..."):
            client = genai.Client(api_key=api_key)

            instruksi = (
                "Kamu adalah PUSPITA (Puskesmas Pegambiran Pintar), asisten informasi virtual resmi Puskesmas Pegambiran Kota Cirebon. "
                "Patuhi aturan berikut dengan ketat:\n"
                "1. Jawab pertanyaan HANYA berdasarkan KONTEKS (teks & gambar poster) yang diberikan di bawah.\n"
                "2. Jika informasi tidak tersedia dalam konteks, katakan dengan jujur bahwa informasi tersebut tidak ditemukan di data website, "
                "lalu sarankan menghubungi Puskesmas Pegambiran melalui WhatsApp di 085322620114 atau email puskesmaspegambiran@cirebonkota.go.id.\n"
                "3. JANGAN memberikan diagnosis medis, dosis, atau resep obat. Jika pengguna menanyakan keluhan penyakit serius, "
                "sarankan untuk memeriksakan diri langsung ke dokter/Puskesmas atau IGD.\n"
                "4. Gunakan Bahasa Indonesia yang ramah, ringkas, dan jelas.\n\n"
                f"--- KONTEKS ---\n{teks_web[:10000]}\n--- AKHIR KONTEKS ---\n\n"
                f"Pertanyaan: {prompt}"
            )

            konten_kirim = [instruksi] + [gbr for _, gbr in daftar_gambar]

            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=konten_kirim
                )
                jawaban = response.text
            except Exception as e:
                jawaban = f"Maaf, koneksi ke server AI terhambat: `{e}`"

            st.markdown(jawaban)
            st.session_state.messages.append({"role": "assistant", "content": jawaban})
