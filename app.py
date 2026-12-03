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
        ("Every morning, I wake up at six o'clock.", "Cada mañana, me levanto a las seis en punto."),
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
    modo_js = "bilingue"
    st.info("Curso de Inglés: La clase es en Inglés y Español, pero el saludo es SOLO en Español")
else:
    modo_js = "espanol"
    st.info("Otro curso: Solo Español")

# TU CODIGO + INICIO AUTOMATICO + PRONUNCIACION
html_code = '''
<script>
let rec;
let escuchando = false;
let estado = "espera";
let MODO = "MODO_AQUI";
let timerApagado = null;
let hablando = false;
let ultimaFraseTutor = "";
let frasePractica = "I am happy";
let esperandoPronunciacion = false;

function hablarTutor(texto, idioma, cuandoTermine) {
  hablando = true;
  ultimaFraseTutor = texto.toLowerCase();
  window.speechSynthesis.cancel();
  let voz = new SpeechSynthesisUtterance(texto);
  voz.lang = idioma || 'es-ES';
  voz.rate = 0.95;
  voz.onend = function() {
    setTimeout(function() { hablando = false; if (cuandoTermine) cuandoTermine(); }, 600);
  };
  voz.onerror = function() { hablando = false; };
  window.speechSynthesis.speak(voz);
}

function apagarDespuesDeResponder() {
  estado = "espera";
  esperandoPronunciacion = false;
  document.getElementById("aviso").innerHTML = "Microfono apagado. Di: Hola Tutor para activarme de nuevo";
}

// NUEVO: INICIAR LA CLASE SOLO, SIN APRETAR EL BOTON
function iniciarClaseAutomatica() {
  document.getElementById("aviso").innerHTML = "Iniciando tu clase automaticamente...";
  let intentos = 0;
  let intervalo = setInterval(function() {
    intentos++;
    try {
      let botones = window.parent.document.querySelectorAll('button');
      botones.forEach(function(b) {
        if (b.innerText.includes('Iniciar Clase')) { b.click(); clearInterval(intervalo); }
      });
    } catch(e) {}
    if (intentos > 10) { clearInterval(intervalo); }
  }, 500);
}

function iniciarTimer10Seg() {
  clearTimeout(timerApagado);
  timerApagado = set