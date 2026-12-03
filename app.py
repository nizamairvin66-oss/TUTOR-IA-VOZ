import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io
import speech_recognition as sr
import difflib
from pydub import AudioSegment

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Di: Hola Tutor y el tutor te escucha. Primero habla en ingles, luego en español.")

def es_curso_ingles(texto):
    texto = texto.lower()
    palabras = ["ingles", "inglés", "english", "verb", "present", "past", "vocabulary", "grammar"]
    return any(p in texto for p in palabras)

CLASES = {
    "Ingles Principiante - Verb to be": [
        ("Hello Irvin, welcome to your English class.", "Hola Irvin, bienvenido a tu clase de inglés."),
        ("Today we are going to learn the verb to be.", "Hoy vamos a aprender el verbo to be."),
        ("I am Irvin. I am happy.", "Yo soy Irvin. Yo estoy feliz."),
        ("You are my friend. You are smart.", "Tú eres mi amigo. Tú eres inteligente."),
        ("Now repeat with me: I am happy.", "Ahora repite conmigo: I am happy."),
    ],
    "Ingles Principiante - Presentaciones": [
        ("Hello, my name is Irvin. Nice to meet you.", "Hola, mi nombre es Irvin. Mucho gusto."),
        ("Where are you from? I am from Peru.", "¿De dónde eres? Yo soy de Perú."),
    ],
    "Ingles Intermedio - Rutinas": [
        ("Every morning, I wake up at six oclock.", "Cada mañana, me levanto a las seis en punto."),
        ("In the evening, I study English for one hour.", "En la noche, estudio inglés por una hora."),
    ],
    "Matematicas - Proporciones": [
        ("Hoy vamos a aprender proporciones.", "Hoy vamos a aprender proporciones."),
        ("Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles.", "Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles."),
        ("Para resolver, multiplicamos en cruz.", "Para resolver, multiplicamos en cruz."),
    ],
    "Matematicas - Fracciones": [
        ("Hoy vamos a aprender fracciones.", "Hoy vamos a aprender fracciones."),
        ("Un medio más un medio es igual a uno entero.", "Un medio más un medio es igual a uno entero."),
    ],
}

TRADUCCIONES = {
    "I am happy": "Yo estoy feliz",
    "I am Irvin": "Yo soy Irvin",
    "You are my friend": "Tu eres mi amigo",
    "Hello, my name is Irvin": "Hola, mi nombre es Irvin",
    "I am from Peru": "Yo soy de Peru",
    "I am smart": "Yo soy inteligente",
}

FRASES_PRONUNCIACION = list(TRADUCCIONES.keys())

st.divider()
nivel = st.selectbox("Elige tu curso ANTES de hablarle", list(CLASES.keys()))
tema_libre = st.text_input("O escribe un tema libre", "")
if tema_libre != "":
    titulo_para_detectar = tema_libre
else:
    titulo_para_detectar = nivel
es_ingles = es_curso_ingles(titulo_para_detectar)

if es_ingles:
    st.info("Curso de Inglés: Primero habla en Inglés, luego en Español para que sepas que dice.")
else:
    st.info("Otro curso: Solo Español")

with open("tutor.html", "r", encoding="utf-8") as f:
    html_code = f.read()
components.html(html_code, height=420)

def limpiar_para_voz(texto):
    texto = texto.replace("**", "").replace("*", "").replace("#", "").replace("_", "").replace("`", "").replace(">", "")
    texto = re.sub(r'\[.*?\]\(.*?\)', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

def texto_a_audio(texto, lang='es'):
    texto_limpio = limpiar_para_voz(texto)
    if not texto_limpio:
        texto_limpio = "Hola"
    tts = gTTS(text=texto_limpio, lang=lang, slow=False)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf

def audio_ingles_luego_espanol(texto_ingles, texto_espanol):
    buf_en = texto_a_audio(texto_ingles, lang='en')
    buf_es = texto_a_audio(texto_espanol, lang='es')
    audio_en = AudioSegment.from_file(buf_en, format="mp3")
    audio_es = AudioSegment.from_file(buf_es, format="mp3")
    pausa = AudioSegment.silent(duration=800)
    combinado = audio_en + pausa + audio_es
    buf_final = io.BytesIO()
    combinado.export(buf_final, format="mp3")
    buf_final.seek(0)
    return buf_final

def transcribir_audio(audio_bytes, idioma="es-ES"):
    r = sr.Recognizer()
    with open("temp_grabacion.wav", "wb") as f:
        f.write(audio_bytes.getvalue())
    with sr.AudioFile("temp_grabacion.wav") as source:
        audio = r.record(source)
    try:
        return r.recognize_google(audio, language=idioma)
    except Exception as e:
        return f"ERROR: {e}"

def evaluar_pronunciacion(dicho, esperado):
    dicho_limpio = dicho.lower().strip()
    esperado_limpio = esperado.lower().strip()
    similitud = difflib.SequenceMatcher(None, dicho_limpio, esperado_limpio).ratio()
    puntaje = int(similitud * 100)
    return puntaje, similitud

def iniciar_clase_desde_voz(texto_voz):
    t = texto_voz.lower()
    if "proporciones" in t:
        st.session_state.clase_actual = CLASES["Matematicas - Proporciones"]
        st.session_state.titulo_clase = "Matematicas - Proporciones"
        st.session_state.es_ingles_clase = False
        st.session_state.paso = 0
        return "Perfecto, vamos a aprender proporciones. Si dos lapiceros cuestan cuatro soles, cuatro lapiceros cuestan ocho soles. Iniciando tu clase."
    if "fracciones" in t:
        st.session_state.clase_actual = CLASES["Matematicas - Fracciones"]
        st.session_state.titulo_clase = "Matematicas - Fracciones"
        st.session_state.es_ingles_clase = False
        st.session_state.paso = 0
        return "Genial, vamos con fracciones. Un medio mas un medio es igual a uno entero. Iniciando tu clase."
    if "ingles" in t or "english" in t or "verb to be" in t:
        st.session_state.clase_actual = CLASES["Ingles Principiante - Verb to be"]
        st.session_state.titulo_clase = "Ingles Principiante - Verb to be"
        st.session_state.es_ingles_clase = True
        st.session_state.paso = 0
        return "Perfecto, vamos a practicar ingles. Repite conmigo: I am happy. Iniciando tu clase."
    if "siguiente" in t:
        if "clase_actual" in st.session_state:
            st.session_state.paso = st.session_state.get("paso", 0) + 1
        return "Perfecto, vamos a la siguiente frase."
    if "gracias" in t or "chao" in t or "adios" in t:
        return "De nada Irvin, fue un gusto ensenarte. Cuando quieras, dime Hola Tutor."
    st.session_state.clase_actual = CLASES[nivel]
    st.session_state.titulo_clase = nivel
    st.session_state.es_ingles_clase = es_ingles
    st.session_state.paso = 0
    return f"Entendido, vamos a estudiar {texto_voz}. Vamos paso a paso. Iniciando tu clase."

st.subheader("🎤 Habla con tu Tutor - AHORA SI TE EVALUA")
st.write("1. Elige abajo que quieres practicar, 2. Graba, 3. Al toque te dice tu nota.")

modo = st.radio("Que quieres que te evalue?", ["Quiero aprender un tema", "Quiero practicar pronunciacion en ingles"], horizontal=True)

if modo == "Quiero practicar pronunciacion en ingles":
    frase_a_practicar = st.selectbox("Frase a practicar", FRASES_PRONUNCIACION, key="frase_eval")
    traduccion_frase = TRADUCCIONES.get(frase_a_practicar, frase_a_practicar)
    st.info(f"Escucha primero y repite: {frase_a_practicar}")
    st.write("🎧 Escucha: Primero en INGLÉS, luego en ESPAÑOL")
    st.audio(audio_ingles_luego_espanol(frase_a_practicar, traduccion_frase), format="audio/mp3")
    st.write("Ahora grabate diciendo esa frase:")
    audio = st.audio_input("Aprieta aqui y di la frase en ingles", key="audio_pronunciacion")
    if audio is not None:
        st.success(f"✅ Audio SUBIDO! Se subio bien, Irvin. Tamaño: {len(audio.getvalue())} bytes")
        st.audio(audio, format="audio/wav")
        with st.spinner("Te estoy evaluando..."):
            texto_escuchado = transcribir_audio(audio, idioma="en-US")
        if texto_escuchado.startswith("ERROR"):
            st.error("❌ No te escuche bien, Irvin. Habla mas cerquita y mas fuerte. Vuelve a grabar.")
        else:
            st.info(f"👂 Te escuche, dijiste: **{texto_escuchado}**")
            puntaje, sim = evaluar_pronunciacion(texto_escuchado, frase_a_practicar)
            st.progress(puntaje / 100)
            st.write(f"**Tu nota: {puntaje} / 100**")
            if puntaje >= 85:
                st.success(f"🎉 ¡MUY BIEN IRVIN! ¡Perfecto! Tu pronunciacion esta excelente. Nota: {puntaje}")
                st.balloons()
                st.audio(audio_ingles_luego_espanol("Very good Irvin! Your pronunciation is perfect!", "Muy bien Irvin! Tu pronunciacion esta perfecta!"), format="audio/mp3")
            elif puntaje >= 60:
                st.warning(f"🙂 ¡CASI IRVIN! Te falto un poquito. Tu nota: {puntaje}. Escucha de nuevo y repite.")
                st.audio(audio_ingles_luego_espanol(frase_a_practicar, traduccion_frase), format="audio/mp3")
            else:
                st.error(f"😅 No te entendi bien, Irvin. Tu nota: {puntaje}. Escucha y repite conmigo: {frase_a_practicar}")
                st.audio(audio_ingles_luego_espanol(frase_a_practicar, traduccion_frase), format="audio/mp3")
            if st.button("Intentar de nuevo la misma frase"):
                st.rerun()
else:
    st.write("Ejemplo: Di: Quiero aprender proporciones O di: I am happy para que te evalue")
    audio2 = st.audio_input("Aprieta aqui y di que quieres aprender", key="audio_tema")
    if audio2 is not None:
        st.success(f"✅ Audio SUBIDO! Se subio bien, Irvin. Tamaño: {len(audio2.getvalue())} bytes")
        st.audio(audio2, format="audio/wav")
        with st.spinner("Te estoy escuchando y evaluando..."):
            texto_en = transcribir_audio(audio2, idioma="en-US")
            es_frase_ingles = False
            for f in FRASES_PRONUNCIACION:
                if difflib.SequenceMatcher(None, texto_en.lower(), f.lower()).ratio() > 0.5:
                    es_frase_ingles = True
            if es_frase_ingles:
                texto_escuchado = texto_en
            else:
                texto_escuchado = transcribir_audio(audio2, idioma="es-ES")
        if texto_escuchado.startswith("ERROR"):
            st.error("❌ No te escuche bien, Irvin. Vuelve a grabar mas cerquita.")
        else:
            st.success(f"👂 Te escuche, dijiste: **{texto_escuchado}**")
            mejor_frase = ""
            mejor_puntaje = 0
            for f in FRASES_PRONUNCIACION:
                p, s = evaluar_pronunciacion(texto_escuchado, f)
                if p > mejor_puntaje:
                    mejor_puntaje = p
                    mejor_frase = f
            if mejor_puntaje >= 60:
                st.progress(mejor_puntaje / 100)
                st.write(f"**Tu nota de pronunciacion: {mejor_puntaje} / 100**")
                st.write(f"Frase que practicaste: {mejor_frase}")
                traduccion_mejor = TRADUCCIONES.get(mejor_frase, mejor_frase)
                if mejor_puntaje >= 85:
                    st.success(f"🎉 ¡MUY BIEN IRVIN! ¡Perfecto! Nota: {mejor_puntaje}")
                    st.balloons()
                    st.audio(audio_ingles_luego_espanol("Very good Irvin! Your pronunciation is perfect!", "Muy bien Irvin! Tu pronunciacion esta perfecta!"), format="audio/mp3")
                elif mejor_puntaje >= 60:
                    st.warning(f"🙂 ¡CASI IRVIN! Nota: {mejor_puntaje}. Escucha y repite: {mejor_frase}")
                    st.audio(audio_ingles_luego_espanol(mejor_frase, traduccion_mejor), format="audio/mp3")
            else:
                respuesta = iniciar_clase_desde_voz(texto_escuchado)
                st.info(f"Tutor: {respuesta}")
                st.audio(texto_a_audio(respuesta, lang='es'), format="audio/mp3")

if st.button("Iniciar Clase"):
    st.session_state.paso = 0
    if tema_libre:
        if es_curso_ingles(tema_libre):
            st.session_state.clase_actual = [
                (f"Hello Irvin, today we are going to learn about {tema_libre}.", f"Hola Irvin, hoy vamos a aprender sobre {tema_libre}."),
                ("Let us go step by step, with easy examples.", "Vamos paso a paso, con ejemplos fáciles."),
                ("Now, repeat with me and practice.", "Ahora, repite conmigo y practica."),
            ]
        else:
            st.session_state.clase_actual = [
                (f"Hola Irvin, hoy vamos a aprender sobre {tema_libre}.", f"Hola Irvin, hoy vamos a aprender sobre {tema_libre}."),
                ("Vamos paso a paso, con ejemplos fáciles.", "Vamos paso a paso, con ejemplos fáciles."),
                ("Ahora, practiquemos juntos.", "Ahora, practiquemos juntos."),
            ]
        st.session_state.titulo_clase = tema_libre
    else:
        st.session_state.clase_actual = CLASES[nivel]
        st.session_state.titulo_clase = nivel
    st.session_state.es_ingles_clase = es_ingles

if "clase_actual" in st.session_state:
    clase = st.session_state.clase_actual
    paso = st.session_state.get("paso", 0)
    es_ingles_clase = st.session_state.get("es_ingles_clase", False)
    st.subheader(f"Clase: {st.session_state.get('titulo_clase','')}")
    if len(clase) > 0:
        st.progress(paso / len(clase))
    if paso < len(clase):
        ingles, espanol = clase[paso]
        st.markdown(f"### Paso {paso+1} de {len(clase)}")
        if es_ingles_clase:
            st.markdown(f"English: {ingles}")
            st.markdown(f"Español: {espanol}")
            st.write("🎧 Escucha: Primero en INGLÉS, luego en ESPAÑOL")
            st.audio(audio_ingles_luego_espanol(ingles, espanol), format="audio/mp3")
        else:
            st.markdown(f"Español: {espanol}")
            st.write("Escuchar en español")
            st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        st.info("Repite en voz alta, luego aprieta Siguiente")
        if st.button("Siguiente frase"):
            st.session_state.paso += 1
            st.rerun()
    else:
        st.success("Felicidades Irvin! Terminaste la clase. You did it!")
        st.balloons()
        if st.button("Repetir clase"):
            st.session_state.paso = 0
            st.rerun()