import streamlit as st
import streamlit.components.v1 as components
import re
from gtts import gTTS
import io

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Mi Tutor IA")
st.write("El micrófono está apagado al entrar. Actívalo tú cuando quieras.")

# ======================================================
# 0. REGLA DE IDIOMA - Inglés = Bilingüe, Otro = Solo Español
# ======================================================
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

# ======================================================
# 1. SELECCION DE CURSO
# ======================================================
st.divider()
nivel = st.selectbox("📊 Elige tu curso", list(CLASES.keys()))
tema_libre = st.text_input("✍️ O escribe un tema libre", "")
titulo_para_detectar = tema_libre if tema_libre else nivel
es_ingles = es_curso_ingles(titulo_para_detectar)

if es_ingles:
    modo_js = "bilingue"
    st.info("🌐 **Curso de Inglés:** Te hablaré en **Inglés y luego en Español**")
else:
    modo_js = "espanol"
    st.info("🌐 **Otro curso:** Te hablaré **Solo en Español**")

# ======================================================
# 2. MICROFONO - NO SE ACTIVA SOLO AL ENTRAR
# ======================================================
components.html(f"""
<script>
let rec; let escuchando = false; let tutorActivo = false;
let MODO = "{modo_js}";

function hablarTutor(texto, idioma) {{
  window.speechSynthesis.cancel();
  let voz = new SpeechSynthesisUtterance(texto);
  voz.lang = idioma || 'es-ES';
  voz.rate = 0.95;
  window.speechSynthesis.speak(voz);
}}

function hablarTutorDoble() {{
  if (MODO === "bilingue") {{
    hablarTutor("Hello Irvin, I am listening. What do you want to learn today?", "en-US");
    setTimeout(() => {{
      hablarTutor("Hola Irvin, te escucho. ¿Qué quieres aprender hoy?", "es-ES");
    }}, 4000);
  }} else {{
    hablarTutor("Hola Irvin, te escucho. ¿Qué quieres aprender hoy?", "es-ES");
  }}
}}

// 🔥 ESTE ES EL BOTON QUE PRENDE EL MODO ESPERA
function activarModoEspera() {{
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {{ document.getElementById("aviso").innerHTML = "⚠️ Usa Google Chrome"; return; }}
  if (escuchando) {{ return; }}
  escuchando = true;
  tutorActivo = false;
  document.getElementById("aviso").innerHTML = "<b style='color:orange'>🟡 Tutor en espera... Di: Hola Tutor</b><br><span style='font-size:13px'>El micrófono está en espera, no te molesta. Solo se activa cuando dices la palabra mágica.</span>";
  document.getElementById("btnActivar").innerHTML = "🟡 Tutor en espera...";
  document.getElementById("btnActivar").style.background = "#FF9800";
  rec = new SR(); rec.lang = 'es-ES'; rec.continuous = true; rec.interimResults = false;
  rec.onresult = (e) => {{
    let texto = e.results[e.results.length-1][0].transcript.toLowerCase();
    // SOLO SE ACTIVA SI DICES LA PALABRA MAGICA
    if (texto.includes("hola tutor") && !tutorActivo) {{
      tutorActivo = true;
      document.getElementById("aviso").innerHTML = "<h2 style='color:green'>✅ HOLA IRVIN, TE ESCUCHO...</h2>";
      hablarTutorDoble();
      setTimeout(() => {{
        let botones = window.parent.document.querySelectorAll('button');
        botones.forEach(b => {{ if(b.innerText.includes('Iniciar Clase')) b.click(); }});
      }}, 8000);
      // Después de 30 segundos vuelve a modo espera
      setTimeout(() => {{ tutorActivo = false; document.getElementById("aviso").innerHTML = "<b style='color:orange'>🟡 Tutor en espera... Di: Hola Tutor</b>"; }}, 30000);
    }}
  }};
  rec.onend = () => {{ if(escuchando) {{ try{{ rec.start(); }}catch(e){{}} }} }};
  try{{ rec.start(); }}catch(e){{}}
}}

function apagarTutor() {{
  escuchando = false; tutorActivo = false;
  try{{ if(rec) rec.stop(); }}catch(e){{}}
  window.speechSynthesis.cancel();
  document.getElementById("aviso").innerHTML = "<b style='color:gray'>🔴 Micrófono apagado. El tutor no te escucha.</b>";
  document.getElementById("btnActivar").innerHTML = "🎤 Activar Tutor";
  document.getElementById("btnActivar").style.background = "#4285F4";
}}

function hablarAhora() {{
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let r2 = new SR(); r2.lang = 'es-ES';
  r2.onresult = (e) => {{
    let t = e.results[0][0].transcript;
    document.getElementById("aviso").innerHTML = "<b>Escuche: " + t + "</b>";
    hablarTutor("Te escuché, dijiste: " + t, "es-ES");
  }};
  r2.start(); document.getElementById("aviso").innerHTML = "<b>🎤 Habla ahora...</b>";
}}
function probarVoz() {{ hablarTutorDoble(); }}

// ❌ IMPORTANTE: YA NO HAY ACTIVACION AUTOMATICA AL ENTRAR
// No hay window.addEventListener load que prenda el micro
</script>

<button id="btnActivar" onclick="activarModoEspera()" style="padding:14px 20px; font-size:18px; background:#4285F4; color:white; border:none; border-radius:10px; margin-right:10px;">🎤 Activar Tutor</button>
<button onclick="apagarTutor()" style="padding:14px 20px; font-size:18px; background:#9E9E9E; color:white; border:none; border-radius:10px;">🔴 Apagar Tutor</button>
<br><br>
<button onclick="hablarAhora()" style="padding:12px 18px; font-size:17px; background:#34A853; color:white; border:none; border-radius:10px; margin-right:10px;">🗣️ Hablar ahora</button>
<button onclick="probarVoz()" style="padding:12px 18px; font-size:17px; background:#FF6D00; color:white; border:none; border-radius:10px;">🔊 Probar voz</button>
<div id="aviso" style="margin-top:12px; font-size:17px; background:#F5F5F5; padding:12px; border-radius:10px;">🔴 <b>Micrófono apagado al entrar.</b><br><span style='font-size:14px'>Aprieta <b>Activar Tutor</b> cuando quieras usarlo. Luego solo di <b>Hola Tutor</b>.</span></div>
""", height=230)

# ======================================================
# 3. LIMPIAR TEXTO - SIN ASTERISCO
# ======================================================
def limpiar_para_voz(texto):
    texto = texto.replace("**","").replace("*","").replace("#","").replace("_","").replace("`","").replace(">","")
    texto = re.sub(r'\[.*?\]\(.*?\)', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

def texto_a_audio(texto, lang='es'):
    texto_limpio = limpiar_para_voz(texto)
    if not texto_limpio: texto_limpio = "Hola"
    tts = gTTS(text=texto_limpio, lang=lang, slow=False)
    buf = io.BytesIO(); tts.write_to_fp(buf); buf.seek(0)
    return buf

# ======================================================
# 4. APP
# ======================================================
if st.button("▶️ Iniciar Clase"):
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
    st.subheader(f"📚 Clase: {st.session_state.get('titulo_clase','')}")
    st.progress((paso / len(clase)) if len(clase)>0 else 0)
    if paso < len(clase):
        ingles, espanol = clase[paso]
        st.markdown(f"### Paso {paso+1} de {len(clase)}")
        if es_ingles_clase:
            st.markdown(f"🇺🇸 **English:** {ingles}")
            st.markdown(f"🇪🇸 **Español:** {espanol}")
            col1, col2 = st.columns(2)
            with col1:
                st.write("🔊 Escuchar en inglés")
                st.audio(texto_a_audio(ingles, lang='en'), format="audio/mp3")
            with col2:
                st.write("🔊 Escuchar en español")
                st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        else:
            st.markdown(f"🇪🇸 **Español:** {espanol}")
            st.write("🔊 Escuchar en español")
            st.audio(texto_a_audio(espanol, lang='es'), format="audio/mp3")
        st.info("🎤 Repite en voz alta, luego aprieta Siguiente")
        if st.button("➡️ Siguiente frase"):
            st.session_state.paso += 1
            st.rerun()
    else:
        st.success("🎉 ¡Felicidades Irvin! Terminaste la clase. You did it!")
        st.balloons()
        if st.button("🔄 Repetir clase"):
            st.session_state.paso = 0
            st.rerun()