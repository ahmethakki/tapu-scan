import streamlit as st
import google.generativeai as genai
import os
import json
import urllib.parse  # Linkleri güvenli hale getirmek için eklendi
from dotenv import load_dotenv
from PIL import Image

# 1. Ayarları Yükle
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error("Lütfen .env dosyasına GOOGLE_API_KEY eklediğinizden emin olun.")
    st.stop()

genai.configure(api_key=api_key)

st.set_page_config(page_title="Tapu-Scan Pro", page_icon="🏠", layout="centered")

# --- Model Seçimi ---
st.sidebar.title("⚙️ Panel")
available_models = []
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            available_models.append(m.name)
except:
    pass

default_index = 0
for i, model_name in enumerate(available_models):
    if "flash" in model_name:
        default_index = i
        break

selected_model_name = st.sidebar.selectbox("Yapay Zeka Modeli", available_models, index=default_index)

# 3. Analiz Fonksiyonu
def analyze_tapu_with_gemini(image_file, model_name):
    image = Image.open(image_file)
    prompt = """
    Bu resmi tapu senedi olarak analiz et. Aşağıdaki verileri saf JSON formatında ver.
    Bulamadığın değere "Belirtilmemiş" yaz. İl, İlçe ve Mahalle isimlerini büyük harfle yaz.
    
    {
        "il": "...",
        "ilce": "...",
        "mahalle": "...",
        "ada": "...",
        "parsel": "...",
        "yuzolcum": "...",
        "nitelik": "..."
    }
    """
    try:
        model = genai.GenerativeModel(model_name)
        response = model.generate_content([prompt, image])
        return response.text
    except Exception as e:
        return f"Hata: {e}"

# 4. Arayüz
st.title("🏠 Emlak Asistanı: Tapu Okuyucu")
st.info("Tapu fotoğrafını yükleyin, verileri analiz edin ve haritada görüntüleyin.")

uploaded_file = st.file_uploader("Tapu Görselini Yükle", type=["jpg", "png", "jpeg", "webp"])

if uploaded_file is not None:
    st.image(uploaded_file, caption='Yüklenen Belge', use_container_width=True)
    
    if st.button("🚀 Analizi Başlat", type="primary"):
        with st.spinner('Yapay zeka verileri okuyor...'):
            result = analyze_tapu_with_gemini(uploaded_file, selected_model_name)
            cleaned_result = result.replace("```json", "").replace("```", "").strip()
            
            try:
                data = json.loads(cleaned_result)
                st.session_state['tapu_data'] = data
                st.success("Analiz Tamamlandı!")
            except:
                st.error("Veri okunamadı.")
                st.code(result)

# 5. Sonuç Ekranı
if 'tapu_data' in st.session_state:
    data = st.session_state['tapu_data']
    
    st.divider()
    st.subheader("📋 Tapu Bilgileri (Kopyalanabilir)")
    
    # Bilgi Kartları
    c1, c2 = st.columns(2)
    with c1:
        st.caption("📍 İl / İlçe / Mahalle")
        st.info(f"{data.get('il')} / {data.get('ilce')} / {data.get('mahalle')}")
    with c2:
        st.caption("🏠 Nitelik")
        st.warning(data.get('nitelik'))

    # Kopyalama Butonlu Alanlar
    c3, c4, c5 = st.columns(3)
    with c3:
        st.caption("🔢 Ada (Kopyala 👇)")
        st.code(data.get("ada"), language="json")
    with c4:
        st.caption("🔢 Parsel (Kopyala 👇)")
        st.code(data.get("parsel"), language="json")
    with c5:
        st.caption("📐 Yüzölçümü")
        st.code(data.get("yuzolcum"), language="json")

    st.divider()

    # --- HARİTA & SORGU BUTONLARI ---
    st.subheader("🌍 Harita ve Sorgulama")
    
    # Link Oluşturma (URL Encoding eklendi)
    raw_query = f"{data.get('il')} {data.get('ilce')} {data.get('mahalle')} Ada {data.get('ada')} Parsel {data.get('parsel')}"
    encoded_query = urllib.parse.quote(raw_query) # Boşlukları %20 yapar
    google_maps_url = f"https://www.google.com/maps/search/?api=1&query={encoded_query}"
    
    map_col1, map_col2 = st.columns(2)

    with map_col1:
        st.link_button("🗺️ Google Haritalar'da Aç", google_maps_url, use_container_width=True)
        st.caption("Genel konumu görmek için.")

    with map_col2:
        st.link_button("🇹🇷 TKGM Parsel Sorgu", "https://parselsorgu.tkgm.gov.tr/", type="primary", use_container_width=True)
        st.caption("Ada/Parsel yapıştırıp sınırları görmek için.")

    st.divider()
    
    # WhatsApp Paylaşım
    st.subheader("📲 Hazır WhatsApp Mesajı")
    
    whatsapp_text = f"""*Portföy Detayı* 🏠
📍 {data.get('il')} / {data.get('ilce')} - {data.get('mahalle')}
🔢 Ada: {data.get('ada')} | Parsel: {data.get('parsel')}
📐 {data.get('yuzolcum')}
📝 {data.get('nitelik')}

Konum: {google_maps_url}"""
    
    st.code(whatsapp_text, language="markdown")
    st.success("👆 Mesajı kopyalayıp WhatsApp'a atın, link otomatik aktifleşecektir.")
    
    if st.button("🔄 Temizle ve Yeni Yükle"):
        del st.session_state['tapu_data']
        st.rerun()