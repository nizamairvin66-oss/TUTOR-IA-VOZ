import streamlit as st
import re
import base64
import asyncio
import random
import edge_tts
from groq import Groq
from fpdf import FPDF
import PyPDF2
import json
import os
import requests

def generar_contenido(API_KEY, curso, nivel, tema, cant):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer " + API_KEY}
        head["Content-Type"] = "application/json"
        msg1 = "Eres un tutor experto en " + curso + " para nivel " + nivel
        msg2 = "Crea una clase de " + tema + " con " + str(cant) + " ejercicios. Explica simple, da un ejemplo resuelto y luego los ejercicios sin respuestas."
        data = {"model": "openai/gpt-oss-20b"}
        data["messages"] = [{"role": "system", "content": msg1}, {"role": "user", "content": msg2}]
        r = requests.post(url, headers=head, json=data, timeout=60)
        d = r.json()
        if "choices" not in d:
            return "Error Groq: " + str(d)
        return d["choices"][0]["message"]["content"]
    except Exception as e:
        return "Error al generar clase: " + str(e)

def responder_tutor(API_KEY, texto, contenido):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer " + API_KEY}
        head["Content-Type"] = "application/json"
        msg = "Eres tutor amable. Clase: " + contenido + ". Alumno dice: " + texto + ". Responde corto y claro."
        data = {"model": "openai/gpt-oss-20b"}
        data["messages"] = [{"role": "user", "content": msg}]
        r = requests.post(url, headers=head, json=data, timeout=60)
        d = r.json()
        if "choices" not in d:
            return "Error Groq: " + str(d)
        return d["choices"][0]["message"]["content"]
    except Exception as e:
        return "Error tutor: " + str(e)

def voz_a_texto(API_KEY, archivo):
    try:
        with open(archivo, "rb") as f:
            url = "https://api.groq.com/openai/v1/audio/transcriptions"
            head = {"Authorization": "Bearer " + API_KEY}
            files = {"file": f}
            data = {"model": "whisper-large-v3"}
            r = requests.post(url, headers=head, files=files, data=data, timeout=30)
            return r.json().get("text", "")
    except:
        return ""
def texto_a_audio(API_KEY, texto):
    try:
        from gtts import gTTS
        import io
        # 1. Quita código LaTeX que no se debe leer
        texto = texto.replace("\\[", "").replace("\\]", "")
        texto = texto.replace("\\(", "").replace("\\)", "")
        texto = texto.replace("\\", "")
        texto = texto.replace("[", "").replace("]", "")
        texto = texto.replace("{", "").replace("}", "")
        texto = texto.replace("_", "")
        texto = texto.replace("**", "").replace("*", " por ")
        texto = texto.replace("#", "").replace("`", "")

        # 2. Traduce a como hablamos los humanos
        texto = texto.replace("sqrt", " raíz cuadrada de ")
        texto = texto.replace("rightarrow", " entonces ")
        texto = texto.replace("Rightarrow", " entonces ")
        texto = texto.replace("^2", " al cuadrado ")
        texto = texto.replace("^3", " al cubo ")
        texto = texto.replace("^", " elevado a ")
        texto = texto.replace("/", " dividido entre ")
        texto = texto.replace("+", " más ")
        texto = texto.replace("=", " es igual a ")
        texto = texto.replace("(", " ").replace(")", " ")
        texto = texto.replace("\n", ". ")

        texto = texto[:1200]
        tts = gTTS(text=texto, lang='es', slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        import streamlit as st
        st.error(f"Error de audio: {e}")
        return None
def cargar_datos():
    if os.path.exists("datos.json"):
        try:
            with open("datos.json", "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def guardar_datos():
    datos = {
        "nombre": st.session_state.get("nombre_guardado", ""),
        "puntos": st.session_state.puntos,
        "racha": st.session_state.racha,
        "tareas": st.session_state.tareas_hechas,
        "ultimo_curso": st.session_state.get("ultimo_curso", ""),
        "ultimo_tema": st.session_state.get("ultimo_tema", ""),
        "ultima_clase": st.session_state.get("contenido", "")
    }
    with open("datos.json", "w") as f:
        json.dump(datos, f)

datos_guardados = cargar_datos()
if "puntos" not in st.session_state:
    st.session_state.puntos = datos_guardados.get("puntos", 0)
    st.session_state.racha = datos_guardados.get("racha", 0)
    st.session_state.tareas_hechas = datos_guardados.get("tareas", 0)

st.set_page_config(
    page_title="TUTOR IA",
    page_icon="🎮",
    layout="wide"
)

MODELO = "openai/gpt-oss-120b"
MODELO_VISION = "meta-llama/llama-4-scout-17b-16e-instruct"

# ===== VOZ UNICA =====
VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD = "-5%"

def limpiar(texto):
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅', 'Correcto.')
    texto = texto.replace('❌', 'Incorrecto.')
    texto = texto.replace('. ', '. ... ')
    texto = texto.replace('? ', '? ... ')
    texto = texto.replace('! ', '! ... ')
    texto = texto.replace(', ', ', ... ')
    texto = texto.replace('Ejemplo:', 'Mira este ejemplo... ')
    texto = texto.replace('Paso 1', 'Primero... Paso 1')
    texto = texto.replace('Paso 2', 'Luego... Paso 2')
    texto = texto.replace('Paso 3', 'Y ahora... Paso 3')
    return texto.strip()

async def _voz(texto):
    c = edge_tts.Communicate(
        texto,
        VOZ_UNICA,
        rate=VELOCIDAD
    )
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return mp3

def crear_mp3(texto, curso="Matemáticas"):
    try:
        if curso == "Inglés":
            texto = (
                "Hello! Let's learn together... "
                "Ahora en español... "
                + texto
            )
        t = limpiar(texto)[:3800]
        if not t:
            return None
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        mp3 = loop.run_until_complete(
            _voz(t)
        )
        loop.close()
        return mp3
    except:
        return None

def hablar(texto, curso="Matemáticas"):
    mp3 = crear_mp3(texto, curso)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        st.markdown(
            f'<audio autoplay controls '
            f'src="data:audio/mp3;base64,{b64}">',
            unsafe_allow_html=True
        )
    return mp3

# ===== PUNTOS =====
NIVELES = [
    (0, "🌱 Aprendiz"),
    (100, "⚔️ Guerrero"),
    (250, "🔥 Maestro"),
    (500, "👑 Leyenda"),
    (1000, "🐉 Dragon Dorado"),
]
PREMIOS = [
    "⭐ 10 puntos extra",
    "🎉 Felicitacion del Tutor",
    "🏅 Medalla de Honor",
    "🔥 Doble puntos",
    "👑 Campeon del Dia",
]

def nivel_actual(pts):
    niv = NIVELES[0]
    for n in NIVELES:
        if pts >= n[0]:
            niv = n
    return niv

def prox_nivel(pts):
    for n in NIVELES:
        if pts < n[0]:
            return n
    return None

def dar_puntos(cant, motivo):
    st.session_state.puntos = (
        st.session_state.get("puntos", 0) + cant
    )
    st.session_state.historial = (
        st.session_state.get("historial", [])
    )
    st.session_state.historial.append(
        f"+{cant} pts - {motivo}"
    )

# ===== TAREAS =====
TAREAS = {
    "Matemáticas": "Problemas con procedimiento.",
    "Comunicación": "Texto y redaccion.",
    "Arte y Cultura": "Investigar y dibujar.",
    "Inglés": "Vocabulario y oraciones.",
    "Competencias Digitales para la Industria": "Caso de empresa.",
    "Introducción a las Tecnologías": "Que es y ejemplos.",
    "Física y Química": "Experimento y problemas.",
    "Programación": "Codigo y retos.",
}

# ===== VIDEOS DENTRO =====
VIDEOS = {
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

def crear_pdf(nombre, curso, programa, nivel, tema, tarea, cant):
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
        0, 8, f"Curso: {curso} - {programa}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.cell(
        0, 8, f"Tema: {tema} - Cantidad: {cant}",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(
        0, 10, "TU TAREA",
        new_x="LMARGIN", new_y="NEXT"
    )
    pdf.set_font("Helvetica", "", 11)
    limpio = tarea.encode(
        "latin-1", "ignore"
    ).decode("latin-1")
    pdf.multi_cell(0, 7, limpio)
    return bytes(pdf.output())

def leer_pdf(archivo):
    try:
        r = PyPDF2.PdfReader(archivo)
        t = ""
        for p in r.pages:
            t += (p.extract_text() or "") + "\n"
        return t[:6000]
    except:
        return "No se pudo leer"

if "puntos" not in st.session_state:
    st.session_state.puntos = 0
    st.session_state.medallas = []
    st.session_state.racha = 0
    st.session_state.tareas_hechas = 0
    st.session_state.historial = []

st.title("🎮 TUTOR IA - APRENDE JUGANDO")

nombre = st.text_input("Como te llamas?", value=datos_guardados.get("nombre", ""), placeholder="Escribe tu nombre")

if not nombre:
    nombre = "amigo"
else:
    st.success("Hola " + nombre)
pts = st.session_state.puntos
niv = nivel_actual(pts)
prox = prox_nivel(pts)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Puntos", pts)
c2.metric("Nivel", niv[1])
c3.metric("Racha", st.session_state.racha)
c4.metric("Tareas", st.session_state.tareas_hechas)
if prox:
    st.progress(pts / prox[0])
if nombre:
    st.session_state.nombre_guardado = nombre
    guardar_datos()
if datos_guardados.get("ultima_clase"):
    with st.expander("Ver tu clase anterior"):
        st.write(datos_guardados.get("ultima_clase"))
    st.write("Te faltan puntos para el siguiente nivel")

try:
    API_KEY = st.secrets["GROQ_API_KEY"]
except:
    API_KEY = ""
if not API_KEY:
    API_KEY = st.sidebar.text_input("Ingresa tu API KEY de Groq", type="password")

curso = st.selectbox("Elige tu curso", list(TAREAS.keys()))
programa = st.selectbox("Elige tu programa", ["SENATI", "SENA", "CETPRO", "Otro"])
nivel = st.selectbox("Elige tu nivel", ["Basico", "Intermedio", "Avanzado"])
tema = st.text_input("Que tema quieres aprender hoy?", "Fracciones")
cant = st.slider("Cuantos ejercicios?", 3, 10, 5)
if "clase_activa" not in st.session_state:
    st.session_state.clase_activa = False

if st.button("Iniciar Clase"):
    st.session_state.clase_activa = True
    st.session_state.chat = []
    cont = generar_contenido(API_KEY, curso, nivel, tema, cant)
    st.session_state.contenido = cont
    st.success("Clase iniciada")
    saludo = "Hola " + nombre + ", hoy vamos a aprender " + tema + ". Te explico: " + cont[:500]
    au = texto_a_audio(API_KEY, saludo)
    if au:
        st.audio(au, autoplay=True)

if st.session_state.clase_activa:
    st.subheader("Habla con tu tutor")
    st.write("Pulsa el microfono, di Hola Tutor y suelta")
    audio = st.audio_input("Graba tu voz")
    texto = ""
    if audio is not None:
        with open("voz.wav", "wb") as f:
            f.write(audio.getbuffer())
        texto = voz_a_texto(API_KEY, "voz.wav")
        st.write("Dijiste: " + texto)
    texto_escrito = st.text_input("O escribelo aqui")
    if texto_escrito:
        texto = texto_escrito
    if texto:
        resp = responder_tutor(API_KEY, texto, st.session_state.get("contenido", ""))
        st.write("Tutor: " + resp)
        au = texto_a_audio(API_KEY, resp)
        if au:
            st.audio(au)
    if st.session_state.get("contenido"):
        st.subheader("Tu clase de hoy")
        st.write(st.session_state.contenido)
    # --- VIDEOS QUE COMPLEMENTAN AL TUTOR IA ---
    st.markdown("---")
    st.subheader("🎬 Videos para entender mejor")

    curso = st.session_state.get("curso", "Matemáticas")
    tema = st.session_state.get("tema", "")
    nivel = st.session_state.get("nivel", "Secundaria")

    if curso == "Matemáticas":
        q1 = f"{tema} explicación fácil matemáticas {nivel}"
        q2 = f"{tema} ejercicios resueltos paso a paso"
        q3 = f"{tema} ejemplos fáciles"
    elif curso == "Comunicación":
        q1 = f"{tema} comunicación explicación fácil {nivel}"
        q2 = f"{tema} ejemplos comunicación"
        q3 = f"{tema} resumen fácil"
    elif curso in ["Ciencia", "Ciencias", "Ciencia y Tecnología"]:
        q1 = f"{tema} ciencia experimento explicación {nivel}"
        q2 = f"{tema} ejemplos ciencia fácil"
        q3 = f"{tema} experimento casero"
    elif curso == "Historia":
        q1 = f"{tema} historia explicación fácil"
        q2 = f"{tema} resumen historia"
        q3 = f"{tema} documental corto"
    elif curso == "Inglés":
        q1 = f"{tema} inglés explicación fácil"
        q2 = f"{tema} inglés ejemplos"
        q3 = f"{tema} inglés pronunciación"
    else:
        q1 = f"{curso} {tema} explicación fácil {nivel}"
        q2 = f"{curso} {tema} ejercicios resueltos"
        q3 = f"{curso} {tema} ejemplos"

    st.write(f"Videos para **{curso} - {tema} - {nivel}**")

    import streamlit.components.v1 as components
    import urllib.parse

        

       st.markdown("**1. Explicación del tema**"); b1 = urllib.parse.quote_plus(q1); components.iframe(f"https://www.youtube.com/embed?listType=search&list={b1}", height=315); st.link_button(f"Ver mas videos: {q1}", f"https://www.youtube.com/results?search_query={b1}")
st.markdown("**2. Ejercicios resueltos / Ejemplos**"); b2 = urllib.parse.quote_plus(q2); components.iframe(f"https://www.youtube.com/embed?listType=search&list={b2}", height=315); st.link_button(f"Ver mas videos: {q2}", f"https://www.youtube.com/results?search_query={b2}")
st.markdown("**3. Mas ejemplos / Resumen**"); b3 = urllib.parse.quote_plus(q3); components.iframe(f"https://www.youtube.com/embed?listType=search&list={b3}", height=315); st.link_button(f"Ver mas videos: {q3}", f"https://www.youtube.com/results?search_query={b3}")
# --- TAREA PARA RESOLVER ---
if "clase" in st.session_state:
    st.markdown("---")
    st.subheader("📝 Tarea para resolver")

    curso = st.session_state.get("curso", "Matemáticas")
    tema = st.session_state.get("tema", "")
    cantidad = st.session_state.get("cantidad_ejercicios", 5)

    # 1. Subir imagen o PDF de tu tarea
    st.markdown("**1. Sube tu tarea (foto o PDF)**")
    archivo = st.file_uploader("Sube imagen o PDF", type=["png", "jpg", "jpeg", "pdf"], key="archivo_tarea")
    if archivo is not None:
        if archivo.type == "application/pdf":
            st.success(f"PDF subido: {archivo.name}")
            st.download_button("Ver / Descargar PDF", archivo.getvalue(), file_name=archivo.name)
        else:
            st.image(archivo, caption=f"Imagen subida: {archivo.name}", width=300)
            st.success("Imagen subida correctamente ✅")

    st.markdown("---")
    st.markdown("**2. Responde cada ejercicio**")

    # Interfaz que se adapta según el curso
    if curso == "Matemáticas":
        st.write("Marca la alternativa correcta o escribe el número.")
    elif curso == "Comunicación":
        st.write("Marca la alternativa y escribe tu respuesta con tus palabras.")
    else:
        st.write("Marca la alternativa y explica tu respuesta.")

    for i in range(1, cantidad + 1):
        st.markdown(f"### Ejercicio {i} - {tema}")
        
        # Alternativas A B C D
        alternativa = st.radio(
            f"Marca la alternativa correcta {i}",
            ["A", "B", "C", "D"],
            key=f"alt_{i}",
            horizontal=True
        )
        
        # Escribir alternativa A,B,C,D con su texto
        col1, col2 = st.columns(2)
        with col1:
            st.text_input(f"Alternativa A {i}", key=f"a_{i}", placeholder="Escribe opción A")
            st.text_input(f"Alternativa B {i}", key=f"b_{i}", placeholder="Escribe opción B")
        with col2:
            st.text_input(f"Alternativa C {i}", key=f"c_{i}", placeholder="Escribe opción C")
            st.text_input(f"Alternativa D {i}", key=f"d_{i}", placeholder="Escribe opción D")

        # Respuesta escrita
        if curso == "Matemáticas":
            st.number_input(f"Tu respuesta numérica {i}", key=f"tarea_{i}", step=0.1)
        else:
            st.text_area(f"Tu respuesta escrita {i}", key=f"tarea_{i}", height=80)

        # Subir foto de tu resolución por ejercicio
        st.file_uploader(f"Sube foto de tu procedimiento {i} (opcional)", type=["png", "jpg", "jpeg", "pdf"], key=f"foto_{i}")
        st.markdown("---")

    if st.button("Entregar tarea ✅", key="entregar_tarea"):
        st.success("¡Tarea entregada! Tu tutor la va a revisar.")
        st.balloons()