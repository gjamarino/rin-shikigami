import os
import time
import re
import json
import glob
import base64
import urllib.parse
import urllib.request
import pandas as pd
import streamlit as st
from pypdf import PdfReader
from google import genai
from google.genai import types

# =====================================================================
# 1. CHAVES DE API (GOOGLE AI STUDIO + FALLBACK OPCIONAL)
# =====================================================================
API_KEY = os.getenv("GEMINI_API_KEY") or "AQ.Ab8RN6JRKmFvk6OaUleV-S6GfqurC9HeX6wDsac3LFw-Wstyew"
GROQ_API_KEY = os.getenv("GROQ_API_KEY") or ""  # Opcional: preencha se quiser fallback via Groq

# =====================================================================
# 2. CONFIGURAÇÃO VISUAL & DESIGN (TEMA DARK SHINOBI UNIFICADO)
# =====================================================================
st.set_page_config(
    page_title="Arquivo Shinobi • Rin (Nível 5)",
    page_icon="🌀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

def html_limpo(texto_html):
    return "\n".join(linha.strip() for linha in texto_html.strip().splitlines())

@st.cache_data(show_spinner=False, ttl=86400)
def resolver_url_gif(url):
    if not url:
        return ""
    u = url.strip()
    if (
        u.lower().endswith((".gif", ".png", ".jpg", ".jpeg", ".webp"))
        or "media.giphy.com" in u
        or "media4.giphy.com" in u
        or "media.tenor.com" in u
        or "media1.tenor.com" in u
        or "media.klipy.com" in u
        or "static.klipy.com" in u
    ):
        return u

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7"
    }

    if "tenor.com/view/" in u:
        try:
            oembed_url = "https://tenor.com/oembed?url=" + urllib.parse.quote(u, safe="")
            req = urllib.request.Request(oembed_url, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                if data.get("url"):
                    return data["url"]
        except Exception:
            pass
        try:
            req = urllib.request.Request(u, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            m = re.search(r'https://media1?\.tenor\.com/[^"\'\\\s]+\.gif', html)
            if m:
                return m.group(0)
        except Exception:
            pass

    if "klipy.com/" in u:
        try:
            req = urllib.request.Request(u, headers=headers)
            with urllib.request.urlopen(req, timeout=6) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            gifs = re.findall(r'https://[^"\'\\\s]+\.(?:gif|webp)(?:\?[^"\'\\\s]*)?', html, re.IGNORECASE)
            for g in gifs:
                if ("klipy" in g or "media" in g) and "logo" not in g and "icon" not in g and "avatar" not in g:
                    return g
            m = re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
            if m:
                return m.group(1)
        except Exception:
            pass

    return u

st.markdown(html_limpo("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

.stApp, [data-testid="stHeader"], [data-testid="stAppViewContainer"] {
    background: radial-gradient(circle at top right, #241119 0%, #0E0D11 48%, #09080B 100%) !important;
    color: #F3EFEA !important;
    font-family: 'Plus Jakarta Sans', sans-serif;
}

h1, h2, h3, h4 {
    font-family: 'Cinzel', serif !important;
    letter-spacing: 0.4px;
    color: #F8F4F0 !important;
}

.stButton > button,
button[data-testid="stBaseButton-secondary"],
button[data-testid="baseButton-secondary"],
button[kind="secondary"] {
    background: linear-gradient(135deg, #E63946 0%, #B81D28 100%) !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    font-size: 12.5px !important;
    padding: 6px 8px !important;
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.35) !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover,
button[data-testid="stBaseButton-secondary"]:hover {
    background: linear-gradient(135deg, #FF4D5A 0%, #D62839 100%) !important;
    transform: translateY(-1px);
    box-shadow: 0 5px 15px rgba(230, 57, 70, 0.45) !important;
}

[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stChatInput"],
[data-testid="stChatInput"] > div,
[data-testid="stChatInputContainer"] {
    background: #141219 !important;
    background-color: #141219 !important;
    border-color: rgba(230, 57, 70, 0.45) !important;
    box-shadow: none !important;
}
[data-testid="stChatInput"] textarea {
    background-color: #1A1721 !important;
    color: #F3EFEA !important;
    -webkit-text-fill-color: #F3EFEA !important;
    border-radius: 10px !important;
}
[data-testid="stChatInput"] button {
    background-color: #E63946 !important;
    color: #FFFFFF !important;
    border-radius: 8px !important;
}

textarea, input,
[data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="base-input"],
[data-baseweb="select"] > div,
[data-testid="stFileUploader"] section {
    background-color: #18161E !important;
    color: #F3EFEA !important;
    border-color: rgba(230, 57, 70, 0.35) !important;
    -webkit-text-fill-color: #F3EFEA !important;
}
[data-testid="stExpander"] {
    background-color: #16141C !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    border-radius: 12px !important;
}
label, .stTextArea label, .stTextInput label, .stNumberInput label, .stRadio label, .stSelectbox label {
    color: #DED6DE !important;
    font-weight: 600 !important;
}

.rin-banner {
    background: linear-gradient(135deg, rgba(230, 57, 70, 0.22) 0%, rgba(22, 19, 27, 0.96) 60%, rgba(224, 169, 109, 0.16) 100%);
    border: 1px solid rgba(230, 57, 70, 0.42);
    border-radius: 18px;
    padding: 20px 26px;
    margin-bottom: 18px;
    box-shadow: 0 10px 34px rgba(0, 0, 0, 0.5);
}
.rin-banner-title {
    font-family: 'Cinzel', serif;
    font-size: 26px;
    font-weight: 700;
    color: #FF5964;
    margin: 0;
}
.rin-banner-sub {
    color: #CFC7CF;
    font-size: 14px;
    margin-top: 4px;
}
.rin-badge {
    display: inline-block;
    background: rgba(230, 57, 70, 0.18);
    border: 1px solid rgba(230, 57, 70, 0.45);
    color: #FF949B;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
    margin-right: 6px;
    margin-top: 8px;
}
.rin-badge-gold {
    background: rgba(224, 169, 109, 0.16);
    border: 1px solid rgba(224, 169, 109, 0.48);
    color: #F5CFA0;
}

.stat-card {
    background: rgba(24, 22, 30, 0.94);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-top: 3px solid #E63946;
    border-radius: 14px;
    padding: 15px 16px;
    text-align: center;
    box-shadow: 0 6px 22px rgba(0,0,0,0.38);
    margin-bottom: 8px;
}
.stat-card-gold { border-top: 3px solid #E0A96D; }
.stat-card-blue { border-top: 3px solid #4CC9F0; }
.stat-card-purple { border-top: 3px solid #C77DFF; }

.stat-label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.9px;
    color: #B4ABB4;
    font-weight: 700;
}
.stat-value {
    font-size: 27px;
    font-weight: 700;
    color: #FFFFFF;
    margin: 4px 0;
}
.stat-sub {
    font-size: 12px;
    color: #A298A2;
}

.info-card {
    background: rgba(22, 20, 28, 0.95);
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-left: 4px solid #E63946;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 14px;
    line-height: 1.65;
    color: #EFEAE4;
    font-size: 14.5px;
}
.info-card-gold { border-left: 4px solid #E0A96D; }
.info-card-purple { border-left: 4px solid #B5179E; }
.info-card-locked {
    border-left: 4px solid #6C6470;
    background: rgba(18, 16, 22, 0.88);
    color: #B5ACB5;
}

.discord-card {
    background: #18171D;
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-left: 4px solid #E63946;
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 12px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
}
.discord-card-gold { border-left: 4px solid #E0A96D; }
.discord-card-purple { border-left: 4px solid #C77DFF; }
.discord-card-future {
    border-left: 4px solid #7A727E;
    opacity: 0.92;
}
.discord-title {
    font-family: 'Cinzel', serif;
    font-size: 18.5px;
    font-weight: 700;
    color: #FF6B74;
    margin-bottom: 10px;
}
.discord-meta {
    font-size: 13.5px;
    color: #CFC9D1;
    line-height: 1.6;
    margin-bottom: 10px;
}
.discord-desc {
    font-size: 14px;
    color: #F2EFE9;
    line-height: 1.6;
    background: rgba(255, 255, 255, 0.04);
    padding: 12px 14px;
    border-radius: 10px;
}

.mini-chat-header {
    background: linear-gradient(90deg, rgba(230, 57, 70, 0.16), rgba(24, 22, 30, 0.92));
    border: 1px solid rgba(230, 57, 70, 0.32);
    border-radius: 12px;
    padding: 12px 16px;
    margin-top: 24px;
    margin-bottom: 10px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: rgba(20, 18, 24, 0.9);
    padding: 6px;
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.08);
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 8px 14px;
    color: #C2BAC2;
    font-weight: 600;
}
.stTabs [aria-selected="true"] {
    background-color: #E63946 !important;
    color: #FFFFFF !important;
}
</style>
"""), unsafe_allow_html=True)

# =====================================================================
# 3. SEUS GIFS ESCOLHIDOS (TENOR, KLIPY E GIPHY)
# =====================================================================
GIFS_PRESETS = {
    "Shisui • Resistência Aprimorada": "https://tenor.com/view/naruto-anime-uchiha-shisui-shisui-evade-gif-17599520",
    "Bunshin no Jutsu • Técnica de Clonagem": "https://tenor.com/view/bunshin-no-jutsu-gif-21502350",
    "Konan & Nagato • Etiqueta de Rastreamento": "https://tenor.com/view/konan-nagato-yahiko-pain-paper-gif-26780671",
    "Kakashi • Substituição": "https://tenor.com/view/substituir-kakashi-hatake-naruto-cl%C3%A1ssico-gif-18550808",
    "Konan & Tobi • Paper Trap": "https://tenor.com/view/konan-tobi-naruto-akatsuki-jutsu-gif-14294246",
    "Konan • Shuriken de Papel": "https://tenor.com/view/paper-shuriken-konan-akatsuki-members-gif-25022274",
    "Wind Release: Gale Palm": "https://klipy.com/gifs/naruto-orochimaru-15",
    "Lightning Release: Chakra Bolt": "https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNnJ5MDBsM2Y5YTY0ejltYjAwbnN5ZTJhMjhwYWxrYnB2amp3dTRzbCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/VGVs6DkPfIYPUtQrb2/giphy.gif",
    "Wind Release: Great Breaker": "https://klipy.com/gifs/wind-windy-21",
    "Body Flicker (Cintilação do Corpo)": "https://klipy.com/gifs/running-hiatus",
    "Origami Servitor (Spy Hamster)": "https://klipy.com/gifs/spy-hamster"
}

pasta_atual = os.path.dirname(os.path.abspath(__file__))
pasta_imagens = os.path.join(pasta_atual, "imagens_rin")
os.makedirs(pasta_imagens, exist_ok=True)

caminho_ficha = os.path.join(pasta_atual, "ficha_rin.json")
caminho_lore = os.path.join(pasta_atual, "lore_rin.txt")

def salvar_imagem_upload(uploaded_file, prefixo):
    if uploaded_file is None:
        return ""
    ext = os.path.splitext(uploaded_file.name)[1] or ".png"
    nome_seguro = f"{prefixo}_{abs(hash(uploaded_file.name))}{ext}"
    destino = os.path.join(pasta_imagens, nome_seguro)
    with open(destino, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return destino

def obter_src_imagem(caminho_ou_url):
    if not caminho_ou_url:
        return ""
    valor = caminho_ou_url.strip()
    if valor.startswith("http://") or valor.startswith("https://"):
        return resolver_url_gif(valor)
    if valor.startswith("data:"):
        return valor
    if os.path.exists(valor):
        ext = os.path.splitext(valor)[1].lower().replace(".", "")
        if ext == "jpg":
            ext = "jpeg"
        with open(valor, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("utf-8")
        return f"data:image/{ext or 'png'};base64,{b64}"
    return ""

def render_seletor_midia(chave_prefixo, rotulo_botao, callback_salvar):
    titulo_exp = "🎬 Trocar GIF/Imagem — " + rotulo_botao[:28]
    with st.expander(titulo_exp):
        up_m = st.file_uploader("Enviar print/imagem/GIF do PC:", type=["png", "jpg", "jpeg", "gif", "webp"], key=f"up_{chave_prefixo}")
        pre_m = st.selectbox(
            "Ou escolher dos seus GIFs:",
            ["-- Manter atual --"] + list(GIFS_PRESETS.keys()),
            key=f"pre_{chave_prefixo}"
        )
        url_m = st.text_input("Ou cole o link direto da imagem (.gif/.png):", value="", key=f"url_{chave_prefixo}")
        if st.button("Salvar Imagem", key=f"sv_{chave_prefixo}"):
            escolhida = None
            if up_m is not None:
                escolhida = salvar_imagem_upload(up_m, chave_prefixo)
            elif url_m.strip():
                escolhida = url_m.strip()
            elif pre_m != "-- Manter atual --":
                escolhida = GIFS_PRESETS[pre_m]
            if escolhida is not None:
                callback_salvar(escolhida)
                salvar_ficha(ficha)
                st.rerun()

FICHA_PADRAO = {
    "versao_jutsus": "v6_plano_torre_danca_c",
    "versao_secoes": "v6_plano_torre_danca_c",
    "nivel": 5,
    "vida_atual": 57,
    "vida_max": 57,
    "chakra_atual": 47,
    "chakra_max": 47,
    "brave_orders_atual": 4,
    "brave_orders_max": 4,
    "insight_points_atual": 5,
    "insight_points_max": 5,
    "ca": 15,
    "iniciativa": "+5",
    "deslocamento": "30 pés (9m)",
    "bonus_proficiencia": "+3",
    "cd_ninjutsu": 15,
    "ataque_ninjutsu": "+7",
    "cd_genjutsu": 13,
    "ataque_genjutsu": "+5",
    "ryo": 997,
    "atributos": {
        "Inteligência": 16,
        "Destreza": 14,
        "Carisma": 14,
        "Força": 13,
        "Sabedoria": 12,
        "Constituição": 12
    },
    "sentidos_pericias": (
        "• Sentidos Passivos: Investigação 17 | Furtividade 16 | Percepção 15 | Intuição 15\n"
        "• Especialização (Dobro de Proficiência): Intimidação (usa Inteligência no lugar de Carisma) e Intuição\n"
        "• Principais Bônus de Dado: Investigação (+6) | Acrobacia (+5) | Furtividade (+5) | Prestidigitação (+5) | Atuação (+5) | Percepção (+4)\n"
        "• Outras Proficiências: Ninshou, Ilusões, Arma Gancho (Hook Weapon), Kit de Armeiro e Kit de Demolições"
    ),
    "classe_cards": [
        {
            "Categoria": "CLASSE • NÍVEL 5",
            "Titulo": "INTELLIGENCE OPERATIVE (CALCULATED STRATEGIST)",
            "ImgUrl": "https://tenor.com/view/naruto-anime-uchiha-shisui-shisui-evade-gif-17599520",
            "Resumo": "• Ler o Inimigo (Nv 1): Usa Inteligência no lugar de Destreza para Iniciativa (+5) e pode analisar oponentes com Investigação.\n• Explorar Fraqueza (Nv 1 — Ação Bônus, 18m, 1 min): Golpes Inteligentes usam Inteligência no ataque e dano contra alvo analisado (armas Leves, Versáteis, Arremesso ou Retorno); Analisar (Livre 1x/turno) faz teste de Investigação vs CD (8 + Nível do alvo) para descobrir característica e como anulá-la.\n• Timing Estratégico (Nv 1): Possui 4 Ordens de Bravura (Brave Orders) para ativar ou aprimorar Planos táticos."
        },
        {
            "Categoria": "SUBCLASSE • NÍVEL 3",
            "Titulo": "INTERROGATIONIST",
            "ImgUrl": "https://klipy.com/gifs/naruto-orochimaru-15",
            "Resumo": "• Mestria Mental & Intimidação Intelectual (Nv 3): Dobro de proficiência em Intimidação e Intuição; usa Inteligência no lugar de Carisma para intimidar pela lógica fria.\n• Quebrar o Espírito / Break the Spirit (Nv 3): Ao causar dano, pode gastar 1 Ponto de Astúcia para exigir Teste de Carisma (CD 15) do alvo; se falhar, fica ABALADO até o fim do próximo turno da Rin (Desvantagem em ataques/testes + sem dados de bônus)."
        }
    ],
    "cla_cards": [
        {
            "Categoria": "CLÃ SHIKIGAMI & ANTECEDENTE GENIUS",
            "Titulo": "PAPERCRAFT, FOLDED CRANE & PAPER EXPERT",
            "ImgUrl": "https://tenor.com/view/konan-nagato-yahiko-pain-paper-gif-26780671",
            "Resumo": "• Folded Crane: Conhece +1 Jutsu Rank D adicional do clã sem gastar espaço.\n• Papercraft (Nv 1): Cria 2 ferramentas ninja de papel grátis em descanso curto ou longo (24h, sem peso) e fabrica com metade do preço em Ryō: Etiqueta de Invasão, Bomba de Papel, Esfera Explosiva, Etiqueta Flash e Etiqueta de Gás Venenoso.\n• Paper Expert (Nv 3): A CD das suas Etiquetas e Bombas de papel passa a ser igual à CD de Ninjutsu (15)."
        },
        {
            "Categoria": "TALENTOS ATIVOS (NÍVEL 5)",
            "Titulo": "KIRIGAMI, COMBAT SEAL WEAVER, EMPOWERED NINJUTSU & DURABLE",
            "ImgUrl": "https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNnJ5MDBsM2Y5YTY0ejltYjAwbnN5ZTJhMjhwYWxrYnB2amp3dTRzbCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/VGVs6DkPfIYPUtQrb2/giphy.gif",
            "Resumo": "• Kirigami: Etiquetas/Bombas ganham +1 na CD (vai para 16) e +1 dado de dano extra; cria +3 itens extras (Bônus de Proficiência) em descanso longo.\n• Combat Seal Weaver (Nv 4+): Se o inimigo falhar por 5+ contra seu Ninjutsu/Genjutsu, soma dano extra fixo (Rank D: +5 | Rank C: +10) e falha automaticamente no 1º teste para sair de condições.\n• Empowered Ninjutsu: Sobrecarga (10 Chakra: 1 ou 2 nos dados viram 3 no ataque, ou reações do alvo custam o dobro / 10 Chakra em teste de resistência), Dano Implacável e Foco Inquebrável.\n• Resistente / Durable: +1 Constituição, 5 falhas de morte, cura 1 Dado de Vida + Const ao usar Esquiva e 20 natural na morte recupera 5 HP."
        }
    ],
    "bloqueios_futuros": (
        "🔒 PROGRESSÃO FUTURA (BLOQUEADO NO NÍVEL 5 — APENAS CONSULTA):\n"
        "• Nível 7 (Classe): Analisar Aliado (Ação Bônus para aliado ignorar penalidades em uma estatística).\n"
        "• Nível 7 (Clã - Paper Expert Infusão): Gastar 5 Chakra para dar +2 dados de dano, +2 CD ou +10 pés de raio em Etiquetas/Bombas.\n"
        "• Nível 7 (Clã - Paper Reservoir): Reduz o custo de Chakra de jutsus com selo CS em -1 (Nv 11: -2 | Nv 15: -3).\n"
        "• Nível 8+ (Talento Origami): +1 Inteligência/Destreza, gastar 5 Chakra para aplicar efeito de Paper Expert em Hijutsu e +2 itens no Papercraft.\n"
        "• Nível 11+ (Divine Shikigami): Gastar Etiqueta/Bomba ao lançar Hijutsu para adicionar explosão de fogo, cegueira ou veneno em área.\n"
        "• Nível 12+ (Talento Folding Petals): Aumentar margem de crítico em 1d4 ou reduzir teste inimigo em 1d4."
    ),
    "jutsus": [
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "SHURIKEN DE PAPEL",
            "Classificacao": "Hijutsu",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "18 metros",
            "Duracao": "Instantânea",
            "Componentes": "CS",
            "Custo": "4 Chakra",
            "Palavras": "Hijutsu, Ninjutsu",
            "ImgUrl": "https://tenor.com/view/paper-shuriken-konan-akatsuki-members-gif-25022274",
            "Descricao": "Você cria 3 shurikens afiadas como navalhas a partir de papel e as guia com seu chakra. Faça um ataque à distância de ninjutsu (+7) para cada shuriken que criar, contra um ou vários alvos. Se acertar, você causa 1d4+1 de dano cortante. O dano deste Jutsu ignora a RD não adquirida por Jutsus. Uma criatura ganha 1 nível de Sangramento para cada shuriken que lhe causar dano. Enquanto estiver sob o efeito de Dança dos Shikigami, você pode optar por conjurar este jutsu como uma ação bônus.",
            "Superior": "Para cada nível que você conjurar este jutsu acima do Nível D, aumente o custo em 3 e crie dois shurikens adicionais."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "SUBSTITUIÇÃO",
            "Classificacao": "Ninjutsu",
            "Rank": "Rank D",
            "Tempo": "1 Reação (ao sofrer dano)",
            "Alcance": "Pessoal",
            "Duracao": "Instantânea",
            "Componentes": "HS, M",
            "Custo": "5 Chakra",
            "Palavras": "Ninjutsu",
            "ImgUrl": "https://tenor.com/view/substituir-kakashi-hatake-naruto-cl%C3%A1ssico-gif-18550808",
            "Descricao": "Você se substitui rapidamente por um objeto, permitindo uma fuga mais rápida com menor margem de erro. Quando você sofrer dano, você pode aumentar sua CA em +3 (vai para CA 18) até o início do seu próximo turno. Se esse bônus fizer com que o ataque que o ativou erre, você pode se mover até metade do seu deslocamento para longe. Se você ativar este jutsu como resultado de um Teste de Resistência, você ainda deve fazer o Teste de Resistência mesmo que seu movimento o leve para fora do alcance.",
            "Superior": "Não possui escalonamento por rank."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "PAPER TRAP",
            "Classificacao": "Hijutsu",
            "Rank": "Rank D",
            "Tempo": "10 Minutos (preparo) / 1 Reação (ativar)",
            "Alcance": "Pessoal (raio de 9 metros)",
            "Duracao": "Até ser Acionado ou Dissipado",
            "Componentes": "CS",
            "Custo": "0 p/ criar • 5 Chakra p/ ativar",
            "Palavras": "Hijutsu, Ninjutsu",
            "ImgUrl": "https://tenor.com/view/konan-tobi-naruto-akatsuki-jutsu-gif-14294246",
            "Descricao": "Você pega um selo de chakra e o infunde com seu chakra, tornando-o muito semelhante a uma etiqueta de arrombamento. Cada vez que você conjura este jutsu, você cria 2 dessas etiquetas. Essas etiquetas devem ser preparadas e colocadas em uma superfície sólida (10 min cada) e só podem ser ativadas como uma Reação. Você não gasta chakra para criar, mas deve gastar 5 de chakra para cada armadilha ativada. Todas as criaturas a até 9 metros da armadilha detonada fazem Teste de Destreza (CD 15): em caso de falha, sofrem 4d6 de dano de fogo e recebem penalidade acumulativa de -2 em testes subsequentes contra outras Armadilhas de Papel (uma criatura pode ser afetada por até 10 Armadilhas ao mesmo tempo).",
            "Superior": "Até 10 Armadilhas de Papel podem afetar o mesmo alvo simultaneamente."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "ETIQUETA DE RASTREAMENTO",
            "Classificacao": "Hijutsu",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "Toque",
            "Duracao": "24 Horas",
            "Componentes": "CS",
            "Custo": "4 Chakra",
            "Palavras": "Hijutsu, Ninjutsu, Sensorial",
            "ImgUrl": "https://tenor.com/view/konan-nagato-yahiko-pain-paper-gif-26780671",
            "Descricao": "Você anexa uma etiqueta de papel com sua assinatura de chakra a um alvo, que muda de cor para se misturar com seus clones ou pele. Você pode detectar a localização geral desta etiqueta a até 1,6 km de distância. Quando estiver a 150 metros de distância, você pode detectar sua localização exata.",
            "Superior": "Não possui escalonamento por rank."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "TÉCNICA DE CLONAGEM",
            "Classificacao": "Genjutsu",
            "Rank": "Rank E",
            "Tempo": "1 Ação",
            "Alcance": "Próprio",
            "Duracao": "Concentração, até 1 minuto",
            "Componentes": "HS",
            "Custo": "2 Chakra",
            "Palavras": "Genjutsu, Visual",
            "ImgUrl": "https://tenor.com/view/bunshin-no-jutsu-gif-21502350",
            "Descricao": "Ao usar esta técnica, o usuário cria 2 duplicatas ilusórias de si mesmo ao seu lado (não podem se afastar mais de 1,5m). Após a ativação, como uma Reação, você faz com que uma criatura que o esteja atacando role 1d6 adicional, subtraindo o resultado do seu resultado de ataque total. Isso faz com que um de seus clones seja atingido, independentemente de o ataque errar ou acertar você. Após ambos os clones serem atingidos, o jutsu termina. Criaturas usando jutsus Sensoriais ou que vejam através de genjutsu não são afetadas.",
            "Superior": "Técnica básica de academia com baixíssimo custo (2 Chakra)."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "RESISTÊNCIA APRIMORADA",
            "Classificacao": "Ninjutsu",
            "Rank": "Rank E",
            "Tempo": "1 Reação (ao fazer Teste de Resistência)",
            "Alcance": "Pessoal",
            "Duracao": "Instantânea",
            "Componentes": "HS",
            "Custo": "2 Chakra",
            "Palavras": "Ninjutsu",
            "ImgUrl": "https://tenor.com/view/naruto-anime-uchiha-shisui-shisui-evade-gif-17599520",
            "Descricao": "Você concentra chakra por todo o seu corpo reforçando-o para ataques. Você recebe um bônus de +2 no seu Teste de Resistência.",
            "Superior": "Reação rápida e econômica para salvar testes críticos contra jutsus."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "BODY FLICKER (Cintilação do Corpo)",
            "Classificacao": "Ninjutsu / Movimento",
            "Rank": "Rank D",
            "Tempo": "1 Ação Bônus",
            "Alcance": "Pessoal (Self)",
            "Duracao": "Até o final do turno atual",
            "Componentes": "HS",
            "Custo": "3 Chakra",
            "Palavras": "Ninjutsu, Mobilidade",
            "ImgUrl": "https://klipy.com/gifs/running-hiatus",
            "Descricao": "Você canaliza chakra nas pernas para se mover em velocidade quase imperceptível. Seu deslocamento aumenta em +30 pés até o final do seu turno atual. Como consome apenas sua Ação Bônus, dá uma mobilidade absurda para entrar no alcance do Gale Palm, alinhar ataques ou recuar sem gastar a Ação principal.",
            "Superior": "Excelente para reposicionamento imediato."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "WIND RELEASE: GALE PALM (Palma de Vendaval)",
            "Classificacao": "Ninjutsu (Fūton)",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "Corpo a Corpo (5 pés)",
            "Duracao": "Instantânea",
            "Componentes": "HS",
            "Custo": "4 Chakra",
            "Palavras": "Ninjutsu, Vento (Fūton)",
            "ImgUrl": "https://klipy.com/gifs/naruto-orochimaru-15",
            "Descricao": "A Rin atinge o oponente ou o ar logo à frente dele com uma rajada concentrada e compressa de vento. Faz um Ataque de Ninjutsu Corpo a Corpo (+7) contra a Classe de Armadura (AC) do inimigo. Se acertar, causa 3d6 de dano de Vento. Efeito Bônus: Se acertar, o inimigo deve fazer um Teste de Resistência de Força (CD 15); se falhar, é empurrado 20 pés em linha reta para trás e fica Caído (Prone).",
            "Superior": "Pode ser usado em ranks maiores para aumentar o dano."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "WIND RELEASE: GREAT BREAKER (Grande Ruptura)",
            "Classificacao": "Ninjutsu (Fūton)",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "Cone de 15 pés partindo de você",
            "Duracao": "Instantânea",
            "Componentes": "HS",
            "Custo": "4 Chakra",
            "Palavras": "Ninjutsu, Vento (Fūton)",
            "ImgUrl": "https://klipy.com/gifs/wind-windy-21",
            "Descricao": "A Rin sopra uma rajada de vento forte que se espalha em formato de cone de 15 pés à sua frente. Todas as criaturas no cone devem fazer um Teste de Resistência de Força (CD 15). Inimigos que falharem são empurrados 15 pés em linha reta para longe de você. Além de afastar vários inimigos de uma vez só, essa rajada dissipa névoas, fumaças e dispersa projéteis leves (como senbons ou shurikens) que estiverem na trajetória.",
            "Superior": "Ótimo para controle de grupo e limpar projéteis leves."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "LIGHTNING RELEASE: CHAKRA BOLT",
            "Classificacao": "Ninjutsu (Raiton)",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "60 pés (Distância)",
            "Duracao": "Instantânea",
            "Componentes": "HS",
            "Custo": "4 Chakra",
            "Palavras": "Ninjutsu, Raio (Raiton)",
            "ImgUrl": "https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNnJ5MDBsM2Y5YTY0ejltYjAwbnN5ZTJhMjhwYWxrYnB2amp3dTRzbCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/VGVs6DkPfIYPUtQrb2/giphy.gif",
            "Descricao": "A Rin lança uma faísca ou dardo elétrico de alta velocidade contra um alvo à distância. Faça um Ataque de Ninjutsu à Distância (+7) contra a AC do alvo. Se acertar, causa 3d6 de dano de Raio. Golpe direto e limpo de longo alcance para finalizar inimigos em fuga ou pressionar alvos distantes sem se expor.",
            "Superior": "+3 Chakra por rank acima adiciona dados extras de dano Raiton."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "LIGHTNING RELEASE: LIGHTNING ARMOR (Armadura de Raio)",
            "Classificacao": "Ninjutsu (Raiton)",
            "Rank": "Rank D",
            "Tempo": "1 Ação Bônus",
            "Alcance": "Pessoal",
            "Duracao": "Concentração, até 1 minuto",
            "Componentes": "HS",
            "Custo": "4 Chakra",
            "Palavras": "Ninjutsu, Raio (Raiton), Defesa",
            "ImgUrl": "",
            "Descricao": "A Rin reveste seu corpo com uma camada visível de eletricidade constante. Bônus Defensivo: Ganhe +2 na sua Classe de Armadura (vai para CA 17) enquanto ativa. Contra-ataque Automático: Se um inimigo acertar ela com um ataque corpo a corpo, a eletricidade salta nele e causa automaticamente 1d6 de dano de Raio (sem rolar ataque).",
            "Superior": "Excelente defesa ativa de apenas 4 Chakra."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "LIGHTNING RELEASE: GUIDING BOLT",
            "Classificacao": "Ninjutsu (Raiton)",
            "Rank": "Rank D",
            "Tempo": "1 Ação",
            "Alcance": "Linha reta de 30 pés partindo dela",
            "Duracao": "Instantânea / 1 Rodada",
            "Componentes": "HS",
            "Custo": "5 Chakra",
            "Palavras": "Ninjutsu, Raio (Raiton)",
            "ImgUrl": "",
            "Descricao": "A Rin canaliza eletricidade e dispara uma linha de choque reta de 30 pés à sua frente. Todas as criaturas nessa linha precisam fazer um Teste de Resistência de Destreza (CD 15). Quem falhar toma 3d8 + 4 de dano de Raio (metade do dano se passar). Efeito Bônus: Alvos que falharem devem fazer um Teste de Resistência de Constituição (CD 15); se falharem, ficam sob a condição Shocked (Chocado) até o final do próximo turno deles (não podem usar Reações).",
            "Superior": "Tira as reações do inimigo (impedindo Substituição ou contra-ataques)."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "ORIGAMI SERVITOR",
            "Classificacao": "Hijutsu",
            "Rank": "Rank C",
            "Tempo": "1 Ação Principal",
            "Alcance": "500 pés",
            "Duracao": "1 Hora",
            "Componentes": "CS",
            "Custo": "7 Chakra",
            "Palavras": "Hijutsu, Ninjutsu, Sensorial",
            "ImgUrl": "https://klipy.com/gifs/spy-hamster",
            "Descricao": "Ela utiliza origami para criar um pequeno animal de papel, como um tsuru ou uma borboleta, enviando-o para explorar e recolher informações à distância. O origami tem um deslocamento de voo de 60 pés e um bônus de Furtividade igual à CD de Ninjutsu dela (+15). Durante a duração de 1 hora, ela pode gastar uma Ação para ver e ouvir através dele. Enquanto faz isso, o seu corpo físico fica incapacitado e alheio aos arredores (qualquer dano sofrido devolve-lhe imediatamente os sentidos).",
            "Superior": "+3 Chakra por rank acima aumenta o alcance em +250 pés e Furtividade em +2. Rank B: 8 horas | Rank A: 24 horas."
        },
        {
            "Status": "✅ Ativo (Nível 5)",
            "Nome": "DANÇA DOS SHIKIGAMI (ENXAME DE PAPEL)",
            "Classificacao": "Hijutsu",
            "Rank": "Rank C",
            "Tempo": "1 Ação",
            "Alcance": "18 metros",
            "Duracao": "Concentração, até 1 minuto",
            "Componentes": "CS",
            "Custo": "7 Chakra",
            "Palavras": "Hijutsu, Ninjutsu, Controle",
            "ImgUrl": "https://tenor.com/view/paper-shuriken-konan-akatsuki-members-gif-25022274",
            "Descricao": "A Rin libera um enxame denso de folhas de papel afiadas infundidas com chakra ao redor de um alvo ou área a até 18 metros. Ao conjurar e no início de cada turno do alvo envolvido, ele faz um Teste de Resistência de Destreza (CD 15): se falhar, sofre 3d6 de dano cortante e tem -1d4 em jogadas de ataque e percepção enquanto estiver no enxame (metade do dano e sem penalidade se passar). Aplica 1 nível de Sangramento em quem falhar por 5 ou mais.",
            "Superior": "+3 Chakra por rank acima aumenta o dano base em +1d6 e amplia o raio/alcance."
        }
    ],
    "armas": [
        {
            "Arma": "SAI (Arma Principal)",
            "Ataque": "1d20 + 6 para acertar",
            "Dano": "1d4 + 5 Perfuração",
            "Propriedades": "Usa Inteligência no ataque e dano contra alvo analisado (Golpe Inteligente)",
            "ImgUrl": "https://tenor.com/view/naruto-anime-uchiha-shisui-shisui-evade-gif-17599520"
        },
        {
            "Arma": "SHURIKEN DE PAPEL (Hijutsu)",
            "Ataque": "1d20 + 7 para acertar (x3)",
            "Dano": "1d4 + 1 Cortante por lâmina",
            "Propriedades": "4 Chakra; aplica Sangramento e ignora Redução de Dano",
            "ImgUrl": "https://tenor.com/view/paper-shuriken-konan-akatsuki-members-gif-25022274"
        },
        {
            "Arma": "KUNAI D8 & SHURIKEN NORMAIS",
            "Ataque": "1d20 + 5 para acertar",
            "Dano": "1d4 + 2 (ou 1d8 Kunai)",
            "Propriedades": "Leve, Arremesso rápido",
            "ImgUrl": "https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNnJ5MDBsM2Y5YTY0ejltYjAwbnN5ZTJhMjhwYWxrYnB2amp3dTRzbCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/VGVs6DkPfIYPUtQrb2/giphy.gif"
        },
        {
            "Arma": "ARMA GANCHO (Hook Weapon)",
            "Ataque": "Proficiência Ativa (+5)",
            "Dano": "Conforme tipo de gancho",
            "Propriedades": "Proficiência especial do Antecedente Genius",
            "ImgUrl": "https://klipy.com/gifs/naruto-orochimaru-15"
        }
    ],
    "inventario": [
        {"Item": "Pílula de Chakra (Tamanho Normal)", "Qtd": 2, "Categoria": "Consumível", "Notas": "Recupera 2d6 + 2 de Chakra em emergência"},
        {"Item": "Pílula de Sangue (Blood Pill)", "Qtd": 1, "Categoria": "Consumível", "Notas": "Recupera 2d6 + 5 de Vida"},
        {"Item": "Rações de Viagem & Cantil Térmico", "Qtd": 7, "Categoria": "Suprimentos", "Notas": "7 rações ninja + 1 cantil térmico"},
        {"Item": "A Carta de Tegaya (Ensanguentada)", "Qtd": 1, "Categoria": "Prova / Interrogatório", "Notas": "Escrita por mãe assassinada; alvo: 'Morte à F-'; destinatário: Takumi"},
        {"Item": "A Estatueta do Ídolo (Profanada)", "Qtd": 1, "Categoria": "Prova / Interrogatório", "Notas": "Homem-deus segurando criança com rosto raspado; coberta de sangue"},
        {"Item": "Pergaminho: Coordenada", "Qtd": 1, "Categoria": "Exame Chunin", "Notas": "Pergaminho obtido no Exame Chunin"},
        {"Item": "Pergaminhos Fake News", "Qtd": 2, "Categoria": "Enganação", "Notas": "Para blefes, trocas e manipulação"},
        {"Item": "Pergaminho Real + Pergaminho em Branco", "Qtd": 2, "Categoria": "Documentação", "Notas": "1 pergaminho oficial + 1 em branco para selos/jutsus"},
        {"Item": "Bingo Book", "Qtd": 1, "Categoria": "Inteligência", "Notas": "Passado por figura importante; registro de alvos procurados"},
        {"Item": "Etiquetas Ninja (Bomba x4, Rastreamento, Violação)", "Qtd": 6, "Categoria": "Ferramenta Papel", "Notas": "CD 16 (Kirigami + Paper Expert); cria 2 grátis por descanso"},
        {"Item": "Kits Táticos (Armas, Segurança, Envenenamento, Perícia Forense, Demolições)", "Qtd": 5, "Categoria": "Utilitários", "Notas": "Consertar armas, abrir fechaduras, venenos, perícia e explosivos"},
        {"Item": "Bússola", "Qtd": 1, "Categoria": "Navegação", "Notas": "Orientação em terreno"}
    ],
    "planos_cards": [
        {
            "Tipo": "Plano Tático • Combate (3 rodadas)",
            "Nome": "PLANO DO BISPO",
            "ImgUrl": "https://tenor.com/view/konan-tobi-naruto-akatsuki-jutsu-gif-14294246",
            "Descricao": "Alcance de 18m: Inimigos sofrem -1d4 nas jogadas de ataque contra seus aliados.",
            "Aprimoramento": "Gastando 1 Ordem de Bravura: Inimigos também ganham Desvantagem em todos os ataques."
        },
        {
            "Tipo": "Plano Tático • Combate (3 rodadas)",
            "Nome": "CONDITIONAL CONFLICTS (CONFLITOS CONDICIONAIS)",
            "ImgUrl": "https://klipy.com/gifs/wind-windy-21",
            "Descricao": "Alcance de 18m: Inimigos que atacarem ou conjurarem têm a CA reduzida em -2 acumulativo (até -5).",
            "Aprimoramento": "Gastando 1 Ordem de Bravura: Redução máxima de -5 na CA aplicada imediatamente!"
        },
        {
            "Tipo": "Plano Tático • Combate / Interrogatório (3 rodadas)",
            "Nome": "PLANO DA TORRE",
            "ImgUrl": "https://tenor.com/view/konan-nagato-yahiko-pain-paper-gif-26780671",
            "Descricao": "Alcance de 18m: Inimigos que tentarem recuar ou quebrar linha de visão/alcance sofrem -1d4 em testes de resistência ou ataques de oportunidade contra aliados próximos.",
            "Aprimoramento": "Gastando 1 Ordem de Bravura: Alvos que tentarem fugir ou romper a pressão ganham Desvantagem no próximo ataque ou teste de fuga até o início do próximo turno da Rin."
        }
    ],
    "feitos_cards": [
        {
            "Epoca": "Feito • Ninjutsu",
            "Titulo": "EMPOWERED NINJUTSU",
            "ImgUrl": "https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExNnJ5MDBsM2Y5YTY0ejltYjAwbnN5ZTJhMjhwYWxrYnB2amp3dTRzbCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/VGVs6DkPfIYPUtQrb2/giphy.gif",
            "Descricao": "Ela aprende a refinar o seu chakra para tornar os seus Ninjutsus extremamente opressivos e punitivos para os adversários.\n• Sobrecarga (Custo: 10 Chakra): Quando conjura um ninjutsu, ela pode investir 10 de chakra extra para aplicar um de dois efeitos devastadores:\n  - Se exigir ataque: Ao rolar o dano, todos os dados que caírem em 1 ou 2 passam automaticamente a ser 3 (garante um dano base muito mais alto e consistente).\n  - Se exigir teste de resistência (Save): Qualquer reação que o alvo tente usar contra o jutsu vai custar-lhe o dobro do chakra (ou 10 de chakra, caso a reação fosse gratuita). Exaure os recursos do inimigo rapidamente.\n• Dano Implacável: O dano dos ninjutsus dela não pode ser reduzido em mais de metade por outros jutsus, características ou habilidades (apenas imunidades/resistências naturais das criaturas se aplicam normalmente).\n• Foco Inquebrável: Ao fazer testes de Constituição (Controle de Chakra) para manter a concentração num jutsu, ela recebe um bônus igual ao Rank da técnica (+1 para D, +2 para C, +3 para B, +4 para A e +5 para S)."
        },
        {
            "Epoca": "Categoria: Critical • Pré-requisito: Nível 4+",
            "Titulo": "COMBAT SEAL WEAVER",
            "ImgUrl": "https://tenor.com/view/paper-shuriken-konan-akatsuki-members-gif-25022274",
            "Descricao": "Como Funciona: Os jutsus da Rin se tornam muito mais difíceis de evitar. Quando um inimigo falha por 5 ou mais no Teste de Resistência (Saving Throw) contra um Ninjutsu ou Genjutsu seu, ela ganha os seguintes bônus:\n• Dano Extra por Crítico de Teste: Se o jutsu causaria dano, soma um bônus fixo de dano baseado no Rank do jutsu! (D-Rank: +5 de Dano Extra | C-Rank: +10 de Dano Extra | B-Rank: +15 de Dano Extra | A-Rank: +25 de Dano Extra | S-Rank: +25 de Dano Extra).\n• Condições Mais Duradouras: Se o jutsu infligir uma condição (como Shocked ou Prone) e o inimigo falhar por 5 ou mais, a primeira vez que ele passar no teste para se livrar/remover essa condição, ele falha automaticamente e a condição NÃO é removida!"
        },
        {
            "Epoca": "Categoria: General / Antecedente",
            "Titulo": "DURABLE / HEROIC BLOODLINE",
            "ImgUrl": "https://tenor.com/view/naruto-anime-uchiha-shisui-shisui-evade-gif-17599520",
            "Descricao": "• Aumento de Atributo: +1 em Constituição (até ao máximo de 20).\n• Sobrevivência Extrema: Precisas de falhar 5 Death Saving Throws (Testes de Resistência contra a Morte) para morrer, em vez dos habituais 3.\n• Cura em Combate: Sempre que usares a ação de Esquiva (Dodge) em combate, podes gastar 1 Dado de Vida (Hit Die). Rolas o dado, somas o teu modificador de Constituição e recuperas esse valor em Pontos de Vida.\n• Recuperação Crítica: Se rolares um 20 natural num Death Saving Throw, em vez dos efeitos normais, recuperas uma quantidade de Pontos de Vida igual ao teu nível atual."
        }
    ]
}

def carregar_ficha():
    if os.path.exists(caminho_ficha):
        with open(caminho_ficha, "r", encoding="utf-8") as f:
            dados = json.load(f)
        if dados.get("versao_jutsus") != FICHA_PADRAO["versao_jutsus"]:
            dados["jutsus"] = FICHA_PADRAO["jutsus"]
            dados["versao_jutsus"] = FICHA_PADRAO["versao_jutsus"]
        if dados.get("versao_secoes") != FICHA_PADRAO["versao_secoes"]:
            for chave_nova in ["classe_cards", "cla_cards", "planos_cards", "feitos_cards"]:
                dados[chave_nova] = FICHA_PADRAO[chave_nova]
            dados["versao_secoes"] = FICHA_PADRAO["versao_secoes"]
        for k, v in FICHA_PADRAO.items():
            if k not in dados:
                dados[k] = v
        salvar_ficha(dados)
        return dados
    salvar_ficha(FICHA_PADRAO)
    return FICHA_PADRAO.copy()

def salvar_ficha(dados):
    with open(caminho_ficha, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

def carregar_lore():
    if os.path.exists(caminho_lore):
        with open(caminho_lore, "r", encoding="utf-8") as f:
            return f.read()
    return "Rin, Nível 5, Intelligence Operative / Interrogationist, Clã Shikigami."

def salvar_lore(texto):
    with open(caminho_lore, "w", encoding="utf-8") as f:
        f.write(texto)

@st.cache_resource(show_spinner="📖 Lendo os 4 livros de regras da RDM...")
def carregar_pdfs():
    texto_regras = ""
    arquivos_pdf = glob.glob(os.path.join(pasta_atual, "*.pdf"))
    for pdf in arquivos_pdf:
        nome = os.path.basename(pdf)
        reader = PdfReader(pdf)
        for i, page in enumerate(reader.pages):
            conteudo = page.extract_text() or ""
            texto_regras += f"\n--- {nome} (Pág {i+1}) ---\n{conteudo}"
    return texto_regras

ficha = carregar_ficha()
lore_atual = carregar_lore()
regras_rdm = carregar_pdfs()

class _RespostaTexto:
    def __init__(self, text):
        self.text = text

def _extrair_texto_interaction(interaction):
    if getattr(interaction, "output_text", None):
        return interaction.output_text.strip()
    outputs = getattr(interaction, "outputs", None) or []
    partes = [getattr(o, "text", "") for o in outputs if getattr(o, "text", None)]
    return "\n".join(partes).strip()

def _chamar_groq_fallback(prompt_text, system_instruction, temperature=0.3):
    if not GROQ_API_KEY:
        return ""
    from openai import OpenAI
    client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt_text},
        ],
    )
    return (resp.choices[0].message.content or "").strip()

def gerar_resposta_gemini(client, prompt_text, system_instruction, temperature=0.3):
    modelos = ["gemini-3.8-flash", "gemini-2.5-flash"]
    ultimo_erro = None

    for modelo in modelos:
        for tentativa in range(2):
            try:
                if hasattr(client, "interactions"):
                    inter = client.interactions.create(
                        model=modelo,
                        input=prompt_text,
                        system_instruction=system_instruction,
                        store=False,
                    )
                    texto = _extrair_texto_interaction(inter)
                    if texto:
                        return _RespostaTexto(texto)

                resp = client.models.generate_content(
                    model=modelo,
                    contents=prompt_text,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=temperature
                    )
                )
                return resp
            except Exception as e:
                ultimo_erro = e
                msg = str(e)
                if "503" in msg or "UNAVAILABLE" in msg or "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    time.sleep(1.5 * (tentativa + 1))
                    continue
                if "404" in msg or "NOT_FOUND" in msg:
                    break
                break

    if GROQ_API_KEY:
        try:
            texto_groq = _chamar_groq_fallback(prompt_text, system_instruction, temperature=temperature)
            if texto_groq:
                return _RespostaTexto(texto_groq)
        except Exception as e_groq:
            ultimo_erro = e_groq

    return _RespostaTexto(
        f"⚠️ Não foi possível obter resposta da IA agora ({ultimo_erro}). "
        "Verifique sua chave de API do Google AI Studio (`AIza...`) ou o pacote `pip install -U google-genai` e tente novamente."
    )

# =====================================================================
# 4. FUNÇÃO DO MINI-CHAT ESPECIALISTA PARA CADA ABA
# =====================================================================
def render_chat_especialista(chave_aba, titulo_chat, placeholder_texto, foco_instrucao):
    st.markdown(html_limpo(f"""
    <div class="mini-chat-header">
        <strong>💬 {titulo_chat}</strong><br>
        <span style="font-size:12.5px; color:#C7BFC7;">Tire dúvidas específicas desta aba direto com a IA (conectada à ficha Nível 5 e aos 4 livros de regras).</span>
    </div>
    """), unsafe_allow_html=True)

    hist_key = f"hist_{chave_aba}"
    if hist_key not in st.session_state:
        st.session_state[hist_key] = []

    for msg in st.session_state[hist_key]:
        avatar = "🌀" if msg["role"] == "assistant" else "🥷"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    col_inp, col_btn = st.columns([5, 1])
    pergunta = col_inp.text_input(
        "Sua dúvida:",
        key=f"inp_{chave_aba}",
        placeholder=placeholder_texto,
        label_visibility="collapsed"
    )
    enviar = col_btn.button("Perguntar", key=f"btn_{chave_aba}", use_container_width=True)

    if enviar and pergunta.strip():
        st.session_state[hist_key].append({"role": "user", "content": pergunta.strip()})
        with st.spinner("Consultando regras e ficha da Rin..."):
            client = genai.Client(api_key=API_KEY)
            contexto_ficha = json.dumps(ficha, ensure_ascii=False, indent=2)
            instrucao = f"""
            Você é o assistente especialista da personagem Rin (Nível 5, campanha RDM / Naruto 5e).
            FOCO DESTA ABA: {foco_instrucao}
            Responda de forma clara, didática, direta e em português.
            Rin tem 57 HP máx, 47 Chakra máx, CA 15, CD Ninjutsu 15 (+7 atk), CD Genjutsu 13 (+5 atk), CD Etiquetas 16.
            NUNCA sugira habilidades de níveis futuros (7, 8, 11, 12) como já disponíveis.

            FICHA DA RIN:
            {contexto_ficha}

            LORE E INVESTIGAÇÃO:
            {lore_atual}

            REGRAS DOS PDFs:
            {regras_rdm[:850000]}
            """
            resp = gerar_resposta_gemini(client, pergunta.strip(), instrucao, temperature=0.3)
            st.session_state[hist_key].append({"role": "assistant", "content": resp.text})
            st.rerun()

# =====================================================================
# 5. CABEÇALHO SUPERIOR (BANNER DA RIN)
# =====================================================================
st.markdown(html_limpo(f"""
<div class="rin-banner">
    <div class="rin-banner-title">🌀 RIN SHIKIGAMI — ARQUIVO SHINOBI & CENTRAL TÁTICA</div>
    <div class="rin-banner-sub">Intelligence Operative (Interrogationist) • Clã Shikigami • Uzushio / Konoha</div>
    <div>
        <span class="rin-badge">Nível {ficha['nivel']}</span>
        <span class="rin-badge">CA {ficha['ca']} • Iniciativa {ficha['iniciativa']}</span>
        <span class="rin-badge">Ninjutsu: CD {ficha['cd_ninjutsu']} ({ficha['ataque_ninjutsu']})</span>
        <span class="rin-badge">Genjutsu: CD {ficha['cd_genjutsu']} ({ficha['ataque_genjutsu']})</span>
        <span class="rin-badge rin-badge-gold">💰 {ficha['ryo']} Ryō</span>
    </div>
</div>
"""), unsafe_allow_html=True)

# =====================================================================
# 6. ABAS DO APLICATIVO
# =====================================================================
aba_geral, aba_chat, aba_jutsus, aba_classe, aba_bolsa, aba_planos, aba_feitos, aba_historia, aba_lore = st.tabs([
    "📊 Painel Geral",
    "🧠 Canal Tático (Geral)",
    "🌀 Jutsus",
    "🧬 Classe & Clã",
    "🗡️ Armas & Bolsa",
    "♟️ Planos",
    "🏆 Feitos",
    "📜 História da Campanha",
    "📖 Lore"
])

# ---------------------------------------------------------------------
# ABA 1: PAINEL GERAL
# ---------------------------------------------------------------------
with aba_geral:
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(html_limpo(f"""
        <div class="stat-card">
            <div class="stat-label">❤️ Pontos de Vida</div>
            <div class="stat-value">{ficha['vida_atual']} <span style="font-size:16px;color:#A298A2;">/ {ficha['vida_max']}</span></div>
            <div class="stat-sub">Descontar dano ou curar rápido:</div>
        </div>
        """), unsafe_allow_html=True)
        b1, b2, b3, b4 = st.columns(4)
        if b1.button("-5 HP", key="hp_m5"):
            ficha["vida_atual"] = max(0, ficha["vida_atual"] - 5); salvar_ficha(ficha); st.rerun()
        if b2.button("-1 HP", key="hp_m1"):
            ficha["vida_atual"] = max(0, ficha["vida_atual"] - 1); salvar_ficha(ficha); st.rerun()
        if b3.button("+1 HP", key="hp_p1"):
            ficha["vida_atual"] = min(ficha["vida_max"], ficha["vida_atual"] + 1); salvar_ficha(ficha); st.rerun()
        if b4.button("+5 HP", key="hp_p5"):
            ficha["vida_atual"] = min(ficha["vida_max"], ficha["vida_atual"] + 5); salvar_ficha(ficha); st.rerun()

    with col2:
        st.markdown(html_limpo(f"""
        <div class="stat-card stat-card-blue">
            <div class="stat-label">💠 Reserva de Chakra</div>
            <div class="stat-value">{ficha['chakra_atual']} <span style="font-size:16px;color:#A298A2;">/ {ficha['chakra_max']}</span></div>
            <div class="stat-sub">Gastar ou recuperar chakra rápido:</div>
        </div>
        """), unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        if c1.button("-5 CK", key="ck_m5"):
            ficha["chakra_atual"] = max(0, ficha["chakra_atual"] - 5); salvar_ficha(ficha); st.rerun()
        if c2.button("-1 CK", key="ck_m1"):
            ficha["chakra_atual"] = max(0, ficha["chakra_atual"] - 1); salvar_ficha(ficha); st.rerun()
        if c3.button("+1 CK", key="ck_p1"):
            ficha["chakra_atual"] = min(ficha["chakra_max"], ficha["chakra_atual"] + 1); salvar_ficha(ficha); st.rerun()
        if c4.button("+5 CK", key="ck_p5"):
            ficha["chakra_atual"] = min(ficha["chakra_max"], ficha["chakra_atual"] + 5); salvar_ficha(ficha); st.rerun()

    with col3:
        st.markdown(html_limpo(f"""
        <div class="stat-card stat-card-purple">
            <div class="stat-label">♟️ Ordens & Astúcia</div>
            <div class="stat-value">{ficha['brave_orders_atual']}/{ficha['brave_orders_max']} <span style="font-size:15px;color:#A298A2;">| {ficha['insight_points_atual']} Ast</span></div>
            <div class="stat-sub">Ordens (Planos) e Astúcia (Debuff):</div>
        </div>
        """), unsafe_allow_html=True)
        r1, r2, r3, r4 = st.columns(4)
        if r1.button("-1 Ord", key="bo_m1"):
            ficha["brave_orders_atual"] = max(0, ficha["brave_orders_atual"] - 1); salvar_ficha(ficha); st.rerun()
        if r2.button("+1 Ord", key="bo_p1"):
            ficha["brave_orders_atual"] = min(ficha["brave_orders_max"], ficha["brave_orders_atual"] + 1); salvar_ficha(ficha); st.rerun()
        if r3.button("-1 Ast", key="ip_m1"):
            ficha["insight_points_atual"] = max(0, ficha["insight_points_atual"] - 1); salvar_ficha(ficha); st.rerun()
        if r4.button("+1 Ast", key="ip_p1"):
            ficha["insight_points_atual"] = min(ficha["insight_points_max"], ficha["insight_points_atual"] + 1); salvar_ficha(ficha); st.rerun()

    with col4:
        st.markdown(html_limpo(f"""
        <div class="stat-card stat-card-gold">
            <div class="stat-label">🛡️ Defesa & Velocidade</div>
            <div class="stat-value">CA {ficha['ca']} <span style="font-size:16px;color:#F5CFA0;">({ficha['iniciativa']})</span></div>
            <div class="stat-sub">Desloc: {ficha['deslocamento']} • 💰 {ficha['ryo']} Ryō</div>
        </div>
        """), unsafe_allow_html=True)

    bar1, bar2 = st.columns(2)
    with bar1:
        st.caption(f"Integridade Física: {int((ficha['vida_atual']/max(1, ficha['vida_max']))*100)}%")
        st.progress(min(1.0, max(0.0, ficha["vida_atual"] / max(1, ficha["vida_max"]))))
    with bar2:
        st.caption(f"Reserva de Chakra: {int((ficha['chakra_atual']/max(1, ficha['chakra_max']))*100)}%")
        st.progress(min(1.0, max(0.0, ficha["chakra_atual"] / max(1, ficha["chakra_max"]))))

    st.subheader("⚡ Atributos Base (Nível 5)")
    cols_attr = st.columns(6)
    for idx, (nome_attr, val_attr) in enumerate(ficha["atributos"].items()):
        mod = (val_attr - 10) // 2
        sinal = "+" if mod >= 0 else ""
        with cols_attr[idx]:
            st.markdown(html_limpo(f"""
            <div class="stat-card" style="padding:12px 8px;">
                <div class="stat-label">{nome_attr}</div>
                <div class="stat-value" style="font-size:24px;">{val_attr}</div>
                <div class="stat-sub" style="color:#FF949B;font-weight:bold;">Bônus: {sinal}{mod}</div>
            </div>
            """), unsafe_allow_html=True)

    st.subheader("👁️ Sentidos Passivos & Perícias Principais")
    st.markdown(html_limpo(f"<div class='info-card'>{ficha['sentidos_pericias'].replace(chr(10), '<br>')}</div>"), unsafe_allow_html=True)

    with st.expander("⚙️ Editar Valores Máximos, Atributos ou Fazer Descanso Longo"):
        ec1, ec2, ec3, ec4, ec5 = st.columns(5)
        novo_nv = ec1.number_input("Nível", value=int(ficha["nivel"]), min_value=1, max_value=20)
        novo_hp_max = ec2.number_input("Vida Máxima", value=int(ficha["vida_max"]), min_value=1)
        novo_ck_max = ec3.number_input("Chakra Máximo", value=int(ficha["chakra_max"]), min_value=0)
        nova_ca = ec4.number_input("Classe de Armadura (CA)", value=int(ficha["ca"]), min_value=1)
        novo_cd = ec5.number_input("CD de Ninjutsu", value=int(ficha["cd_ninjutsu"]), min_value=1)

        ac1, ac2, ac3, ac4, ac5, ac6 = st.columns(6)
        novos_attr = {}
        for i, (k, v) in enumerate(ficha["atributos"].items()):
            col_a = [ac1, ac2, ac3, ac4, ac5, ac6][i]
            novos_attr[k] = col_a.number_input(k, value=int(v), min_value=1, max_value=30)

        b_save, b_rest = st.columns(2)
        if b_save.button("💾 Salvar Alterações do Painel"):
            ficha["nivel"] = novo_nv
            ficha["vida_max"] = novo_hp_max
            ficha["chakra_max"] = novo_ck_max
            ficha["ca"] = nova_ca
            ficha["cd_ninjutsu"] = novo_cd
            ficha["atributos"] = novos_attr
            salvar_ficha(ficha)
            st.success("Painel atualizado!"); st.rerun()

        if b_rest.button("🌙 Descanso Longo (Restaurar Vida, Chakra e Recursos)"):
            ficha["vida_atual"] = ficha["vida_max"]
            ficha["chakra_atual"] = ficha["chakra_max"]
            ficha["brave_orders_atual"] = ficha["brave_orders_max"]
            ficha["insight_points_atual"] = ficha["insight_points_max"]
            salvar_ficha(ficha)
            st.success("Tudo restaurado ao máximo!"); st.rerun()

    render_chat_especialista(
        "geral",
        "Assistente do Painel Geral & Testes",
        "Ex: Qual dado eu rolo se o mestre pedir Intimidação? Como funciona minha Esquiva com o talento Resistente?",
        "Ajude a jogadora a entender seus números, bônus de atributos, perícias, CDs (Ninjutsu 15, Genjutsu 13) e mecânicas básicas de sobrevivência."
    )

# ---------------------------------------------------------------------
# ABA 2: CANAL TÁTICO (ORÁCULO GERAL)
# ---------------------------------------------------------------------
with aba_chat:
    st.subheader("🧠 Canal Tático & Oráculo Geral da Rin")
    st.caption("Consultor completo conectado aos 4 livros de regras da RDM, à ficha atualizada de Nível 5 e à história.")

    q1, q2, q3 = st.columns(3)
    atalho = None
    if q1.button("⚔️ Melhor jogada neste turno"):
        atalho = f"Estou em combate (Nível 5) com {ficha['vida_atual']}/{ficha['vida_max']} HP, {ficha['chakra_atual']}/{ficha['chakra_max']} Chakra, {ficha['brave_orders_atual']} Ordens de Bravura e {ficha['insight_points_atual']} Pontos de Astúcia. Qual a melhor sequência tática agora?"
    if q2.button("🎭 Roteiro de Interrogatório"):
        atalho = "Como a Rin pode combinar Intimidação Intelectual, Quebrar o Espírito (Break the Spirit) e as provas (Carta de Tegaya + Estatueta do Ídolo) para quebrar um suspeito?"
    if q3.button("🔥 Alerta contra Fogo/Água"):
        atalho = "O inimigo usa Fogo (Katon) ou Água (Suiton). Como a Rin deve se posicionar e usar seus recursos para não ter seus papéis destruídos?"

    if "mensagens" not in st.session_state:
        st.session_state.mensagens = []

    for msg in st.session_state.mensagens:
        avatar = "🌀" if msg["role"] == "assistant" else "🥷"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    pergunta_usuario = st.chat_input("Pergunte qualquer coisa sobre batalhas, regras, planos ou interpretações da Rin...")
    prompt_final = atalho if atalho else pergunta_usuario

    if prompt_final:
        st.session_state.mensagens.append({"role": "user", "content": prompt_final})
        with st.chat_message("user", avatar="🥷"):
            st.markdown(prompt_final)

        with st.chat_message("assistant", avatar="🌀"):
            with st.spinner("Analisando regras e estratégia..."):
                client = genai.Client(api_key=API_KEY)
                contexto_ficha = json.dumps(ficha, ensure_ascii=False, indent=2)
                instrucao_sistema = f"""
                Você é o estrategista tático da personagem Rin na campanha RDM (Naruto 5e).
                Responda de forma DIRETA, DIDÁTICA e PRÁTICA para uso em sessão.
                FICHA ATUAL (NÍVEL 5): {contexto_ficha}
                LORE E INVESTIGAÇÃO: {lore_atual}
                REGRAS ESTRITAS:
1. Rin está no NÍVEL 5 (57 HP, 47 Chakra, CA 15, CD Ninjutsu 15). NUNCA sugira poderes de níveis futuros (7, 8, 11, 12) como já disponíveis.
2. Considere as vulnerabilidades a Fogo/Água e a necessidade de evitar danos colaterais em Konoha.
3. Baseie as mecânicas nos 4 PDFs do sistema: {regras_rdm[:900000]}
                """
                historico_texto = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state.mensagens[-6:]])
                resposta = gerar_resposta_gemini(
                    client,
                    f"Histórico:\n{historico_texto}\n\nPergunta:\n{prompt_final}",
                    instrucao_sistema,
                    temperature=0.3
                )
                st.markdown(resposta.text)
                st.session_state.mensagens.append({"role": "assistant", "content": resposta.text})

# ---------------------------------------------------------------------
# ABA 3: JUTSUS (CARTÕES DISCORD + SEUS GIFS)
# ---------------------------------------------------------------------
with aba_jutsus:
    st.subheader("🌀 Grimório Visual de Jutsus da Rin")
    st.caption("Todos os jutsus da Rin atualizados com os dados oficiais da campanha!")

    col_f1, col_f2 = st.columns([4, 1])
    with col_f1:
        filtro_jutsu = st.radio(
            "Filtrar exibição:",
            ["Todos os Jutsus", "✅ Apenas Ativos (Nível 5)", "🔒 Apenas Futuros (Rank B e A)"],
            horizontal=True
        )
    with col_f2:
        if st.button("🔄 Recarregar GIFs", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    indices_filtrados = []
    for i, j in enumerate(ficha["jutsus"]):
        if filtro_jutsu == "✅ Apenas Ativos (Nível 5)" and "✅" not in j.get("Status", ""):
            continue
        if filtro_jutsu == "🔒 Apenas Futuros (Rank B e A)" and "🔒" not in j.get("Status", ""):
            continue
        indices_filtrados.append(i)

    for pos in range(0, len(indices_filtrados), 2):
        cols_j = st.columns(2)
        for offset in range(2):
            if pos + offset < len(indices_filtrados):
                real_idx = indices_filtrados[pos + offset]
                j = ficha["jutsus"][real_idx]
                eh_futuro = "🔒" in j.get("Status", "")
                classe_card = "discord-card discord-card-future" if eh_futuro else "discord-card"
                img_src = obter_src_imagem(j.get("ImgUrl", ""))
                nome_jutsu = j.get("Nome", "Jutsu")

                with cols_j[offset]:
                    bloco_img = f'<img src="{img_src}" onerror="this.style.display=\'none\'" style="width:100%; height:215px; object-fit:cover; border-radius:10px; margin-bottom:12px; border:1px solid rgba(255,255,255,0.14);"/>' if img_src else ""
                    card_html = html_limpo(f"""
                    <div class="{classe_card}">
                        <div class="discord-title">{nome_jutsu} <span style="font-size:12px;color:#CFC7CF;">({j.get('Status', '')})</span></div>
                        {bloco_img}
                        <div class="discord-meta">
                            <strong>Classificação:</strong> {j.get('Classificacao', 'Hijutsu')} &nbsp;|&nbsp; <strong>Rank:</strong> {j.get('Rank', 'D')}<br>
                            <strong>Tempo de Conjuração:</strong> {j.get('Tempo', '1 Ação')}<br>
                            <strong>Alcance:</strong> {j.get('Alcance', '-')} &nbsp;|&nbsp; <strong>Duração:</strong> {j.get('Duracao', '-')}<br>
                            <strong>Componentes:</strong> {j.get('Componentes', 'CS')} &nbsp;|&nbsp; <strong>Custo:</strong> <span style="color:#4CC9F0;font-weight:bold;">{j.get('Custo', '-')}</span><br>
                            <strong>Palavras-chave:</strong> {j.get('Palavras', 'Hijutsu, Ninjutsu')}
                        </div>
                        <div class="discord-desc">
                            <strong>Descrição:</strong> {j.get('Descricao', '')}<br><br>
                            <span style="color:#F5CFA0;"><strong>Em níveis superiores:</strong> {j.get('Superior', '-')}</span>
                        </div>
                    </div>
                    """)
                    st.markdown(card_html, unsafe_allow_html=True)

                    def _set_jutsu_img(val, idx=real_idx):
                        ficha["jutsus"][idx]["ImgUrl"] = val

                    render_seletor_midia(f"j_{real_idx}", nome_jutsu, _set_jutsu_img)

    with st.expander("➕ Adicionar Novo Jutsu ao Grimório"):
        nj_nome = st.text_input("Nome do Jutsu:", placeholder="Ex: SELO DE PARALISIA")
        c_a, c_b, c_c = st.columns(3)
        nj_rank = c_a.selectbox("Rank:", ["Rank D", "Rank C", "Rank B", "Rank A", "Rank E"])
        nj_custo = c_b.text_input("Custo de Chakra:", placeholder="Ex: 5 Chakra")
        nj_tempo = c_c.text_input("Tempo de Conjuração:", placeholder="Ex: 1 Ação")
        c_d, c_e = st.columns(2)
        nj_alcance = c_d.text_input("Alcance:", placeholder="Ex: 18 metros")
        nj_duracao = c_e.text_input("Duração:", placeholder="Ex: Instantânea")
        nj_up = st.file_uploader("Enviar print/GIF do PC (Opcional):", type=["png", "jpg", "jpeg", "gif", "webp"], key="novo_jutsu_up")
        nj_preset = st.selectbox("Ou escolher GIF:", list(GIFS_PRESETS.keys()), key="novo_j_preset")
        nj_desc = st.text_area("Descrição do Jutsu:", placeholder="Explique o que o jutsu faz...")
        nj_sup = st.text_input("Em níveis superiores (Opcional):", placeholder="Ex: +3 Chakra adiciona +1d6 de dano")

        if st.button("💾 Adicionar Jutsu"):
            if nj_nome.strip():
                caminho_img_novo = salvar_imagem_upload(nj_up, "jutsu_novo") if nj_up else GIFS_PRESETS[nj_preset]
                ficha["jutsus"].append({
                    "Status": "✅ Ativo (Nível 5)",
                    "Nome": nj_nome.strip().upper(),
                    "Classificacao": "Hijutsu",
                    "Rank": nj_rank,
                    "Tempo": nj_tempo or "1 Ação",
                    "Alcance": nj_alcance or "Pessoal",
                    "Duracao": nj_duracao or "Instantânea",
                    "Componentes": "CS",
                    "Custo": nj_custo or "4 Chakra",
                    "Palavras": "Hijutsu, Ninjutsu",
                    "ImgUrl": caminho_img_novo,
                    "Descricao": nj_desc.strip(),
                    "Superior": nj_sup.strip() or "-"
                })
                salvar_ficha(ficha)
                st.success("Novo jutsu adicionado!"); st.rerun()

    render_chat_especialista(
        "jutsus",
        "Especialista em Jutsus da Rin",
        "Ex: Como combar Dança dos Shikigami + Shuriken de Papel? Quanto dano o Guiding Bolt dá?",
        "Responda especificamente sobre os Jutsus da Rin, custos de chakra, interações com Combat Seal Weaver, Empowered Ninjutsu e regras dos PDFs."
    )

# ---------------------------------------------------------------------
# ABA 4: CLASSE & CLÃ (CARDS SEPARADOS COM GIF E TEXTO)
# ---------------------------------------------------------------------
with aba_classe:
    st.subheader("🎓 Classe & Subclasse (Separados)")
    cols_cls = st.columns(2)
    for idx_c, card_c in enumerate(ficha["classe_cards"]):
        with cols_cls[idx_c % 2]:
            src_c = obter_src_imagem(card_c.get("ImgUrl", ""))
            bloco_c = f'<img src="{src_c}" onerror="this.style.display=\'none\'" style="width:100%; height:190px; object-fit:cover; border-radius:10px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.14);"/>' if src_c else ""
            st.markdown(html_limpo(f"""
            <div class="discord-card">
                <div style="font-size:11.5px; color:#FF949B; font-weight:700; margin-bottom:4px;">{card_c.get('Categoria', '')}</div>
                <div class="discord-title">{card_c.get('Titulo', '')}</div>
                {bloco_c}
                <div class="discord-desc">{card_c.get('Resumo', '').replace(chr(10), '<br>')}</div>
            </div>
            """), unsafe_allow_html=True)

            def _set_cls_img(val, i=idx_c):
                ficha["classe_cards"][i]["ImgUrl"] = val

            render_seletor_midia(f"cls_{idx_c}", card_c.get("Titulo", "Classe"), _set_cls_img)

    st.markdown("---")
    st.subheader("🌀 Clã Shikigami & Talentos (Separados)")
    cols_cla = st.columns(2)
    for idx_l, card_l in enumerate(ficha["cla_cards"]):
        with cols_cla[idx_l % 2]:
            src_l = obter_src_imagem(card_l.get("ImgUrl", ""))
            bloco_l = f'<img src="{src_l}" onerror="this.style.display=\'none\'" style="width:100%; height:190px; object-fit:cover; border-radius:10px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.14);"/>' if src_l else ""
            st.markdown(html_limpo(f"""
            <div class="discord-card discord-card-gold">
                <div style="font-size:11.5px; color:#F5CFA0; font-weight:700; margin-bottom:4px;">{card_l.get('Categoria', '')}</div>
                <div class="discord-title" style="color:#F5CFA0;">{card_l.get('Titulo', '')}</div>
                {bloco_l}
                <div class="discord-desc">{card_l.get('Resumo', '').replace(chr(10), '<br>')}</div>
            </div>
            """), unsafe_allow_html=True)

            def _set_cla_img(val, i=idx_l):
                ficha["cla_cards"][i]["ImgUrl"] = val

            render_seletor_midia(f"cla_{idx_l}", card_l.get("Titulo", "Clã"), _set_cla_img)

    st.markdown("---")
    st.subheader("🔒 Desbloqueios Futuros (Níveis 7, 8, 11 e 12)")
    st.markdown(html_limpo(f"<div class='info-card info-card-locked'>{ficha['bloqueios_futuros'].replace(chr(10), '<br>')}</div>"), unsafe_allow_html=True)

    with st.expander("✏️ Editar Textos de Classe, Subclasse, Clã, Talentos ou Progressão"):
        for idx_c, card_c in enumerate(ficha["classe_cards"]):
            ficha["classe_cards"][idx_c]["Titulo"] = st.text_input(f"Título #{idx_c+1} (Classe/Subclasse):", value=card_c["Titulo"], key=f"ed_ct_{idx_c}")
            ficha["classe_cards"][idx_c]["Resumo"] = st.text_area(f"Texto #{idx_c+1} (Classe/Subclasse):", value=card_c["Resumo"], height=130, key=f"ed_cr_{idx_c}")
        for idx_l, card_l in enumerate(ficha["cla_cards"]):
            ficha["cla_cards"][idx_l]["Titulo"] = st.text_input(f"Título #{idx_l+1} (Clã/Talentos):", value=card_l["Titulo"], key=f"ed_lt_{idx_l}")
            ficha["cla_cards"][idx_l]["Resumo"] = st.text_area(f"Texto #{idx_l+1} (Clã/Talentos):", value=card_l["Resumo"], height=130, key=f"ed_lr_{idx_l}")
        ed_bloq = st.text_area("Editar Progressão Futura:", value=ficha["bloqueios_futuros"], height=130)
        if st.button("💾 Salvar Textos de Classe & Clã"):
            ficha["bloqueios_futuros"] = ed_bloq
            salvar_ficha(ficha)
            st.success("Atualizado!"); st.rerun()

    render_chat_especialista(
        "classe",
        "Especialista em Classe, Clã & Talentos",
        "Ex: Como eu uso Explorar Fraqueza junto com Break the Spirit? O que o talento Kirigami muda nas minhas bombas?",
        "Explique as habilidades de classe (Intelligence Operative / Interrogationist), Clã Shikigami e talentos ativos no Nível 5 com exemplos práticos de turno."
    )

# ---------------------------------------------------------------------
# ABA 5: ARMAS (CARTÕES COM GIFS/IMAGENS) & BOLSA
# ---------------------------------------------------------------------
with aba_bolsa:
    st.subheader("💰 Carteira da Rin (Ryō)")
    m1, m2, m3, m4 = st.columns([2, 1, 1, 1])
    novo_ryo = m1.number_input("Quantidade de Ryō:", value=int(ficha["ryo"]), min_value=0, step=10)
    if m2.button("-50 Ryō"):
        ficha["ryo"] = max(0, ficha["ryo"] - 50); salvar_ficha(ficha); st.rerun()
    if m3.button("+50 Ryō"):
        ficha["ryo"] = ficha["ryo"] + 50; salvar_ficha(ficha); st.rerun()
    if m4.button("💾 Salvar Ryō"):
        ficha["ryo"] = novo_ryo; salvar_ficha(ficha); st.success("Carteira atualizada!"); st.rerun()

    st.markdown("---")
    st.subheader("🗡️ Armas & Ataques (Nível 5)")

    for idx_a in range(0, len(ficha["armas"]), 2):
        cols_a = st.columns(2)
        for off_a in range(2):
            if idx_a + off_a < len(ficha["armas"]):
                r_a = idx_a + off_a
                arma = ficha["armas"][r_a]
                nome_arma = arma.get("Arma", "Arma")
                src_arma = obter_src_imagem(arma.get("ImgUrl", ""))
                bloco_img_a = f'<img src="{src_arma}" onerror="this.style.display=\'none\'" style="width:100%; height:180px; object-fit:cover; border-radius:10px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.14);"/>' if src_arma else ""
                with cols_a[off_a]:
                    arma_html = html_limpo(f"""
                    <div class="discord-card discord-card-gold">
                        <div class="discord-title" style="color:#F5CFA0;">{nome_arma}</div>
                        {bloco_img_a}
                        <div class="discord-meta">
                            <strong>Jogada de Ataque:</strong> {arma.get('Ataque', arma.get('Ataque/Dano', '-'))}<br>
                            <strong>Dano:</strong> <span style="color:#FF858D;font-weight:bold;">{arma.get('Dano', '-')}</span>
                        </div>
                        <div class="discord-desc">
                            <strong>Propriedades & Efeito:</strong> {arma.get('Propriedades', '-')}
                        </div>
                    </div>
                    """)
                    st.markdown(arma_html, unsafe_allow_html=True)

                    def _set_arma_img(val, i=r_a):
                        ficha["armas"][i]["ImgUrl"] = val

                    render_seletor_midia(f"a_{r_a}", nome_arma, _set_arma_img)

    st.subheader("🎒 Bolsa, Kits & Provas de Investigação")
    df_inv = pd.DataFrame(ficha["inventario"])
    inv_editado = st.data_editor(df_inv, num_rows="dynamic", use_container_width=True, key="editor_inv")

    if st.button("💾 Salvar Inventário da Bolsa"):
        ficha["inventario"] = inv_editado.dropna(how="all").to_dict(orient="records")
        salvar_ficha(ficha)
        st.success("Inventário salvo!")

    render_chat_especialista(
        "bolsa",
        "Especialista em Armas, Kits & Itens",
        "Ex: Quando vale a pena usar a Pílula de Sangue? Como funciona meu Sai com Golpe Inteligente?",
        "Ajude sobre as armas da Rin, bônus de ataque, consumo de pílulas, uso dos 5 Kits Táticos e das provas de investigação na bolsa."
    )

# ---------------------------------------------------------------------
# ABA 6: PLANOS (CADA PLANO EM SEU PRÓPRIO CARD + GIF)
# ---------------------------------------------------------------------
with aba_planos:
    st.subheader("♟️ Planos de Batalha & Campanha")
    st.caption("Cada plano tem seu próprio card, GIF/imagem e descrição — incluindo o Plano da Torre.")

    cols_p = st.columns(2)
    for idx_p, plano in enumerate(ficha["planos_cards"]):
        with cols_p[idx_p % 2]:
            src_p = obter_src_imagem(plano.get("ImgUrl", ""))
            bloco_p = f'<img src="{src_p}" onerror="this.style.display=\'none\'" style="width:100%; height:195px; object-fit:cover; border-radius:10px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.14);"/>' if src_p else '<div style="background:rgba(255,255,255,0.03); border:1px dashed rgba(255,255,255,0.18); border-radius:10px; height:120px; display:flex; align-items:center; justify-content:center; color:#9E94A0; margin-bottom:10px; font-size:13px;">Sem GIF/Imagem definido ainda — clique em "Trocar GIF/Imagem" abaixo</div>'
            aprim = plano.get("Aprimoramento", "")
            bloco_aprim = f'<br><br><span style="color:#F5CFA0;"><strong>Aprimoramento:</strong> {aprim}</span>' if aprim else ""
            st.markdown(html_limpo(f"""
            <div class="discord-card discord-card-purple">
                <div style="font-size:11.5px; color:#D8A4FF; font-weight:700; margin-bottom:4px;">{plano.get('Tipo', 'Plano')}</div>
                <div class="discord-title" style="color:#E2B8FF;">{plano.get('Nome', 'Plano')}</div>
                {bloco_p}
                <div class="discord-desc">
                    {plano.get('Descricao', '').replace(chr(10), '<br>')}{bloco_aprim}
                </div>
            </div>
            """), unsafe_allow_html=True)

            def _set_plano_img(val, i=idx_p):
                ficha["planos_cards"][i]["ImgUrl"] = val

            render_seletor_midia(f"p_{idx_p}", plano.get("Nome", "Plano"), _set_plano_img)

    with st.expander("✏️ Editar Planos ou Adicionar Novo Plano"):
        for idx_p, plano in enumerate(ficha["planos_cards"]):
            st.markdown(f"**Plano #{idx_p+1}**")
            ficha["planos_cards"][idx_p]["Tipo"] = st.text_input("Categoria/Tipo:", value=plano["Tipo"], key=f"pt_{idx_p}")
            ficha["planos_cards"][idx_p]["Nome"] = st.text_input("Nome do Plano:", value=plano["Nome"], key=f"pn_{idx_p}")
            ficha["planos_cards"][idx_p]["Descricao"] = st.text_area("Descrição:", value=plano["Descricao"], height=95, key=f"pd_{idx_p}")
            ficha["planos_cards"][idx_p]["Aprimoramento"] = st.text_input("Aprimoramento / Ordem de Bravura:", value=plano.get("Aprimoramento", ""), key=f"pa_{idx_p}")
        if st.button("💾 Salvar Todos os Planos"):
            salvar_ficha(ficha)
            st.success("Planos salvos!"); st.rerun()

        st.markdown("---")
        novo_p_nome = st.text_input("Nome de um novo plano extra:", placeholder="Ex: PLANO DA SOMBRA")
        novo_p_tipo = st.text_input("Tipo do novo plano:", value="Plano Tático • Combate", key="np_tipo")
        novo_p_desc = st.text_area("Descrição do novo plano:", key="np_desc", height=80)
        novo_p_aprim = st.text_input("Aprimoramento do novo plano:", key="np_aprim")
        if st.button("➕ Adicionar Plano"):
            if novo_p_nome.strip():
                ficha["planos_cards"].append({
                    "Tipo": novo_p_tipo.strip() or "Plano Tático",
                    "Nome": novo_p_nome.strip().upper(),
                    "ImgUrl": "",
                    "Descricao": novo_p_desc.strip(),
                    "Aprimoramento": novo_p_aprim.strip()
                })
                salvar_ficha(ficha)
                st.success("Novo plano adicionado!"); st.rerun()

    render_chat_especialista(
        "planos",
        "Analista de Planos de Batalha & Campanha",
        "Ex: Quando vale ativar o Plano da Torre em vez do Plano do Bispo?",
        "Ajude sobre os Planos táticos (Plano do Bispo, Conditional Conflicts, Plano da Torre) e os planos de campanha da Operação Quebra-de-Banca."
    )

# ---------------------------------------------------------------------
# ABA 7: FEITOS (CADA FEITO EM SEU PRÓPRIO CARD + GIF)
# ---------------------------------------------------------------------
with aba_feitos:
    st.subheader("🏆 Feitos & Conquistas")
    st.caption("Cada feito da Rin em seu próprio card com GIF/imagem e descrição.")

    cols_f = st.columns(2)
    for idx_f, feito in enumerate(ficha["feitos_cards"]):
        with cols_f[idx_f % 2]:
            src_f = obter_src_imagem(feito.get("ImgUrl", ""))
            bloco_f = f'<img src="{src_f}" onerror="this.style.display=\'none\'" style="width:100%; height:195px; object-fit:cover; border-radius:10px; margin-bottom:10px; border:1px solid rgba(255,255,255,0.14);"/>' if src_f else ""
            st.markdown(html_limpo(f"""
            <div class="discord-card discord-card-gold">
                <div style="font-size:11.5px; color:#F5CFA0; font-weight:700; margin-bottom:4px;">{feito.get('Epoca', 'Marco')}</div>
                <div class="discord-title" style="color:#F5CFA0;">{feito.get('Titulo', 'Feito')}</div>
                {bloco_f}
                <div class="discord-desc">{feito.get('Descricao', '').replace(chr(10), '<br>')}</div>
            </div>
            """), unsafe_allow_html=True)

            def _set_feito_img(val, i=idx_f):
                ficha["feitos_cards"][i]["ImgUrl"] = val

            render_seletor_midia(f"f_{idx_f}", feito.get("Titulo", "Feito"), _set_feito_img)

    with st.expander("✏️ Editar Feitos ou Adicionar Novo Feito"):
        for idx_f, feito in enumerate(ficha["feitos_cards"]):
            st.markdown(f"**Feito #{idx_f+1}**")
            ficha["feitos_cards"][idx_f]["Epoca"] = st.text_input("Época/Contexto:", value=feito["Epoca"], key=f"fe_{idx_f}")
            ficha["feitos_cards"][idx_f]["Titulo"] = st.text_input("Título do Feito:", value=feito["Titulo"], key=f"ft_{idx_f}")
            ficha["feitos_cards"][idx_f]["Descricao"] = st.text_area("Descrição:", value=feito["Descricao"], height=85, key=f"fd_{idx_f}")
        if st.button("💾 Salvar Todos os Feitos"):
            salvar_ficha(ficha)
            st.success("Feitos salvos!"); st.rerun()

        st.markdown("---")
        novo_f_tit = st.text_input("Título de um novo feito:", placeholder="Ex: INFILTRAÇÃO NO ARQUIVO SECRETO")
        novo_f_ep = st.text_input("Época do novo feito:", value="Campanha Atual", key="nf_ep")
        novo_f_desc = st.text_area("Descrição do novo feito:", key="nf_desc", height=80)
        if st.button("➕ Adicionar Feito"):
            if novo_f_tit.strip():
                ficha["feitos_cards"].append({
                    "Epoca": novo_f_ep.strip() or "Campanha Atual",
                    "Titulo": novo_f_tit.strip().upper(),
                    "ImgUrl": "",
                    "Descricao": novo_f_desc.strip()
                })
                salvar_ficha(ficha)
                st.success("Novo feito adicionado!"); st.rerun()

    render_chat_especialista(
        "feitos",
        "Analista de Feitos & Conquistas",
        "Ex: Como usar os feitos da Rin contra o Time 9 ou nas investigações em andamento?",
        "Ajude sobre os marcos e conquistas da Rin, conexões com a campanha e como aproveitar os feitos narrativos e táticos."
    )

# ---------------------------------------------------------------------
# ABA 8: HISTÓRIA DA CAMPANHA
# ---------------------------------------------------------------------
with aba_historia:
    st.subheader("📜 História da Campanha")
    st.caption("Espaço reservado para relatar tudo sobre a história da campanha da Rin, com chat de IA dedicado.")

    historia_key = "historia_campanha_texto"
    if historia_key not in st.session_state:
        st.session_state[historia_key] = ""

    if st.session_state[historia_key].strip():
        st.markdown(html_limpo(f"<div class='info-card info-card-gold'>{st.session_state[historia_key].replace(chr(10), '<br>')}</div>"), unsafe_allow_html=True)
    else:
        st.markdown(html_limpo("<div class='info-card'>Nenhum relato da história da campanha registrado ainda. Cole ou escreva aqui quando quiser registrar os acontecimentos.</div>"), unsafe_allow_html=True)

    with st.expander("✏️ Escrever / Atualizar História da Campanha"):
        novo_relato = st.text_area("Relato da História da Campanha:", value=st.session_state[historia_key], height=220, key="ta_historia_campanha")
        if st.button("💾 Salvar História da Campanha", key="btn_salvar_historia"):
            st.session_state[historia_key] = novo_relato
            st.success("História da campanha salva na sessão!")
            st.rerun()

    st.markdown(html_limpo("""
    <div class="mini-chat-header">
        <strong>💬 Chat de IA • História da Campanha</strong><br>
        <span style="font-size:12.5px; color:#C7BFC7;">Pergunte sobre os acontecimentos, personagens, pistas e desdobramentos da campanha.</span>
    </div>
    """), unsafe_allow_html=True)

    hist_camp_key = "hist_historia_campanha"
    if hist_camp_key not in st.session_state:
        st.session_state[hist_camp_key] = []

    for msg in st.session_state[hist_camp_key]:
        avatar = "🌀" if msg["role"] == "assistant" else "🥷"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    c_hc_inp, c_hc_btn = st.columns([5, 1])
    pergunta_hc = c_hc_inp.text_input(
        "Pergunta sobre a história:",
        key="inp_historia_campanha",
        placeholder="Pergunte algo sobre a história da campanha...",
        label_visibility="collapsed"
    )
    enviar_hc = c_hc_btn.button("Perguntar", key="btn_historia_campanha", use_container_width=True)

    if enviar_hc and pergunta_hc.strip():
        pergunta_limpa = pergunta_hc.strip()
        st.session_state[hist_camp_key].append({"role": "user", "content": pergunta_limpa})
        with st.spinner("Consultando história da campanha e ficha..."):
            client = genai.Client(api_key=API_KEY)
            contexto_ficha = json.dumps(ficha, ensure_ascii=False, indent=2)
            instrucao_hc = f"""
            Você é o assistente especialista na HISTÓRIA DA CAMPANHA da personagem Rin (Nível 5, RDM / Naruto 5e).
            Responda de forma clara, organizada e em português.
            Não invente acontecimentos da campanha que ainda não foram registrados; se algo ainda não foi passado, diga claramente que aguarda o relato.

            HISTÓRIA DA CAMPANHA REGISTRADA:
            {st.session_state[historia_key] or "(Ainda não registrada)"}

            FICHA DA RIN:
            {contexto_ficha}

            LORE BASE:
            {lore_atual}
            """
            historico_hc = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in st.session_state[hist_camp_key][-6:]])
            resp_hc = gerar_resposta_gemini(
                client,
                f"Histórico:\n{historico_hc}\n\nPergunta:\n{pergunta_limpa}",
                instrucao_hc,
                temperature=0.3
            )
            st.session_state[hist_camp_key].append({"role": "assistant", "content": resp_hc.text})
            st.rerun()

# ---------------------------------------------------------------------
# ABA 9: LORE
# ---------------------------------------------------------------------
with aba_lore:
    st.subheader("📖 Dossiê Completo: História, Conspiração & Vulnerabilidades")
    st.markdown(html_limpo(f"<div class='info-card'>{lore_atual.replace(chr(10), '<br>')}</div>"), unsafe_allow_html=True)

    with st.expander("✏️ Editar Lore (`lore_rin.txt`)"):
        ed_lore = st.text_area("Editar Dossiê Completo (`lore_rin.txt`):", value=lore_atual, height=260)
        if st.button("💾 Salvar Lore"):
            salvar_lore(ed_lore)
            st.success("Lore atualizada!"); st.rerun()

    render_chat_especialista(
        "lore",
        "Analista de Conspiração & Lore",
        "Ex: Me lembra todas as pistas que temos sobre o Kenji, o Wolfgang e o laboratório do pai da Rin.",
        "Ajude sobre a investigação de Tegaya/Konoha, conspirações, pistas e a história da Rin."
    )