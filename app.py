import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("El micrófono está apagado al entrar. Actívalo tú cuando quieras.")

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

st.divider()
nivel = st.selectbox("Elige tu curso", list(CLASES.keys()))
tema_libre = st.text_input("O escribe un tema libre", "")
titulo_para_detectar = tema_libre if tema_libre else nivel
es_ingles = es_curso_ingles(titulo_para_detectar)

if es_ingles:
    modo_js = "bilingue"
    st.info("Curso de Inglés: La clase es en Inglés y Español, pero el SALUDO es SOLO en Español")
else:
    modo_js = "espanol"
    st.info("Otro curso: Solo Español")

# TU CODIGO + SOLO LO NUEVO AGREGADO
html_code = '''
<script>
let rec;
let escuchando = false;
let tutorActivo = false;
let hablando = false;
let ultimaFraseTutor = "";
let estado = "apagado";
let timerTema = null;

function hablarTutor(texto, idioma) {
  hablando = true;
  ultimaFraseTutor = texto.toLowerCase();
  window.speechSynthesis.cancel();
  let voz = new SpeechSynthesisUtterance(texto);
  voz.lang = idioma || 'es-ES';
  voz.rate = 0.95;
  voz.onend = function() { setTimeout(function() { hablando = false; }, 600); };
  voz.onerror = function() { hablando = false; };
  window.speechSynthesis.speak(voz);
}

// SALUDO SOLO EN ESPAÑOL - UNA SOLA VEZ - ESTO YA LO TENIAS
function hablarTutorDoble() {
  hablarTutor("Hola Irvin, te escucho. Que quieres estudiar hoy?", "es-ES");
}

// --- LO NUEVO 1: VOLVER A ESPERA DESPUES DE RESPONDER ---
function volverAEspera() {
  estado = "espera";
  tutorActivo = false;
  clearTimeout(timerTema);
  document.getElementById("aviso").innerHTML = "Tutor en espera... Di: Hola Tutor";
}

// --- LO NUEVO 2: RESPONDER A LO QUE QUIERES ESTUDIAR ---
function responderTema(textoUsuario) {
  clearTimeout(timerTema);
  document.getElementById("conversacion").innerHTML += "<b>Tu:</b> " + textoUsuario + "<br>";
  let t = textoUsuario.toLowerCase();
  if (t.includes("proporciones")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Perfecto, vamos a estudiar proporciones.<br>";
    hablarTutor("Perfecto, vamos a estudiar proporciones. Si dos lapiceros cuestan cuatro soles, cuatro lapiceros cuestan ocho soles.", "es-ES");
    setTimeout(function() { volverAEspera(); }, 7000);
    return;
  }
  if (t.includes("fracciones")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Genial, vamos con fracciones.<br>";
    hablarTutor("Genial, vamos con fracciones. Un medio mas un medio es igual a uno entero.", "es-ES");
    setTimeout(function() { volverAEspera(); }, 6000);
    return;
  }
  if (t.includes("ingles") || t.includes("english") || t.includes("verb to be")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Perfecto, vamos a practicar ingles.<br>";
    hablarTutor