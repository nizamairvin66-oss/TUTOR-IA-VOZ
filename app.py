import streamlit as st
import re
import base64
import asyncio
import random
import edge_tts
from groq import Groq
import streamlit.components.v1 as components
from fpdf import FPDF
import PyPDF2

st.set_page_config(
    page_title="TUTOR IA - APRENDE JUGANDO",
    page_icon="🎮",
    layout="wide"
)

MODELO = "openai/gpt-oss-120b"
MODELO_VISION = "meta-llama/llama-4-scout-17b-16e-instruct"

# ===== 1. UNA SOLA VOZ HUMANA =====
VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD_UNICA = "-5%"

def limpiar_para_voz_humana(texto):
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅', 'Correcto.')
    texto = texto.replace('❌', 'Incorrecto.')
    texto = texto.replace('. ', '. ... ')
    texto = texto.replace('? ', '? ... ')
    texto = texto.replace('! ', '! ... ')
    texto = texto.replace(', ', ', ... ')
    texto = texto.replace(':', ': ... ')
    texto = texto.replace('Ejemplo:', 'Mira este ejemplo... ')
    texto = texto.replace('Paso 1', 'Primero... Paso 1')
    texto = texto.replace('Paso 2', 'Luego... Paso 2')
    texto = texto.replace('Paso 3', 'Y ahora... Paso 3')
    return texto.strip()

async def _generar_voz_neural(texto):
    c = edge_tts.Communicate(
        texto,
        VOZ_UNICA,
        rate=VELOCIDAD_UNICA
    )
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return mp3

def crear_mp3_humano(texto, curso="Matemáticas"):
    try:
        if curso == "Inglés":
            texto = (
                "Hello! Let's learn English together... "
                "Ahora en español... " + texto
            )
        t = limpiar_para_voz_humana(texto)[:3800]
        if not t:
            return None
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        mp3 = loop.run_until_complete(
            _generar_voz_neural(t)
        )
        loop.close()
        return mp3
    except:
        return None

def hablar_auto(texto, curso="Matemáticas"):
    mp3 = crear_mp3_humano(texto, curso)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        st.markdown(
            f'<audio autoplay controls '
            f'src="data:audio/mp3;base64,{b64}">',
            unsafe_allow_html=True
        )
    return mp3

# ===== 2. JUEGO - PUNTOS =====
NIVELES_JUEGO = [
    (0, "🌱 Aprendiz", "Estas empezando"),
    (100, "⚔️ Guerrero", "Ya dominas lo basico"),
    (250, "🔥 Maestro", "Eres muy bueno"),
    (500, "👑 Leyenda", "Eres el mejor"),
    (1000, "🐉 Dragon Dorado", "Eres un genio"),
]

PREMIOS = [
    "⭐ 10 puntos extra",
    "🎉 Felicitacion del Tutor",
    "🏅 Medalla de Honor",
    "🔥 Doble puntos",
    "👑 Campeon del Dia",
    "💎 Insignia Diamante",
]

def nivel_actual(puntos):
    niv = NIVELES_JUEGO[0]
    for n in NIVELES_JUEGO:
        if puntos >= n[0]:
            niv = n
    return niv

def proximo_nivel(puntos):
    for n in NIVELES_JUEGO:
        if puntos < n[0]:
            return n
    return None

def dar_puntos(cantidad, motivo):
    st.session_state.puntos = (
        st.session_state.get("puntos", 0) + cantidad
    )
    st.session_state.historial = (
        st.session_state.get("historial", [])
    )
    st.session_state.historial.append(
        f"+{cantidad} pts - {motivo}"
    )
    return st.session_state.puntos

# ===== 3. TAREA POR RAMA =====
TAREAS_POR_RAMA = {
    "Matemáticas": (
        "Problemas con datos, operacion y respuesta. "
        "Mostrar procedimiento paso a paso."
    ),
    "Comunicación": (
        "Texto corto, preguntas de comprension "
        "y redaccion de 8 a 10 lineas."
    ),
    "Arte y Cultura": (
        "Investigar un ejemplo, dibujarlo "
        "y explicar con sus palabras."
    ),
    "Inglés": (
        "Vocabulario, completar oraciones, "
        "traducir 5 frases y escribir 5 propias."
    ),
    "Competencias Digitales para la Industria": (
        "Caso real de empresa, identificar problema "
        "y proponer solucion digital."
    ),
    "Introducción a las Tecnologías": (
        "Que es, para que sirve, 3 ejemplos reales "
        "y 1 dibujo o esquema."
    ),
    "Física y Química": (
        "1 experimento casero, preguntas "
        "y 3 problemas con formula."
    ),
    "Programación": (
        "1 programa para crear, 2 codigos para corregir "
        "y 1 reto para mejorar."
    ),
}

# ===== 4. VIDEOS DENTRO DE LA PAGINA =====
VIDEOS_CURADOS = {
    "Matemáticas": [
        "https://www.youtube.com/watch?v=IvYKP8qFhI8",
        "https://www.youtube.com/watch?v=8wVv8h3y3kQ",
    ],
    "Comunicación": [
        "https://www.youtube.com/watch?v=9gM8h3J2b1E",
        "https://www.youtube.com/watch?v=Zx4Y1kL2m3N",
    ],
    "Arte y Cultura": [
        "https://www.youtube.com/watch?v=7kP8mN2Q3rT",
        "https://www.youtube.com/watch?v=2b3C4d5E6fG",
    ],
    "Inglés": [
        "https://www.youtube.com/watch?v=5e7Q3vJ2w9M",
        "https://www.youtube.com/watch?v=1a2B3c4D5eF",
    ],
    "Competencias Digitales para la Industria": [
        "https://www.youtube.com/watch?v=3h4I5j6K7lM",
        "https://www.youtube.com/watch?v=8n9O0p1Q2rS",
    ],
    "Introducción a las Tecnologías": [
        "https://www.youtube.com/watch?v=4j5K6l7M8nO",
        "https://www.youtube.com/watch?v=9p0Q1r2S3tU",
    ],
    "Física y Química": [
        "https://www.youtube.com/watch?v=6v7W8x9Y0zA",
        "https://www.youtube.com/watch?v=1b2C3d4E5fG",
    ],
    "Programación": [
        "https://www.youtube.com/watch?v=7n8O9p0Q1rS",
        "https://www.youtube.com/watch?v=2t3U4v5W6xY",
    ],
}

def crear_pdf_tarea(
    nombre, curso, programa,
    nivel, tema, tarea_texto, cantidad
):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(
        0, 12, "TUTOR IA - TAREA",
        new_x="LMARGIN", new_y="NEXT", align="C"
    )
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(
        0, 8, f"Estudiante: {nombre}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.cell(
        0, 8, f"Curso: {curso} - {programa} - Nivel: {nivel}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.cell(
        0, 8, f"Tema: {tema} - Cantidad: {cantidad}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(
        0, 10, "TU TAREA",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.set_font("Helvetica", "", 11)
    limpio = tarea_texto.encode(
        "latin-1", "ignore"
    ).decode("latin-1")
   