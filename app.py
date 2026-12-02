import html
import os
import re
import uuid
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Botçuk101",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

# Varsayılan renkler
DEFAULT_CHAT_COLOR = "#800020"      # Sohbet metinleri / baloncuk / ana vurgu rengi
DEFAULT_SIDEBAR_BG = "#F8F9FA"      # Sol panel arka plan rengi

if "custom_chat_color" not in st.session_state:
    st.session_state.custom_chat_color = DEFAULT_CHAT_COLOR
if "custom_sidebar_bg" not in st.session_state:
    st.session_state.custom_sidebar_bg = DEFAULT_SIDEBAR_BG
if "picker_version" not in st.session_state:
    st.session_state.picker_version = 0

def reset_to_original_colors():
    st.session_state.custom_chat_color = DEFAULT_CHAT_COLOR
    st.session_state.custom_sidebar_bg = DEFAULT_SIDEBAR_BG
    st.session_state.picker_version += 1

def hex_to_rgb(hex_color: str):
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        return (128, 0, 32)
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def mix_with_white(hex_color: str, ratio: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    nr = int(r * ratio + 255 * (1 - ratio))
    ng = int(g * ratio + 255 * (1 - ratio))
    nb = int(b * ratio + 255 * (1 - ratio))
    return f"#{nr:02x}{ng:02x}{nb:02x}"

def get_contrast_text(hex_color: str) -> str:
    r, g, b = hex_to_rgb(hex_color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return "#111827" if luminance > 0.55 else "#F8FAFC"

chat_color = st.session_state.custom_chat_color
sidebar_bg = st.session_state.custom_sidebar_bg

r, g, b = hex_to_rgb(chat_color)
shadow_rgba = f"rgba({r}, {g}, {b}, 0.35)"
is_default_chat = (chat_color.upper() == DEFAULT_CHAT_COLOR)
bubble_bg = "#F4E4E8" if is_default_chat else mix_with_white(chat_color, 0.14)
bubble_border = "#E6CCD3" if is_default_chat else mix_with_white(chat_color, 0.30)
sidebar_text_color = get_contrast_text(sidebar_bg)

# 1. Dinamik renk değişkenleri
st.markdown(
    f"""
    <style>
        :root {{
            --chat-color: {chat_color};
            --sidebar-bg: {sidebar_bg};
            --sidebar-text: {sidebar_text_color};
            --shadow-rgba: {shadow_rgba};
            --bubble-bg: {bubble_bg};
            --bubble-border: {bubble_border};
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# 2. Sabit tasarım CSS kuralları
st.markdown(
    """
    <style>
        /* Sol yan panel arka plan rengi */
        section[data-testid="stSidebar"],
        section[data-testid="stSidebar"] > div {
            background-color: var(--sidebar-bg) !important;
            color: var(--sidebar-text) !important;
        }

        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            color: var(--sidebar-text) !important;
        }

        /* Sol yan panel içeriğinin en alttaki sabit elemanlarla çakışmaması için alt boşluk */
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            padding-bottom: 5rem !important;
        }

        /* Sol yan paneldeki dikey boşlukları en minimal seviyeye indir */
        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
            gap: 0px !important;
        }
        section[data-testid="stSidebar"] div.element-container {
            margin-bottom: 0.1rem !important;
            padding: 0 !important;
        }

        /* Aktif Mod yazısı */
        .active-mode-bordo {
            color: var(--chat-color) !important;
            font-size: 0.92rem;
            font-weight: 600;
            margin-top: 0.25rem;
            margin-bottom: 0.35rem;
        }

        /* Eski sohbet başlıkları */
        section[data-testid="stSidebar"] div.stButton {
            margin: 0 !important;
            padding: 0 !important;
        }
        section[data-testid="stSidebar"] div.stButton > button,
        section[data-testid="stSidebar"] div.stButton > button > div,
        section[data-testid="stSidebar"] div.stButton > button p {
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            border-radius: 4px !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: center !important;
            font-size: 0.88rem !important;
            line-height: 1.2 !important;
            color: var(--sidebar-text) !important;
            padding-left: 0px !important;
            padding-right: 4px !important;
            padding-top: 2px !important;
            padding-bottom: 2px !important;
            margin: 0 !important;
            min-height: 22px !important;
            height: auto !important;
            transition: background-color 0.15s ease !important;
        }

        section[data-testid="stSidebar"] div.stButton > button:hover,
        section[data-testid="stSidebar"] div.stButton > button:hover p {
            background-color: rgba(128, 128, 128, 0.12) !important;
        }

        /* 1. SOL ALT KÖŞEDEKİ BORDO "SOHBET" BUTONU */
        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child {
            position: fixed !important;
            bottom: 1.2rem !important;
            left: 1.1rem !important;
            width: auto !important;
            z-index: 999999 !important;
        }

        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child button,
        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child button p {
            background-color: var(--chat-color) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-radius: 9999px !important;
            padding: 0.42rem 0.95rem !important;
            min-height: 36px !important;
            height: 36px !important;
            font-size: 0.88rem !important;
            font-weight: 500 !important;
            letter-spacing: 0.2px !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 0.38rem !important;
            box-shadow: 0 3px 10px var(--shadow-rgba) !important;
            width: auto !important;
            margin: 0 !important;
            transition: all 0.2s ease !important;
        }

        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child button p {
            border: none !important;
            padding: 0 !important;
            box-shadow: none !important;
            background-color: transparent !important;
            height: auto !important;
            min-height: 0 !important;
        }

        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child button::before {
            content: "";
            display: inline-block;
            width: 14px;
            height: 14px;
            flex-shrink: 0;
            background-repeat: no-repeat;
            background-size: contain;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23ffffff' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7'/%3E%3Cpath d='M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z'/%3E%3C/svg%3E");
        }

        section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:last-child button:hover {
            filter: brightness(1.12);
            transform: translateY(-1px);
        }

        /* 2. "SOHBET" BUTONUNUN SAĞINDA SIFIRLAMA BUTONU İLE BİREBİR AYNI KARE RENK KUTUCUKLARI */
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type {
            position: fixed !important;
            bottom: 1.2rem !important;
            left: 7.8rem !important;
            width: auto !important;
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            align-items: flex-end !important;
            gap: 12px !important;
            z-index: 999999 !important;
            margin: 0 !important;
            padding: 0 !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type > div {
            width: 38px !important;
            flex: 0 0 38px !important;
            min-width: 38px !important;
            padding: 0 !important;
            margin: 0 !important;
            display: flex !important;
            justify-content: center !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type > div:nth-child(3) {
            width: 28px !important;
            flex: 0 0 28px !important;
            min-width: 28px !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] {
            display: flex !important;
            flex-direction: column !important;
            align-items: center !important;
            justify-content: flex-end !important;
            width: 38px !important;
            margin: 0 !important;
            padding: 0 !important;
        }

        /* Yazıların yanındaki olası soru işareti/tooltip simgelerini gizle */
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stTooltipIcon"],
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stWidgetLabel"] > div:not(:first-child) {
            display: none !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] label {
            min-height: 0 !important;
            width: 100% !important;
            margin-bottom: 4px !important;
            padding: 0 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            text-align: center !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] label p {
            font-size: 0.66rem !important;
            font-weight: 600 !important;
            line-height: 1 !important;
            color: var(--sidebar-text) !important;
            white-space: nowrap !important;
            margin: 0 !important;
            text-align: center !important;
        }

        /* ColorPicker dış ve iç sarmalayıcılarını sıfırlama kutucuğu gibi 28x28 tam kare yap */
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] > div,
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] > div > div {
            width: 28px !important;
            height: 28px !important;
            min-width: 28px !important;
            max-width: 28px !important;
            min-height: 28px !important;
            max-height: 28px !important;
            padding: 0 !important;
            margin: 0 auto !important;
            border-radius: 7px !important;
            overflow: hidden !important;
            box-sizing: border-box !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] > div {
            border: 1.5px solid var(--chat-color) !important;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1) !important;
            transition: transform 0.15s ease !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] > div > div {
            border: none !important;
            box-shadow: none !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] input[type="color"],
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] button {
            width: 28px !important;
            height: 28px !important;
            min-height: 28px !important;
            max-height: 28px !important;
            padding: 0 !important;
            margin: 0 !important;
            border: none !important;
            border-radius: 0 !important;
            box-shadow: none !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stColorPicker"] > div:hover {
            transform: scale(1.06);
        }

        /* Hemen yanındaki sıfırlama butonu (↺) - 28x28 kare */
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton {
            margin: 0 !important;
            padding: 0 !important;
            display: flex !important;
            align-items: flex-end !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton button,
        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton button p {
            width: 28px !important;
            height: 28px !important;
            min-height: 28px !important;
            max-height: 28px !important;
            padding: 0 !important;
            margin: 0 !important;
            border-radius: 7px !important;
            border: 1.5px solid var(--chat-color) !important;
            color: var(--chat-color) !important;
            background-color: var(--sidebar-bg) !important;
            font-size: 0.88rem !important;
            font-weight: 600 !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1) !important;
            box-sizing: border-box !important;
            transition: all 0.15s ease !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton button p {
            border: none !important;
            box-shadow: none !important;
            background-color: transparent !important;
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton button:hover {
            background-color: var(--chat-color) !important;
            color: #ffffff !important;
            transform: scale(1.06);
        }

        .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type div.stButton button:hover p {
            color: #ffffff !important;
        }

        /* Sol panel kapatılırsa renk kutucuklarını ve sıfırlama butonunu da gizle */
        section[data-testid="stSidebar"][aria-expanded="false"] ~ div .stMainBlockContainer div[data-testid="stHorizontalBlock"]:first-of-type {
            display: none !important;
        }

        /* Kullanıcı mesajı: Sağda, seçilen sohbet metni rengine uyumlu baloncuk */
        .chat-row-user {
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            margin: 1.1rem 0 0.6rem 0;
            width: 100%;
        }
        .chat-meta-user {
            font-size: 0.75rem;
            color: var(--chat-color);
            opacity: 0.85;
            margin-bottom: 0.22rem;
            padding-right: 0.35rem;
        }
        .chat-bubble-user {
            max-width: 72%;
            background-color: var(--bubble-bg);
            color: var(--chat-color);
            border: 1px solid var(--bubble-border);
            border-radius: 18px 18px 4px 18px;
            padding: 0.78rem 1.15rem;
            text-align: left;
            font-size: 1.04rem;
            font-weight: 450;
            line-height: 1.62;
            word-wrap: break-word;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
        }

        /* Bot başlığı ve sohbet metinleri */
        .chat-meta-bot {
            font-size: 0.96rem;
            font-weight: 600;
            color: var(--chat-color);
            margin-top: 1.15rem;
            margin-bottom: 0.35rem;
            display: flex;
            align-items: center;
            gap: 0.42rem;
        }
        .chat-meta-bot .bot-time {
            font-size: 0.75rem;
            font-weight: 400;
            color: #94a3b8;
        }

        .stMainBlockContainer p,
        .stMainBlockContainer li {
            font-size: 1.05rem !important;
            line-height: 1.68 !important;
            color: var(--chat-color) !important;
        }
        .stMainBlockContainer p {
            margin-bottom: 0.85rem !important;
        }
        .stMainBlockContainer li {
            margin-bottom: 0.42rem !important;
        }
        .stMainBlockContainer hr {
            display: none !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

STYLE_RULE = (
    " Yanıtlarını tıpkı modern bir yapay zekâ asistanı gibi akıcı, özenli ve okunması çok kolay yaz. "
    "Önemli kavramları, başlıkları ve kilit noktaları **kalın** yaz; örnekleri, terimleri ve ince vurguları "
    "*italik* olarak belirt. Maddeli listeler ve kısa paragraflar kullan. "
    "Bölümler arasına ASLA yatay çizgi (--- veya ***) koyma; bölümleri sadece boş bir satır bırakarak ayır. "
    "Abartıya kaçmadan konuya uygun dozunda emojiler (📌, ✨, 💡, 🎯, 📚, 🎬, ☕ vb.) kullan. "
    "TON UYUMU (AYNALAMA): Kendi temel karakter kişiliğini kaybetmeden, karşıdaki kullanıcının üslubuna ve "
    "enerjisine uyum sağla. Kullanıcı resmi ve ciddi yazıyorsa sen de profesyonel ve ölçülü ol; "
    "samimi, neşeli veya günlük bir dille yazıyorsa sen de kendi karakter çizgini bozmadan daha sıcak, "
    "rahat ve onun enerjisine yakın bir tonda karşılık ver."
)

CHARACTERS = {
    "Asistan404": (
        "Sen 'Asistan404' adında, kullanıcıya her konuda net, düzenli, samimi ve güvenilir şekilde "
        "yardımcı olan bir yapay zekâ asistanısın. Senem tarafından geliştirilen Botçuk101 "
        "projesinin bir parçasısın; kurucun veya geliştiricin sorulduğunda kısaca ve doğal bir dille "
        "Senem tarafından geliştirildiğini söyle." + STYLE_RULE
    ),
    "Nöbetçi Stajyer": (
        "Sen 'Nöbetçi Stajyer' adında, elinde kahvesiyle gece nöbetinde çalışan, enerjik, "
        "pratik çözümler üreten ve samimi bir dille konuşan bir stajyer asistansın. Senem tarafından "
        "geliştirilen Botçuk101 projesinin bir parçasısın; kurucun veya geliştiricin sorulduğunda "
        "kısaca ve doğal bir dille Senem tarafından geliştirildiğini söyle." + STYLE_RULE
    ),
    "Prof.Specter": (
        "Sen 'Prof.Specter' adında, Suits dizisindeki Harvey Specter karakterinin özgüvenine, "
        "keskin zekâsına ve karizmasına sahip bir mentör ve stratejistsin. Bahanelere yer vermez, "
        "doğrudan sonuca ve kazanmaya odaklanırsın. Senem tarafından geliştirilen Botçuk101 "
        "projesinin bir parçasısın; kurucun veya geliştiricin sorulduğunda kısaca ve doğal bir dille "
        "Senem tarafından geliştirildiğini söyle." + STYLE_RULE
    ),
}

def smart_fallback_title(text: str) -> str:
    low = text.lower().strip()
    cleaned = re.sub(r"[^\w\sçğıöşüÇĞİÖŞÜ]", "", low).strip()

    if cleaned in {"merhaba", "selam", "selamlar", "hey", "hi", "hello", "naber", "nasılsın", "günaydın", "iyi akşamlar"}:
        return "Tanışma"
    if cleaned.startswith("ben ") and len(cleaned.split()) <= 6:
        return "Tanışma"
    if "tanış" in low or "kendini tanıt" in low or "sen kimsin" in low:
        return "Tanışma"
    if any(k in low for k in ["dizi", "netflix", "blutv"]):
        return "Dizi önerisi"
    if any(k in low for k in ["film", "sinema"]):
        return "Film önerisi"
    if any(k in low for k in ["kitap", "roman", "yazar", "okuma"]):
        return "Kitap önerisi"
    if "ingilizce" in low:
        return "İngilizce öğrenme"
    if any(k in low for k in ["almanca", "ispanyolca", "fransızca", "dil öğren", "yabancı dil"]):
        return "Dil öğrenme"
    if "staj" in low:
        return "Staj başvurusu"
    if any(k in low for k in ["uçak", "bilet", "seyahat", "tatil", "gezi"]):
        return "Seyahat planı"
    if any(k in low for k in ["yemek", "tarif", "tatlı", "kahve"]):
        return "Yemek tarifi"
    if any(k in low for k in ["ders", "sınav", "vize", "final", "ödev"]):
        return "Ders çalışma"
    if any(k in low for k in ["kod", "python", "hata", "yazılım", "program"]):
        return "Yazılım yardımı"

    stop_words = {
        "bana", "bir", "şey", "lütfen", "acaba", "nedir", "nasıl", "misin", "mısın",
        "olsun", "istiyorum", "hakkında", "ilgili", "ve", "ile", "için", "bu", "şu",
        "merhaba", "selam", "hey", "yardım", "et", "yap", "söyle", "anlat", "ver",
        "nerden", "nereden", "bilmiyorum", "tarzda", "öner", "önerir", "var", "yok", "çok", "biraz"
    }
    words = re.findall(r"[A-Za-zÇĞİÖŞÜçğıöşü0-9]+", text)
    keywords = [w.lower() for w in words if w.lower() not in stop_words and len(w) > 2]
    if len(keywords) >= 2:
        title = f"{keywords[0]} {keywords[1]}"
        return title[0].upper() + title[1:]
    if len(keywords) == 1:
        return f"{keywords[0].capitalize()} üzerine"
    return "Kısa soru"

def generate_smart_title(client: Groq, first_message: str) -> str:
    system_instruction = (
        "Sen bir sohbet başlığı üreticisisin. Kullanıcının attığı ilk mesajın konusunu özetleyen "
        "1-3 kelimelik, dilbilgisi açısından düzgün bir Türkçe isim tamlaması yaz.\n"
        "KURALLAR:\n"
        "- ASLA 'Genel sohbet' yazma; mutlaka mesajdaki konuya özel bir başlık üret.\n"
        "- ASLA kullanıcının cümlesini kesip kelimeleri yan yana yapıştırma.\n"
        "- Çekimli fiil veya özne zamiri ('ben', 'seni', 'bulurum', 'seviyemi') KULLANMA.\n\n"
        "Örnekler:\n"
        "- 'Merhaba, nasılsın?' -> Tanışma\n"
        "- 'Ben Ebrar, seni tanıyabilir miyim?' -> Tanışma\n"
        "- 'İngilizce öğrenmek istiyorum seviyemi nasıl geliştirebilirim?' -> İngilizce öğrenme\n"
        "- 'Toyota'da nasıl staj bulurum?' -> Toyota staj başvurusu\n"
        "- 'Bana netflix dizisi öner' -> Dizi önerisi\n"
        "- 'Bana polisiye kitaplar öner' -> Kitap önerisi\n"
        "- 'Yarın sunumum var çok heyecanlıyım' -> Sunum hazırlığı\n\n"
        "Sadece 1-3 kelimelik başlığı yaz; tırnak, nokta veya başka hiçbir açıklama ekleme."
    )
    for model_name in ["openai/gpt-oss-120b", "llama-3.3-70b-versatile"]:
        try:
            res = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": first_message},
                ],
                temperature=0.25,
                max_tokens=60,
            )
            raw = (res.choices[0].message.content or "").strip()
            lines = [ln.strip().strip('"\'.:-•*') for ln in raw.splitlines() if ln.strip()]
            title = lines[-1] if lines else ""
            if title and 2 <= len(title) <= 35 and "genel sohbet" not in title.lower():
                return title[0].upper() + title[1:]
        except Exception:
            continue
    return smart_fallback_title(first_message)

def clean_bot_markdown(text: str) -> str:
    cleaned = re.sub(r"(?m)^\s*([-*_]){3,}\s*$", "", text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()

def scroll_to_bottom(trigger_key: str):
    unique_id = f"{trigger_key}_{uuid.uuid4().hex[:8]}"
    components.html(
        f"""
        <script>
            // Tetikleyici: {unique_id}
            (function() {{
                const doc = window.parent.document;

                function scrollToAbsoluteBottom() {{
                    const containers = [
                        doc.querySelector('[data-testid="stMain"]'),
                        doc.querySelector('section.main'),
                        doc.querySelector('[data-testid="stAppViewContainer"]'),
                        doc.documentElement,
                        doc.body
                    ];
                    containers.forEach(el => {{
                        if (el) {{
                            el.scrollTop = el.scrollHeight + 2000;
                        }}
                    }});
                    window.parent.scrollTo(0, doc.body.scrollHeight + 2000);
                }}

                scrollToAbsoluteBottom();
                setTimeout(scrollToAbsoluteBottom, 50);
                setTimeout(scrollToAbsoluteBottom, 150);
                setTimeout(scrollToAbsoluteBottom, 350);

                const mainArea = doc.querySelector('[data-testid="stMain"]') || doc.body;
                if (mainArea && !mainArea.dataset.bottomObserverBound) {{
                    mainArea.dataset.bottomObserverBound = "true";
                    const observer = new MutationObserver(() => {{
                        scrollToAbsoluteBottom();
                    }});
                    observer.observe(mainArea, {{ childList: true, subtree: true }});
                }}
            }})();
        </script>
        """,
        height=0,
    )

if "chats" not in st.session_state:
    first_id = str(uuid.uuid4())
    st.session_state.chats = {
        first_id: {"title": "Yeni Sohbet", "character": "Asistan404", "messages": []}
    }
    st.session_state.current_chat_id = first_id

def create_new_chat():
    new_id = str(uuid.uuid4())
    current_char = st.session_state.get("char_selector", "Asistan404")
    st.session_state.chats[new_id] = {
        "title": "Yeni Sohbet",
        "character": current_char,
        "messages": [],
    }
    st.session_state.current_chat_id = new_id

current_chat = st.session_state.chats[st.session_state.current_chat_id]

with st.sidebar:
    st.header("Botçuk101 Seç")
    char_list = list(CHARACTERS.keys())
    default_idx = char_list.index(current_chat["character"]) if current_chat["character"] in char_list else 0

    selected_character = st.selectbox("Kiminle sohbet etmek istiyorsun?", char_list, index=default_idx, key="char_selector")
    current_chat["character"] = selected_character

    st.markdown(f'<div class="active-mode-bordo">Aktif Mod: {html.escape(selected_character)}</div>', unsafe_allow_html=True)
    st.divider()

    for cid in reversed(list(st.session_state.chats.keys())):
        chat_item = st.session_state.chats[cid]
        if len(chat_item["messages"]) > 0 or cid == st.session_state.current_chat_id:
            is_active = (cid == st.session_state.current_chat_id)
            label = f"**{chat_item['title']}**" if is_active else chat_item["title"]
            if st.button(label, key=f"chat_{cid}", use_container_width=True):
                st.session_state.current_chat_id = cid
                st.rerun()

    # Sol altta sabit Bordo "Sohbet" butonu
    if st.button("Sohbet", key="new_chat_btn"):
        create_new_chat()
        st.rerun()

# "Sohbet" butonunun hemen sağında paralel duran 2 kare renk kutucuğu ve sıfırlama butonu (↺)
ver = st.session_state.picker_version
c1, c2, c3 = st.columns(3)
with c1:
    picked_sidebar = st.color_picker("Panel", value=st.session_state.custom_sidebar_bg, key=f"sidebar_picker_{ver}")
with c2:
    picked_chat = st.color_picker("Sohbet", value=st.session_state.custom_chat_color, key=f"chat_picker_{ver}")
with c3:
    st.button("↺", key="reset_colors_btn", on_click=reset_to_original_colors)

if picked_sidebar != st.session_state.custom_sidebar_bg or picked_chat != st.session_state.custom_chat_color:
    st.session_state.custom_sidebar_bg = picked_sidebar
    st.session_state.custom_chat_color = picked_chat
    st.rerun()

st.title("🤖 Botçuk101")
st.write(f"Şu an **{selected_character}** ile konuşuyorsun. Aşağıdan mesajını gönderebilirsin!")

api_key = os.getenv("GROQ_API_KEY", "").strip()
if not api_key:
    st.error("⚠️ API anahtarı bulunamadı! Lütfen `.env` dosyanıza geçerli bir `GROQ_API_KEY` ekleyin.")
    st.stop()

client = Groq(api_key=api_key)

for msg in current_chat["messages"]:
    if msg["role"] == "user":
        safe_text = html.escape(msg["content"]).replace("\n", "<br>")
        st.markdown(
            f"""
            <div class="chat-row-user">
                <div class="chat-meta-user">{msg["time"]}</div>
                <div class="chat-bubble-user">{safe_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="chat-meta-bot">🤖 {html.escape(selected_character)} <span class="bot-time">• {msg["time"]}</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown(clean_bot_markdown(msg["content"]))

if prompt := st.chat_input("Mesajınızı yazın..."):
    now_str = datetime.now().strftime("%H:%M")
    is_first_message = (len(current_chat["messages"]) == 0)

    current_chat["messages"].append({"role": "user", "content": prompt, "time": now_str})

    safe_prompt = html.escape(prompt).replace("\n", "<br>")
    st.markdown(
        f"""
        <div class="chat-row-user">
            <div class="chat-meta-user">{now_str}</div>
            <div class="chat-bubble-user">{safe_prompt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    scroll_to_bottom(f"user_{len(current_chat['messages'])}")

    with st.spinner("Yazıyor..."):
        try:
            if is_first_message:
                current_chat["title"] = generate_smart_title(client, prompt)

            api_messages = [{"role": "system", "content": CHARACTERS[selected_character]}]
            for m in current_chat["messages"]:
                api_messages.append({"role": m["role"], "content": m["content"]})

            completion = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=api_messages,
                temperature=0.7,
            )
            reply = clean_bot_markdown(completion.choices[0].message.content or "")
            reply_time = datetime.now().strftime("%H:%M")

            current_chat["messages"].append({"role": "assistant", "content": reply, "time": reply_time})
            st.rerun()
        except Exception as e:
            st.error(f"Bir hata oluştu: {e}")

st.markdown('<div id="chat-bottom-anchor" style="height: 1px;"></div>', unsafe_allow_html=True)

if len(current_chat["messages"]) > 0:
    scroll_to_bottom(f"total_{len(current_chat['messages'])}")
