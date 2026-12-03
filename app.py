import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Como Google: Di **Hola Tutor** y conversa. Si no hablas en 10 seg, se apaga.")

def es_curso_ingles(texto):
    texto = texto.lower()
    palabras = ["ingles", "inglés", "english", "verb", "present", "past", "vocabulary", "grammar"]
    return any(p in texto for p in palabras)

CLASES = {
    "🟢 Inglés Principiante - Verb to be": [
        ("Hello Irvin, welcome to your English class.", "Hola Irvin, bienvenido a tu clase de inglés."),
        ("Today we are going to learn the verb to be.", "Hoy vamos a aprender el verbo to be."),
        ("I am Irvin. I am happy.", "Yo soy Irvin. Yo estoy feliz."),
        ("You are my friend. You are smart.", "Tú eres mi amigo. Tú eres inteligente."),
        ("Now repeat with me: I am happy.", "Ahora repite conmigo: I am happy."),
    ],
    "🟢 Inglés Principiante - Presentaciones": [
        ("Hello, my name is Irvin. Nice to meet you.", "Hola, mi nombre es Irvin. Mucho gusto."),
        ("Where are you from? I am from Peru.", "¿De dónde eres? Yo soy de Perú."),
    ],
    "🟡 Inglés Intermedio - Rutinas": [
        ("Every morning, I wake up at six o'clock.", "Cada mañana, me levanto a las seis en punto."),
        ("In the evening, I study English for one hour.", "En la noche, estudio inglés por una hora."),
    ],
    "📐 Matemáticas - Proporciones": [
        ("Hoy vamos a aprender proporciones.", "Hoy vamos a aprender proporciones."),
        ("Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles.", "Si 2 lapiceros cuestan 4 soles, 4 lapiceros cuestan 8 soles."),
        ("Para resolver, multiplicamos en cruz.", "Para resolver, multiplicamos en cruz."),
    ],
    "📐 Matemáticas - Fracciones": [
        ("Hoy vamos a aprender fracciones.", "Hoy vamos a aprender fracciones."),
        ("Un medio más un medio es igual a uno entero.", "Un medio más un medio es igual a uno entero."),
    ],
}

st.divider()
nivel = st.selectbox("📊 Elige tu curso", list(CLASES.keys()))
tema_libre = st.text_input("✍️ O escribe un tema libre", "")
titulo_para_detectar = tema_libre if tema_libre else nivel
es_ingles = es_curso_ingles(titulo_para_detectar)

if es_ingles:
    modo_js = "bilingue"
    st.info("🌐 **Curso de Inglés:** Inglés y luego Español")
else:
    modo_js = "espanol"
    st.info("🌐 **Otro curso:** Solo Español")

# ======================================================
# DIALOGO COMO GOOGLE + SE APAGA A LOS 10 SEG SI NO HABLAS
# ======================================================
components.html(f"""
<script>
let rec; let escuchando = false;
let estado = "espera";
let MODO = "{modo_js}";
let timerApagado = null;

function hablarTutor(texto, idioma, cuandoTermine) {{
  window.speechSynthesis.cancel();
  let voz = new SpeechSynthesisUtterance(texto);
  voz.lang = idioma || 'es-ES';
  voz.rate = 0.95;
  voz.onend = () => {{ if(cuandoTermine) cuandoTermine(); }};
  window.speechSynthesis.speak(voz);
}}

// 🔥 SI NO HABLAS EN 10 SEGUNDOS, SE APAGA
function iniciarTimer10Seg()