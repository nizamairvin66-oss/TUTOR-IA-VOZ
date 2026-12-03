import streamlit as st
from gtts import gTTS
import io

st.set_page_config(page_title="TUTOR-IA-VOZ", page_icon="🎙️")
st.title("🎙️ TUTOR-IA-VOZ")
st.write("Tu tutor con voz. Escribe lo que quieres aprender y escúchalo.")

tema = st.text_input("¿Qué quieres aprender hoy?", "Las tablas de multiplicar")

if st.button("🔊 Escuchar explicación"):
    if tema:
        texto = f"Hola, soy tu tutor. Hoy vamos a aprender sobre {tema}. Recuerda, tú puedes aprender todo lo que te propongas. Vamos paso a paso, sin apuro. Repite conmigo: Yo sí puedo. Yo sí aprendo."
        tts = gTTS(text=texto, lang='es')
        audio = io.BytesIO()
        tts.write_to_fp(audio)
        audio.seek(0)
        st.audio(audio, format="audio/mp3")
        st.success("¡Listo! Dale play arriba para escuchar.")
    else:
        st.warning("Escribe primero un tema.")

st.divider()
st.subheader("✍️ Practica")
respuesta = st.text_input("¿Cuánto es 7 x 8?")
if st.button("Revisar respuesta"):
    if respuesta.strip() == "56":
        st.success("¡Muy bien! Correcto 🎉")
    else:
        st.error("Casi, casi. Inténtalo de nuevo, tú puedes.")