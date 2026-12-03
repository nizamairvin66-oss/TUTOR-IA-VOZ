import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("Di Hola Tutor, dime 1 cosa, y se apaga. Sin quedar prendido.")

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
    st.info("Curso de Inglés: La clase es en Inglés y Español, pero el saludo es SOLO en Español")
else:
    modo_js = "espanol"
    st.info("Otro curso: Solo Español")

# SIN MICROFONO QUEDANDO PRENDIDO - SIN F-STRING
html_code = '''
<script>
let rec;
let escuchando = false;
let estado = "espera";
let MODO = "MODO_AQUI";
let timerApagado = null;
let hablando = false;
let ultimaFraseTutor = "";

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
  document.getElementById("aviso").innerHTML = "Microfono apagado. Di: Hola Tutor para activarme de nuevo";
}

function iniciarTimer10Seg() {
  clearTimeout(timerApagado);
  timerApagado = setTimeout(function() {
    if (estado === "dialogo") {
      estado = "espera";
      document.getElementById("aviso").innerHTML = "Microfono apagado por inactividad. Di: Hola Tutor para activarme de nuevo";
      document.getElementById("conversacion").innerHTML += "<br><b>Tutor:</b> No te escuche, me apago. Cuando quieras, dime Hola Tutor.<br>";
      hablarTutor("No te escuche, me apago. Cuando quieras, dime Hola Tutor.", "es-ES");
    }
  }, 10000);
}

function saludoGoogle() {
  estado = "dialogo";
  document.getElementById("aviso").innerHTML = "HOLA IRVIN, TE ESCUCHO... Dime que quieres aprender. Tienes 10 segundos. Luego me apago.";
  document.getElementById("conversacion").innerHTML = "<b>Tutor:</b> Hola Irvin, te escucho. Que quieres aprender hoy?<br>";
  hablarTutor("Hola Irvin, te escucho. Que quieres aprender hoy?", "es-ES", function() { iniciarTimer10Seg(); });
}

function responderDialogo(textoUsuario) {
  clearTimeout(timerApagado);
  document.getElementById("conversacion").innerHTML += "<b>Tu:</b> " + textoUsuario + "<br>";
  let t = textoUsuario.toLowerCase();

  if (t.includes("siguiente") || t.includes("continua")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Perfecto, vamos a la siguiente frase. Me apago, dime Hola Tutor para seguir.<br>";
    hablarTutor("Perfecto, vamos a la siguiente frase.", "es-ES", function() { apagarDespuesDeResponder(); });
    setTimeout(function() {
      let botones = window.parent.document.querySelectorAll('button');
      botones.forEach(function(b) { if (b.innerText.includes('Siguiente frase')) b.click(); });
    }, 1500);
    return;
  }
  if (t.includes("repetir") || t.includes("otra vez")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Claro, te lo repito. Me apago, dime Hola Tutor para seguir.<br>";
    hablarTutor("Claro, te lo repito.", "es-ES", function() { apagarDespuesDeResponder(); });
    return;
  }
  if (t.includes("gracias") || t.includes("chao") || t.includes("adios")) {
    clearTimeout(timerApagado);
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> De nada Irvin, fue un gusto ensenarte.<br>";
    hablarTutor("De nada Irvin, fue un gusto ensenarte. Cuando quieras, dime Hola Tutor.", "es-ES", function() { apagarDespuesDeResponder(); });
    return;
  }
  if (t.includes("proporciones")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Perfecto, vamos a aprender proporciones.<br>";
    hablarTutor("Perfecto, vamos a aprender proporciones. Si dos lapiceros cuestan cuatro soles, cuatro lapiceros cuestan ocho soles.", "es-ES", function() { apagarDespuesDeResponder(); });
    return;
  }
  if (t.includes("fracciones")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Genial, vamos con fracciones.<br>";
    hablarTutor("Genial, vamos con fracciones. Un medio mas un medio es igual a uno entero.", "es-ES", function() { apagarDespuesDeResponder(); });
    return;
  }
  if (t.includes("ingles") || t.includes("english")) {
    document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Perfecto, vamos a practicar ingles.<br>";
    hablarTutor("Perfect, lets practice English. Repeat with me: I am happy.", "en-US", function() {
      hablarTutor("Perfecto, vamos a practicar ingles. Repite conmigo: I am happy.", "es-ES", function() { apagarDespuesDeResponder(); });
    });
    return;
  }
  document.getElementById("conversacion").innerHTML += "<b>Tutor:</b> Entendido, quieres aprender " + textoUsuario + ". Vamos paso a paso.<br>";
  if (MODO === "bilingue") {
    hablarTutor("Understood, you want to learn " + textoUsuario, "en-US", function() {
      hablarTutor("Entendido, quieres aprender " + textoUsuario + ". Vamos paso a paso.", "es-ES", function() { apagarDespuesDeResponder(); });
    });
  } else {
    hablarTutor("Entendido, quieres aprender " + textoUsuario + ". Vamos paso a paso.", "es-ES", function() { apagarDespuesDeResponder(); });
  }
}

function modoGoogle() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return;
  if (escuchando) return;
  escuchando = true;
  rec = new SR();
  rec.lang = 'es-ES