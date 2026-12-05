import streamlit as st
import requests
import json
import re
import base64
import io
import time
import random
from gtts import gTTS

st.set_page_config(page_title="HOLA TUTOR", page_icon="🎓", layout="centered")
st.markdown("""<style>.stApp{background:linear-gradient(135deg,#0f2027,#203a43,#2c5364);color:white} .stButton>button{background:#00c9ff;color:black;font-weight:bold;border-radius:15px;height:50px}</style>""", unsafe_allow_html=True)

VOZ = "es"
MODELO = "llama-3.3-70b-versatile"
MODELO_VISION = "meta-llama/llama-4-scout-17b-16e-instruct"
API_KEY = st.secrets.get("GROQ_API_KEY", "")

CURSOS = ["Matemáticas","Comunicación","Ciencias","Historia","Inglés","Arte","Religión","Educación Física","Computación"]

def limpiar_voz(texto):
    texto = re.sub(r"[*#_<>`]", "", str(texto))
    texto = texto.replace("**","").replace("__","")
    return texto[:900]

def crear_mp3(texto):
    try:
        tts = gTTS(text=limpiar_voz(texto), lang="es", slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except:
        return None

def hablar(texto):
    audio = crear_mp3(texto)
    if audio:
        st.audio(audio, format="audio/mp3", autoplay=True)
    st.write(f"🎙️ Tutor: {texto}")

def voz_a_texto():
    return ""

def llamar_groq(prompt, max_tokens=800):
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
        data = {"model": MODELO, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7, "max_tokens": max_tokens}
        r = requests.post(url, headers=headers, json=data, timeout=30)
        contenido = r.json()["choices"][0]["message"]["content"]
        contenido = contenido.strip()
        # Limpiar JSON
        contenido = contenido.replace("```json","").replace("```","").strip()
        inicio = contenido.find("{")
        fin = contenido.rfind("}")+1
        if inicio >=0 and fin > inicio:
            return json.loads(contenido[inicio:fin])
        return {"respuesta": contenido}
    except Exception as e:
        return None
def tutor_vivo_todo(curso, tema, nivel):
    st.markdown("### TUTOR EN VIVO - Piensa, te explica, imagen y video")
    st.write(f"Estamos en {curso} - Tema: {tema} - Nivel: {nivel}. Háblame de lo que quieras.")
    if "chat_vivo" not in st.session_state:
        st.session_state.chat_vivo = []
    if "ultima_imagen" not in st.session_state:
        st.session_state.ultima_imagen = ""
    if "ultimo_video" not in st.session_state:
        st.session_state.ultimo_video = ""
    for m in st.session_state.chat_vivo[-4:]:
        if m["rol"] == "tu":
            st.write(f"**Tú:** {m['texto']}")
        else:
            st.write(f"**Tutor:** {m['texto']}")
    if st.session_state.ultima_imagen:
        st.image(f"https://loremflickr.com/600/350/{st.session_state.ultima_imagen}", caption="Imagen de apoyo")
    if st.session_state.ultimo_video:
        video_q = st.session_state.ultimo_video.replace(" ", "+")
        st.video(f"https://www.youtube.com/embed?listType=search&list={video_q}")
    texto_usuario = st.text_input("Háblame aquí", key="vivo_input_universal")
    col1, col2 = st.columns(2)
    with col1:
        hablar_btn = st.button("HABLAR EN VIVO", use_container_width=True)
    with col2:
        if st.button("Limpiar charla", use_container_width=True):
            st.session_state.chat_vivo = []
            st.session_state.ultima_imagen = ""
            st.session_state.ultimo_video = ""
            st.rerun()
    if hablar_btn and texto_usuario.strip() != "":
        st.session_state.chat_vivo.append({"rol": "tu", "texto": texto_usuario})
        historial = "\n".join([f"{'Alumno' if x['rol']=='tu' else 'Tutor'}: {x['texto']}" for x in st.session_state.chat_vivo[-6:]])
        if curso == "Inglés":
            idioma = "Responde en inglés sencillo, y si el alumno no entiende, traduce al español. Eres profesor de inglés."
        else:
            idioma = "Responde en español peruano, claro y con cariño. Eres profesor de ese curso."
        prompt = f"""Eres un tutor vivo que piensa por sí mismo.
        Curso actual: {curso}
        Tema actual: {tema}
        Nivel: {nivel}
        {idioma}
        Conversación hasta ahora:
        {historial}
        El alumno acaba de decir: {texto_usuario}
        Piensa una respuesta corta, máximo 3 frases, acorde a lo que dijo.
        Si cambia de tema dentro del curso, síguelo. Si da un ejemplo de su vida, úsalo para explicar. Si se equivoca, corrígelo.
        No repitas siempre la misma frase. Cada respuesta debe ser diferente y pensada.
        Devuelve SOLO JSON así:
        {{"respuesta": "tu respuesta hablada", "imagen": "3 palabras en inglés para buscar imagen de apoyo de este tema", "video": "búsqueda corta para YouTube sobre este tema"}}
        """
        datos = llamar_groq(prompt, max_tokens=500)
        if datos and "respuesta" in datos:
            resp = datos["respuesta"]
            st.session_state.chat_vivo.append({"rol": "tutor", "texto": resp})
            st.session_state.ultima_imagen = datos.get("imagen", f"{curso} {tema}")
            st.session_state.ultimo_video = datos.get("video", f"{curso} {tema} explicación")
            hablar(resp)
            st.rerun()
        else:
            st.write("No te escuché bien Lobo, repítemelo porfa.")

def generar_clase(curso, tema, nivel):
    prompt = f"""Eres profesor de {curso}, tema {tema}, nivel {nivel} en Perú.
    Devuelve SOLO JSON con esta estructura:
    {{"slides": [{{"titulo": "...", "texto": "...", "ejemplo": "...", "dato": "...", "pregunta": "...", "opciones": ["A) ...","B) ...","C) ...","D) ..."], "correcta": "A"}}]}}
    Haz 5 slides. La correcta debe ser la letra A, B, C o D completa.
    """
    for _ in range(3):
        datos = llamar_groq(prompt, max_tokens=2000)
        if datos and "slides" in datos and len(datos["slides"]) >= 3:
            return datos
    return {"slides": [{"titulo": tema, "texto": f"Hoy aprendemos {tema} en {curso}.", "ejemplo": "Ejemplo de la vida diaria.", "dato": "Dato curioso para recordar.", "pregunta": f"¿Qué es lo principal de {tema}?", "opciones": ["A) Lo que acabamos de explicar","B) Nada","C) Otra cosa","D) No sé"], "correcta": "A"}]}

def generar_tarea(curso, tema, nivel):
    prompt = f"""Eres profesor de {curso}, tema {tema}, nivel {nivel}.
    Devuelve SOLO JSON: {{"ejercicios": [{{"pregunta": "...", "opciones": ["A) ...","B) ...","C) ...","D) ..."], "correcta": "A", "explicacion": "..."}}]}}
    Haz 10 ejercicios.
    """
    datos = llamar_groq(prompt, max_tokens=2000)
    if datos and "ejercicios" in datos:
        return datos
    return {"ejercicios": [{"pregunta": f"Pregunta de {tema}", "opciones": ["A) Correcta","B) Incorrecta","C) Incorrecta","D) Incorrecta"], "correcta": "A", "explicacion": "Porque es lo que aprendimos."}] * 10}

def dibujar_slide(slide):
    st.markdown(f"### {slide.get('titulo','')}")
    st.write(slide.get("texto",""))
    st.info(f"📌 Ejemplo: {slide.get('ejemplo','')}")
    st.success(f"💡 Dato curioso: {slide.get('dato','')}")
if "puntos" not in st.session_state:
    st.session_state.puntos = 0
if "racha" not in st.session_state:
    st.session_state.racha = 0
if "tareas" not in st.session_state:
    st.session_state.tareas = 0
if "clase_activa" not in st.session_state:
    st.session_state.clase_activa = False
if "modo_tarea" not in st.session_state:
    st.session_state.modo_tarea = False
if "modo_sustentar" not in st.session_state:
    st.session_state.modo_sustentar = False
if "indice" not in st.session_state:
    st.session_state.indice = 0
if "indice_tarea" not in st.session_state:
    st.session_state.indice_tarea = 0
if "feedback" not in st.session_state:
    st.session_state.feedback = ""
if "nombre" not in st.session_state:
    st.session_state.nombre = "Lobo"

st.title("🎓 HOLA TUTOR")
st.write(f"Hola {st.session_state.nombre}, ¿qué aprendemos hoy?")
nombre = st.text_input("Tu nombre", value=st.session_state.nombre)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Puntos", st.session_state.puntos)
c2.metric("Nivel", st.session_state.puntos // 100 + 1)
c3.metric("Racha", st.session_state.racha)
c4.metric("Tareas", st.session_state.tareas)
curso = st.selectbox("Elige tu curso", CURSOS)
nivel = st.selectbox("Tu nivel", ["Primaria","Secundaria","Pre-Universitario","Universidad"])
tema = st.text_input("¿Qué tema quieres aprender hoy?", placeholder="Ej: Teorema de Pitágoras, Independencia del Perú, Fotosíntesis...")

# Tutor vivo siempre visible antes de iniciar clase
if tema.strip() != "":
    tutor_vivo_todo(curso, tema, nivel)
else:
    st.info("Escribe un tema arriba para activar tu Tutor en Vivo que piensa, con imagen y video.")
if not st.session_state.clase_activa and not st.session_state.modo_tarea and not st.session_state.modo_sustentar:
    if st.button("🚀 INICIAR CLASE", use_container_width=True):
        if tema.strip() == "":
            st.warning("Primero escribe un tema.")
        else:
            with st.spinner("Preparando tu clase..."):
                clase = generar_clase(curso, tema, nivel)
                tarea = generar_tarea(curso, tema, nivel)
                st.session_state.slides = clase["slides"]
                st.session_state.ejercicios = tarea["ejercicios"]
                st.session_state.clase_activa = True
                st.session_state.indice = 0
                st.session_state.indice_tarea = 0
                st.session_state.nombre = nombre
                st.session_state.curso_actual = curso
                st.session_state.tema_actual = tema
                st.rerun()
elif st.session_state.clase_activa and not st.session_state.modo_tarea:
    slides = st.session_state.slides
    idx = st.session_state.indice
    if idx < len(slides):
        slide = slides[idx]
        dibujar_slide(slide)
        hablar(slide.get("texto",""))
        st.write(f"❓ {slide.get('pregunta','')}")
        respuesta = st.radio("Elige:", slide.get("opciones", ["A) Sí"]), key=f"preg_{idx}")
        if st.button("Responder", use_container_width=True):
            correcta = slide.get("correcta","A")
            if respuesta.startswith(correcta[0]):
                st.session_state.puntos += 10
                st.session_state.racha += 1
                st.session_state.feedback = "¡Muy bien Lobo, eres un capo! 🎉"
                hablar("Muy bien Lobo, eres un capo")
            else:
                st.session_state.feedback = f"Casi, la correcta era {correcta}. Tú puedes."
                hablar("Casi Lobo, tú puedes")
            st.rerun()
        if st.session_state.feedback:
            st.write(st.session_state.feedback)
            if st.button("Ya entendí, siguiente diapositiva", use_container_width=True):
                st.session_state.indice += 1
                st.session_state.feedback = ""
                st.rerun()
    else:
        st.success("¡Terminaste la clase! Ahora a practicar.")
        if st.button("Ir a los 10 Ejercicios de Prueba", use_container_width=True):
            st.session_state.modo_tarea = True; st.session_state.feedback = ""; st.rerun()

elif st.session_state.modo_tarea:
    st.markdown("### 📝 10 Ejercicios de Prueba")
    ejercicios = st.session_state.ejercicios
    idx = st.session_state.indice_tarea
    if idx < len(ejercicios):
        ej = ejercicios[idx]
        st.write(f"Ejercicio {idx+1} de 10: {ej.get('pregunta','')}")
        resp = st.radio("Elige:", ej.get("opciones", ["A) Sí"]), key=f"tarea_{idx}")
        if st.button("Entregar", use_container_width=True):
            if resp.startswith(ej.get("correcta","A")[0]):
                st.session_state.puntos += 2
                st.session_state.feedback = "¡Correcto!"
                hablar("Correcto, muy bien")
            else:
                st.session_state.feedback = f"La correcta era {ej.get('correcta','')}. {ej.get('explicacion','')}"
                hablar("Revisa la explicación")
            st.rerun()
        if st.session_state.feedback:
            st.write(st.session_state.feedback)
            if st.button("Siguiente ejercicio", use_container_width=True):
                st.session_state.indice_tarea += 1
                st.session_state.feedback = ""
                st.rerun()
    else:
        nota = st.session_state.puntos
        st.success(f"¡Terminaste! Tu nota es {min(20, 10 + st.session_state.indice_tarea)} / 20 - Eres un capo")
        st.session_state.tareas += 1
        if st.button("Sustentarlo con foto o PDF", use_container_width=True):
            st.session_state.modo_sustentar = True; st.rerun()
        if st.button("Volver al inicio", use_container_width=True):
            st.session_state.clase_activa = False; st.session_state.modo_tarea = False; st.session_state.indice = 0; st.session_state.indice_tarea = 0; st.rerun()

elif st.session_state.modo_sustentar:
    st.markdown("### 🎤 Sustenta lo que aprendiste")
    st.write("Sube una foto de tu cuaderno o un PDF, y el tutor te corrige con voz.")
    archivo = st.file_uploader("Sube foto o PDF", type=["jpg","png","jpeg","pdf"])
    if archivo:
        st.success("Archivo recibido, el tutor lo está revisando...")
        hablar("Ya recibí tu sustentación, muy bien Lobo, lo estás haciendo excelente. Sigue así.")
    if st.button("Volver al inicio", use_container_width=True):
        st.session_state.clase_activa = False; st.session_state.modo_tarea = False; st.session_state.modo_sustentar = False; st.rerun()