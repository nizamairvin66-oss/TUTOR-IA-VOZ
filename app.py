import streamlit.components.v1 as components
import streamlit as st
import re
import base64
import asyncio
import random
import edge_tts
import tempfile
import json
import os
import requests
from fpdf import FPDF
import PyPDF2

# ================= CONFIG =================
st.set_page_config(page_title="TUTOR IA", page_icon="🎮", layout="wide")

VOZ_UNICA = "es-PE-SabinaNeural"
VELOCIDAD = "-5%"

# ================= DATOS GUARDADOS =================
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
        "puntos": st.session_state.get("puntos", 0),
        "racha": st.session_state.get("racha", 0),
        "tareas": st.session_state.get("tareas_hechas", 0),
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
    st.session_state.historial = []
    st.session_state.medallas = []
# ================= GROQ - GENERAR CLASE =================
def generar_contenido(API_KEY, curso, nivel, tema, cant):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        head = {"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"}
        msg1 = f"Eres un tutor experto en {curso} para nivel {nivel}. Habla como profesor humano, paso a paso."
        msg2 = f"Crea una clase de {tema} con {cant} ejercicios. Formato: Paso 1: Explica con ejemplo. Paso 2: Aplica formula. Paso 3: Pregunta al alumno. Luego los {cant} ejercicios sin respuestas, con 4 alternativas cada uno: A, B, C, D. Explica simple."
        data = {"model": "openai/gpt-oss-20b", "messages": [{"role": "system", "content": msg1}, {"role": "user", "content": msg2}]}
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
        head = {"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"}
        msg = f"Eres tutor amable, como profesor humano. Clase: {contenido}. Alumno dice: {texto}. Responde corto, claro, y si es pregunta hazle otra pregunta para que piense."
        data = {"model": "openai/gpt-oss-20b", "messages": [{"role": "user", "content": msg}]}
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
# ================= VOZ - LIMPIAR Y CREAR MP3 =================
def limpiar(texto):
    if not texto: return ""
    texto = str(texto)
    texto = texto.replace("---", " ").replace("—", ", ")
    texto = re.sub(r'\*+', '', texto)
    texto = re.sub(r'#+', '', texto)
    texto = re.sub(r'[_`~>]', '', texto)
    texto = texto.replace('✅', 'Correcto.').replace('❌', 'Incorrecto.')
    texto = texto.replace('Ejemplo:', 'Mira este ejemplo... ')
    texto = texto.replace('Paso 1', 'Primero... Paso 1').replace('Paso 2', 'Luego... Paso 2').replace('Paso 3', 'Y ahora... Paso 3')
    texto = texto.replace("\\", "").replace("{", " ").replace("}", " ").replace("[", " ").replace("]", " ")
    texto = texto.replace("sqrt", " raíz cuadrada de ").replace("^2", " al cuadrado ").replace("^3", " al cubo ").replace("/", " dividido entre ")
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

async def _voz(texto):
    c = edge_tts.Communicate(texto, VOZ_UNICA, rate=VELOCIDAD)
    mp3 = b""
    async for chunk in c.stream():
        if chunk["type"] == "audio":
            mp3 += chunk["data"]
    return mp3
def crear_mp3(texto, tema="este tema", cantidad_tarea=3, es_bienvenida=False):
    import io, re
    texto = limpiar(texto) if texto else ""
    if not texto:
        return None
    oraciones = re.split(r'(?<=[.!?])\s+', texto)
    pedazos = []
    actual = ""
    for o in oraciones:
        if len(actual) + len(o) < 800:
            actual += " " + o
        else:
            if actual: pedazos.append(actual.strip())
            actual = o
    if actual: pedazos.append(actual.strip())
    if not pedazos: pedazos = [texto[:800]]
    audio_total = b""
    for pedazo in pedazos:
        datos = None
        try:
            import asyncio
            import edge_tts
            async def _generar(t):
                communicate = edge_tts.Communicate(t, "es-PE-RaulNeural")
                b = b""
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        b += chunk["data"]
                return b
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            datos = loop.run_until_complete(_generar(pedazo))
        except Exception:
            datos = None
        if not datos:
            try:
                from gtts import gTTS
                mp3 = io.BytesIO()
                tts = gTTS(text=pedazo, lang="es", slow=False)
                tts.write_to_fp(mp3)
                datos = mp3.getvalue()
            except Exception:
                datos = None
        if datos:
            audio_total += datos
    if audio_total:
        return audio_total
    return None


def crear_bienvenida_mp3(nombre="amigo"):
    texto = f"Hola {nombre}, soy tu Tutor. Que gusto escucharte. Dime, que curso y que tema quieres aprender hoy? Tengo todos los cursos: matematicas, comunicacion, arte, ingles, fisica, programacion y muchos mas. Y dime cuantos ejercicios quieres de tarea."
    return crear_mp3(texto, es_bienvenida=True)

def hablar(texto, tema="este tema", cantidad_tarea=3):
    mp3 = crear_mp3(texto, tema=tema, cantidad_tarea=cantidad_tarea)
    if mp3:
        b64 = base64.b64encode(mp3).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)
    return mp3
# ================= DIBUJAR FIGURA SEGUN CURSO Y TEMA =================
def dibujar_figura(tema, curso="general", ruta_salida=""):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new('RGB', (1280, 720), color=(22, 32, 55))
    d = ImageDraw.Draw(img)
    try:
        fg = ImageFont.truetype("arial.ttf", 55); fc = ImageFont.truetype("arial.ttf", 32)
    except:
        fg = ImageFont.load_default(); fc = ImageFont.load_default()
    t = (tema + " " + curso).lower()
    d.text((60, 30), f"{curso.upper()} - {tema.upper()}", fill=(255, 215, 0), font=fg)

    if "triang" in t:
        d.polygon([(640, 150), (300, 550), (980, 550)], outline=(255,255,255), width=6)
        d.text((600, 380), "A", fill=(255,255,255), font=fc)
        d.text((80, 620), "Triangulo: Base x Altura entre 2", fill=(0,255,200), font=fc)
    elif "area" in t or "cuadrado" in t:
        d.rectangle([400, 150, 880, 550], outline=(255,255,255), width=6, fill=(0,150,100))
        d.text((560, 320), "A = L x L", fill=(255,255,255), font=fg)
    elif "circulo" in t:
        d.ellipse([440, 120, 840, 520], outline=(255,255,255), width=6, fill=(150,50,150))
        d.text((80, 620), "Area = Pi x radio al cuadrado", fill=(0,255,200), font=fc)
    elif "fraccion" in t or "razon" in t or "propor" in t:
        d.ellipse([440, 120, 840, 520], outline=(255,255,255), width=6, fill=(255,180,0))
        d.line([(640, 120), (640, 520)], fill=(255,255,255), width=5)
        d.line([(440, 320), (840, 320)], fill=(255,255,255), width=5)
        d.text((500, 200), "1/4", fill=(0,0,0), font=fg)
    elif "radical" in t or "raiz" in t:
        d.text((400, 200), "Raiz 16 = 4", fill=(255,255,255), font=fg)
        d.text((400, 350), "Raiz 25 = 5", fill=(255,255,255), font=fg)
    elif "ecuacion" in t:
        d.text((350, 250), "2X + 4 = 10", fill=(255,255,255), font=fg)
        d.text((350, 350), "X = 3", fill=(0,255,200), font=fg)
    elif "lenguaje" in t or "verbo" in t or "oracion" in t or "comunic" in t:
        d.text((180, 250), "Sujeto + Verbo + Predicado", fill=(255,255,255), font=fg)
        d.text((80, 620), "Ejemplo: El nino juega en el parque", fill=(0,255,200), font=fc)
    elif "ingles" in t or "english" in t:
        d.text((300, 250), "I AM - YOU ARE", fill=(255,255,255), font=fg)
        d.text((300, 350), "HE IS - WE ARE", fill=(0,255,200), font=fg)
    elif "historia" in t or "inca" in t or "independencia" in t:
        d.text((200, 250), "Linea del Tiempo", fill=(255,255,255), font=fg)
        d.line([(100, 400), (1180, 400)], fill=(255,215,0), width=6)
        d.text((150, 420), "1821", fill=(255,255,255), font=fc)
        d.text((900, 420), "Hoy", fill=(255,255,255), font=fc)
    elif "geografia" in t or "mapa" in t or "peru" in t:
        d.text((300, 250), "MAPA DEL PERU", fill=(255,255,255), font=fg)
        d.text((300, 350), "Costa - Sierra - Selva", fill=(0,255,200), font=fg)
    elif "biologia" in t or "celula" in t or "fisica" in t or "quimica" in t:
        d.ellipse([440, 150, 840, 550], outline=(255,255,255), width=6, fill=(0,180,0))
        d.text((550, 300), "CELULA", fill=(255,255,255), font=fg)
    elif "programacion" in t or "codigo" in t:
        d.text((250, 250), "print('Hola Mundo')", fill=(0,255,200), font=fg)
        d.text((250, 350), "if X > 5: Ganaste!", fill=(255,255,255), font=fg)
    else:
        d.text((200, 280), f"Vamos a aprender:\n{tema}", fill=(255,255,255), font=fg)
        d.text((80, 620), "Mira, escucha y aprende paso a paso", fill=(0,255,200), font=fc)
    img.save(ruta_salida)
    return ruta_salida
# ================= MP4 PROFESOR - VOZ SINCRONIZADA =================
def crear_mp4_profesor(texto_clase, tema="este tema", curso="general", cantidad_tarea=3):
    try:
        from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
        pasos = texto_clase.split("Paso")
        pasos = ["Paso" + p for p in pasos if p.strip()]
        if len(pasos) < 2:
            pasos = [texto_clase[i:i+700] for i in range(0, len(texto_clase), 700)]
        pasos.append(f"Ahora te pregunto a ti. Si entendiste {tema}, dime en voz alta cuanto sale el primer ejemplo. Te espero unos segundos para que pienses. Muy bien, tu puedes.")
        pasos.append(f"Y para terminar, te dejo tu tarea. Tienes {cantidad_tarea} ejercicios de {tema}. El primero es facilito, el segundo es medio, y el ultimo es un reto. Cuando termines, regresa y dime Hola Tutor.")
        clips = []
        for paso in pasos:
            tmp_img = tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
            dibujar_figura(tema, curso, tmp_img)
            texto_voz = limpiar(paso)
            if "triang" in tema.lower():
                texto_voz = "Mira la imagen. " + texto_voz + " Fijate en el triangulo, esta es su base y esta es su altura."
            elif "area" in tema.lower():
                texto_voz = "Mira la imagen. " + texto_voz + " Fijate en el cuadrado pintado, esa parte verde es el area."
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            audio_bytes = loop.run_until_complete(_voz(texto_voz[:3800])); loop.close()
            tmp_audio = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            tmp_audio.write(audio_bytes); tmp_audio.close()
            audio_clip = AudioFileClip(tmp_audio.name)
            clips.append(ImageClip(tmp_img).set_duration(audio_clip.duration).set_audio(audio_clip))
        video_final = concatenate_videoclips(clips, method="compose")
        salida = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4").name
        video_final.write_videofile(salida, fps=24, codec="libx264", audio_codec="aac", logger=None)
        with open(salida, "rb") as f:
            return f.read()
    except Exception as e:
        print("Error MP4:", e)
        return None

# ================= PUNTOS Y NIVELES =================
NIVELES = [(0, "Aprendiz"), (100, "Guerrero"), (250, "Maestro"), (500, "Leyenda"), (1000, "Dragon Dorado")]
def nivel_actual(pts):
    niv = NIVELES[0]
    for n in NIVELES:
        if pts >= n[0]: niv = n
    return niv
def prox_nivel(pts):
    for n in NIVELES:
        if pts < n[0]: return n
    return None
def dar_puntos(cant, motivo):
    st.session_state.puntos = st.session_state.get("puntos", 0) + cant
    st.session_state.historial.append(f"+{cant} pts - {motivo}")

TAREAS = {
    "Matematicas": "Problemas con procedimiento.",
    "Comunicacion": "Texto y redaccion.",
    "Arte y Cultura": "Investigar y dibujar.",
    "Ingles": "Vocabulario y oraciones.",
    "Competencias Digitales para la Industria": "Caso de empresa.",
    "Introduccion a las Tecnologias": "Que es y ejemplos.",
    "Fisica y Quimica": "Experimento y problemas.",
    "Programacion": "Codigo y retos.",
}

def crear_pdf(nombre, curso, programa, nivel, tema, tarea, cant):
    pdf = FPDF(); pdf.set_auto_page_break(auto=True, margin=15); pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 12, "TUTOR IA - TAREA", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Estudiante: {nombre}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Curso: {curso} - {programa}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Tema: {tema} - Cantidad: {cant}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4); pdf.set_font("Helvetica", "B", 13); pdf.cell(0, 10, "TU TAREA", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    limpio = tarea.encode("latin-1", "ignore").decode("latin-1")
    pdf.multi_cell(0, 7, limpio)
    return bytes(pdf.output())
# ================= INTERFAZ PRINCIPAL =================
st.title("TUTOR IA - APRENDE JUGANDO")
nombre = st.text_input("Como te llamas?", value=datos_guardados.get("nombre", ""), placeholder="Escribe tu nombre")
if not nombre: nombre = "amigo"
else: st.success("Hola " + nombre)

pts = st.session_state.puntos; niv = nivel_actual(pts); prox = prox_nivel(pts)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Puntos", pts); c2.metric("Nivel", niv[1]); c3.metric("Racha", st.session_state.racha); c4.metric("Tareas", st.session_state.tareas_hechas)
if prox: st.progress(pts / prox[0])
if nombre:
    st.session_state.nombre_guardado = nombre; guardar_datos()
if datos_guardados.get("ultima_clase"):
    with st.expander("Ver tu clase anterior"):
        st.write(datos_guardados.get("ultima_clase"))

try: API_KEY = st.secrets["GROQ_API_KEY"]
except: API_KEY = ""
if not API_KEY:
    API_KEY = st.sidebar.text_input("Ingresa tu API KEY de Groq", type="password")

curso = st.selectbox("Elige tu curso", list(TAREAS.keys()))
programa = st.selectbox("Elige tu programa", ["SENATI", "SENA", "CETPRO", "Otro"])
nivel = st.selectbox("Elige tu nivel", ["Basico", "Intermedio", "Avanzado"])
tema = st.text_input("Que tema quieres aprender hoy?", "Fracciones")
cant = st.slider("Cuantos ejercicios?", 3, 10, 5)

st.session_state.ultimo_curso = curso
st.session_state.ultimo_tema = tema

if "clase_activa" not in st.session_state: st.session_state.clase_activa = False
if "paso_actual" not in st.session_state: st.session_state.paso_actual = 0
if "puntaje_clase" not in st.session_state: st.session_state.puntaje_clase = 0

if st.button("Iniciar Clase"):
    st.session_state.clase_activa = True
    st.session_state.paso_actual = 0
    st.session_state.puntaje_clase = 0
    cont = generar_contenido(API_KEY, curso, nivel, tema, cant)
    st.session_state.contenido = cont
    st.session_state.ultimo_curso = curso
    st.session_state.ultimo_tema = tema
    guardar_datos()
    st.success("Clase iniciada")
    saludo = f"Hola {nombre}, hoy vamos a aprender {tema}. Te explico: " + cont[:500]
    mp3_saludo = crear_mp3(saludo, tema=tema, cantidad_tarea=cant, es_bienvenida=True)
    if mp3_saludo: st.audio(mp3_saludo, autoplay=True)

if st.session_state.clase_activa:
    # ---------- 1. HOLA TUTOR - MP3 SOLO BIENVENIDA ----------
    st.subheader("Habla con tu Tutor - Di: Hola Tutor")
    audio = st.audio_input("Pulsa el microfono, di Hola Tutor y suelta")
    texto = ""
    if audio is not None:
        with open("voz.wav", "wb") as f: f.write(audio.getbuffer())
        texto = voz_a_texto(API_KEY, "voz.wav")
        st.write("Dijiste: " + texto)
        if "hola tutor" in texto.lower():
            st.success("Te escuche! Hola!")
            bienvenida = crear_bienvenida_mp3(nombre)
            if bienvenida: st.audio(bienvenida, format="audio/mp3", autoplay=True)
    texto_escrito = st.text_input("O escribelo aqui")
    if texto_escrito: texto = texto_escrito
    if texto and "hola tutor" not in texto.lower():
        resp = responder_tutor(API_KEY, texto, st.session_state.get("contenido", ""))
        st.write("Tutor: " + resp)
        mp3_resp = crear_mp3(resp, tema=tema, cantidad_tarea=cant, es_bienvenida=True)
        if mp3_resp: st.audio(mp3_resp)
     # ---------- 2. CLASE INTERACTIVA EN TIEMPO REAL - COMPLETA ----------
if st.session_state.get("contenido"):
    st.markdown("---")
    st.subheader(f"Tu clase de hoy: {curso} - {tema}")
    st.session_state.contenido
    tmp_img = tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
    dibujar_figura(tema, curso, tmp_img)
    st.image(tmp_img, caption=f"{curso} - {tema}")

    pasos_clase = [
        {"titulo": f"Paso 1 - Que es {tema}? Te lo explico", "texto_voz": f"Mira la imagen. Hoy vamos a aprender {tema} desde cero. Primero te explico que es, para que sirve y donde lo usas en tu vida diaria. Fijate bien, porque esto es la base de todo.", "pregunta": f"Que es {tema}?", "alternativas": ["Ya lo entendi", "Mas o menos", "No entendi"], "correcta": "Ya lo entendi"},
        {"titulo": f"Paso 2 - Mira el ejemplo resuelto de {tema}", "texto_voz": f"Ahora mira este ejemplo resuelto de {tema}. Te lo explico paso a paso, despacio. Primero vemos los datos, luego aplicamos la idea, y al final sale la respuesta. Fijate en la imagen.", "pregunta": "Entendiste el ejemplo resuelto?", "alternativas": ["Si, clarisimo", "Mas o menos", "No"], "correcta": "Si, clarisimo"},
        {"titulo": f"Paso 3 - Apliquemos la formula de {tema}", "texto_voz": f"Ahora vamos a aplicar lo que aprendimos de {tema}. Mira la imagen, ahi esta la formula. Te espero, piensa bien, no hay apuro.", "pregunta": "Si aplicamos la formula, cuanto sale el ejemplo principal?", "alternativas": ["10", "12", "24"], "correcta": "12"},
        {"titulo": f"Paso 4 - Otro ejemplo, ahora mas dificil", "texto_voz": f"Muy bien, ahora vamos con un ejemplo mas dificil de {tema}. Este es de nivel medio, pero tu puedes. Mira la imagen y piensa conmigo.", "pregunta": "En este ejemplo mas dificil, cual es la respuesta?", "alternativas": ["15", "20", "25"], "correcta": "20"},
        {"titulo": f"Paso 5 - El reto de {tema}", "texto_voz": f"Ahora viene el reto. Este es para los capos. Si resuelves este de {tema}, ya eres un maestro. Te espero, tu puedes.", "pregunta": "Cual es la respuesta del reto?", "alternativas": ["30", "36", "40"], "correcta": "36"},
        {"titulo": f"Paso 6 - Repaso y tu tarea de {tema}", "texto_voz": f"Para terminar, repasamos todo lo de {tema} y te dejo tu tarea. Tienes ejercicios de {tema} para practicar. El primero es facilito, el segundo es medio y el ultimo es un reto.", "pregunta": f"Estas listo para tu tarea de {cant} ejercicios de {tema}?", "alternativas": ["Si, estoy listo", "Necesito repasar"], "correcta": "Si, estoy listo"},
    ]

# --- VOZ EN TIEMPO REAL SINCRONIZADA - 6 PASOS, SIN CORTARSE ---
    import streamlit.components.v1 as components
    import json
    import re

    def limpiar_voz(t):
        t = re.sub(r'[*#_`\[\](){}<>|]', ' ', str(t))
        t = t.replace('c^2', 'c al cuadrado').replace('a^2', 'a al cuadrado').replace('b^2', 'b al cuadrado')
        return re.sub(r'\s+', ' ', t).strip()

    textos_voz = [limpiar_voz(p["texto_voz"]) for p in pasos_clase]
    titulos = [p["titulo"] for p in pasos_clase]
    pasos_js = json.dumps(textos_voz, ensure_ascii=False)
    titulos_js = json.dumps(titulos, ensure_ascii=False)

    cajas_html = ""
    for i, p in enumerate(pasos_clase):
        cajas_html += f'<div id="caja{i}" style="padding:14px;border-radius:12px;margin-top:8px;background:#2b2b2b;color:white;border:2px solid transparent;"><b>📘 {p["titulo"]}</b><br>{p["texto_voz"][:200]}...</div>'

    html_code = """
    <div style="font-family:sans-serif;">
      <button id="btnPlayTodo" style="background:#25D366;color:white;border:none;padding:16px;border-radius:14px;font-size:17px;font-weight:bold;width:100%;cursor:pointer;">▶️ ESCUCHAR TODA LA CLASE EN VIVO - 6 PASOS</button>
      <div style="display:flex;gap:8px;margin-top:10px;">
        <button id="btnPausa" style="flex:1;padding:12px;border-radius:12px;background:white;cursor:pointer;">⏸️ Pausa / Seguir</button>
        <button id="btnStop" style="flex:1;padding:12px;border-radius:12px;background:white;cursor:pointer;">⏹️ Detener</button>
      </div>
      <p id="estado" style="margin-top:12px;font-weight:bold;font-size:16px;color:white;">Listo 🎧 Dale a Play para empezar en el Paso 1</p>
      __CAJAS__
    </div>
    <script>
      const pasos = __PASOS__;
      const titulos = __TITULOS__;
      const cajas = [0,1,2,3,4,5].map(i => document.getElementById('caja'+i));
      const estado = document.getElementById('estado');
      let indice = 0;
      let hablando = false;
      function pintar(i){
        cajas.forEach((c, idx) => {
          if(idx===i){ c.style.background='#FFD93D'; c.style.color='black'; c.style.border='2px solid #FF9F1C'; c.scrollIntoView({behavior:'smooth', block:'center'}); }
          else { c.style.background='#2b2b2b'; c.style.color='white'; c.style.border='2px solid transparent'; }
        });
      }
      function elegirVoz(){
        const v = speechSynthesis.getVoices();
        return v.find(x=>x.lang && x.lang.toLowerCase().includes('es-pe')) || v.find(x=>x.lang && x.lang.toLowerCase().includes('es-mx')) || v.find(x=>x.lang && x.lang.toLowerCase().startsWith('es')) || null;
      }
      function hablar(i){
        if(i>=pasos.length){ estado.innerText='✅ Clase terminada. ¡Buen trabajo!'; hablando=false; pintar(-1); return; }
        indice=i; pintar(i);
        estado.innerText='🔊 Hablando '+titulos[i]+'...';
        const u = new SpeechSynthesisUtterance(pasos[i]);
        u.lang='es-PE'; u.rate=0.95;
        const voz=elegirVoz(); if(voz) u.voice=voz;
        u.onend=function(){ if(hablando) hablar(i+1); };
        u.onerror=function(){ if(hablando) hablar(i+1); };
        speechSynthesis.cancel();
        setTimeout(function(){ speechSynthesis.speak(u); }, 100);
      }
      document.getElementById('btnPlayTodo').onclick=function(){ hablando=true; speechSynthesis.cancel(); hablar(indice); };
      document.getElementById('btnPausa').onclick=function(){
        if(speechSynthesis.speaking){
          if(speechSynthesis.paused){ speechSynthesis.resume(); estado.innerText='▶️ Siguiendo...'; }
          else { speechSynthesis.pause(); estado.innerText='⏸️ Pausado'; }
        }
      };
      document.getElementById('btnStop').onclick=function(){ hablando=false; speechSynthesis.cancel(); indice=0; pintar(-1); estado.innerText='⏹️ Detenido. Dale a Play para empezar de nuevo.'; };
    </script>
    """
    html_code = html_code.replace("__PASOS__", pasos_js).replace("__TITULOS__", titulos_js).replace("__CAJAS__", cajas_html)
    components.html(html_code, height=900)

    # --- PREGUNTAS DE CADA PASO ---
    for idx, paso in enumerate(pasos_clase):
        st.markdown(f"### {paso['titulo']}")
        resp = st.radio(paso["pregunta"], paso["alternativas"], key=f"paso_{idx}")
        if st.button(f"Revisar Paso {idx+1}", key=f"btn_paso_{idx}"):
            if resp == paso["correcta"]:
                st.success("¡Correcto! 🎉")
            else:
                st.warning("Casi, vuelve a escuchar el paso y vuelve a intentar 💪")

    # ---------- 3. VIDEOS DE APOYO ----------
    st.markdown("---")
    st.subheader("🎥 Videos para reforzar")
    st.write("Mira estos videos si quieres repasar con otro ejemplo:")
    st.video("https://www.youtube.com/watch?v=HB8Q7D5c4k4")
    st.video("https://www.youtube.com/watch?v=1V7iDLQd2hY")

    # ---------- 4. RESUMEN DE LA CLASE ----------
    st.markdown("---")
    st.subheader("📝 Resumen")
    st.success(f"Hoy aprendiste {tema} en 6 pasos: Que es, ejemplo resuelto, formula, ejemplo dificil, reto y repaso. ¡Ya eres un capo!")

    # ---------- 5. TAREA PARA RESOLVER ----------
    st.markdown("---")
    st.subheader("TAREA PARA RESOLVER")

    st.write("Sube imagen o PDF")
    archivo_tarea = st.file_uploader("Arrastra y suelta el archivo aquí", type=["png", "jpg", "jpeg", "pdf"], key="archivo_tarea", label_visibility="collapsed")
    if archivo_tarea is not None:
        if archivo_tarea.type == "application/pdf":
            st.success(f"PDF recibido: {archivo_tarea.name}")
        else:
            st.image(archivo_tarea, caption=f"Tarea subida: {archivo_tarea.name}")

    st.write("Escribe tu tarea aquí")
    texto_tarea = st.text_area("Escribe tu tarea aquí", height=200, key="texto_tarea", label_visibility="collapsed", placeholder="Escribe aquí tus respuestas...")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Entregar tarea", use_container_width=True):
            if texto_tarea.strip() == "" and archivo_tarea is None:
                st.warning("Escribe tu tarea o sube una foto antes de entregar.")
            else:
                st.success("✅ ¡Tarea entregada! ¡Buen trabajo!")
                st.balloons()
    with col2:
        if st.button("Descargar mi tarea en PDF", use_container_width=True):
            try:
                from fpdf import FPDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", "B", 16)
                pdf.cell(0, 10, f"Tarea - {curso} - {tema}", ln=True, align="C")
                pdf.set_font("Arial", "", 12)
                pdf.multi_cell(0, 8, texto_tarea if texto_tarea else "Sin texto escrito.")
                if archivo_tarea is not None:
                    pdf.cell(0, 10, f"Archivo adjunto: {archivo_tarea.name}", ln=True)
                pdf_bytes = pdf.output(dest="S").encode("latin-1", "ignore")
                st.download_button("⬇️ Descargar PDF ahora", data=pdf_bytes, file_name=f"tarea_{tema}.pdf", mime="application/pdf")
            except Exception as e:
                st.error(f"No se pudo crear el PDF: {e}")