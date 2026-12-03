import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Di Hola Tutor, dime que quieres aprender, y la clase inicia sola.")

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

FRASES_PRONUNCIACION = [
    "I am happy",
    "I am Irvin",
    "You are my friend",
    "Hello, my name is Irvin",
    "I am from Peru",
    "I am smart",
]

st.divider()
nivel = st.selectbox("Elige tu curso ANTES de hablarle", list(CLASES.keys()))
tema_libre = st.text_input("O escribe un tema libre", "")
titulo_para_detectar = tema_libre if tema_libre else nivel
es_ingles = es_curso_ingles(titulo_para_detectar)

if es_ingles:
    st.info("Curso de Inglés: La clase es en Inglés y Español, pero el saludo es SOLO en Español")
else:
    st.info("Otro curso: Solo Español")

with open("tutor.html", "r", encoding="utf-8") as f:
    html_code = f.read()
components.html(html_code, height=380)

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
            col1, col2 = st.columns(2)
            with col1:
                st.write("Escuchar en inglés")
                st.audio(texto_a_audio(ingles, lang='en'), format="audio/mp3")
            with col2:
                st.write("Escuchar en español")
                st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        else:
            st.markdown(f"Español: {espanol}")
            st.write("Escuchar en español")
            st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        st.info("Repite en voz alta, luego aprieta Siguiente o di Siguiente")
        if st.button("Siguiente frase"):
            st.session_state.paso += 1
            st.rerun()
    else:
        st.success("Felicidades Irvin! Terminaste la clase. You did it!")
        st.balloons()
        if st.button("Repetir clase"):
            st.session_state.paso = 0
            st.rerun()

st.divider()
st.subheader("Practica tu pronunciación en inglés")
st.write("Elige una frase, escúchala, y luego repítela.")
frase_elegida = st.selectbox("Elige la frase para practicar", FRASES_PRONUNCIACION)
st.audio(texto_a_audio(frase_elegida, lang='en'), format="audio/mp3")
st.info(f"Ahora di en voz alta: {frase_elegida}")