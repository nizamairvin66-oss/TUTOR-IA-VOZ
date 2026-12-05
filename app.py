import streamlit as st
import streamlit.components.v1 as components
import re, asyncio, json, requests, tempfile, base64
import edge_tts

st.set_page_config(page_title="TUTOR IA", page_icon="🎮", layout="wide")
st.markdown("""
<style>
.stApp { background: #0f0f1a; }
h1, h2, h3, p, li, label, span { color: #FFFFFF !important; }
.titulo-neon { font-size: 42px; font-weight: 900; text-align: center; }
.titulo-neon span { color: #FFD700; }
.card { background: #1c1c2e; border-radius: 18px; padding: 18px; }
.slide { background: #1a1a2e; border: 2px solid #FFD700; border-radius: 20px; padding: 22px; }
.pregunta-box { background: #25253a; border: 2px solid #00E5FF; border-radius: 16px; padding: 18px; margin-top: 15px; }
.stButton > button { background: linear-gradient(90deg,#FFD700,#FF9D00) !important; color: #000 !important; font-weight: 900 !important; border-radius: 14px !important; font-size: 18px !important; padding: 12px !important; }
</style>
""", unsafe_allow_html=True)

VOZ = "es-PE-SabinaNeural"
MODELO = "openai/gpt-oss-120b"
MODELO_VISION = "meta-llama/llama-4-scout-17b-16e-instruct"

CURSOS_TODOS = ["Matemáticas","Comunicación","Ciencia y Tecnología","Ciencias Sociales","Arte y Cultura","Inglés","Competencias Digitales para la Industria","Introducción a las Tecnologías","Electricidad","Mecánica","Ingeniería de Sistemas","Ingeniería Civil","Ingeniería Industrial","Medicina Humana","Enfermería","Psicología","Derecho","Administración","Contabilidad","Economía","Marketing","Educación","Programación","Inteligencia Artificial y Ciencia de Datos"]

def limpiar_voz(t):
    t = re.sub(r'[*#`_>\[\]{}]', '', t)
    t = t.replace("sqrt"," raiz cuadrada de ").replace("^2"," al cuadrado ").replace("x"," equis ").replace("/"," dividido entre ").replace("+"," mas ").replace("-"," menos ").replace("="," es igual a ").replace("\n",". ")
    return t[:2000]

async def _voz(texto):
    c = edge_tts.Communicate(texto, VOZ, rate="-8%")
    mp3=b""
    async for chunk in c.stream():
        if chunk["type"]=="audio": mp3+=chunk["data"]
    return mp3

def crear_mp3(texto):
    try:
        loop=asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        mp3=loop.run_until_complete(_voz(limpiar_voz(texto))); loop.close(); return mp3
    except Exception as e:
        st.error(f"Error de voz: {e}"); return None

def hablar(texto, key):
    if st.session_state.get("ultimo_audio") == key:
        return
    if not st.session_state.get("audio_activado", False):
        st.warning("👆 Dale a 🔊 ESCUCHAR CLASE para activar la voz, Chrome bloquea el audio si no lo tocas")
        return
    mp3 = crear_mp3(texto)
    if mp3:
        st.session_state["ultimo_audio"] = key
        st.audio(mp3, format="audio/mp3", autoplay=True)

# ===== NUEVO: DESPERTADOR TIPO HEY GOOGLE - ESCUCHA SIEMPRE =====
def despertador_hola_tutor():
    components.html("""
    <div style="background:#1c1c2e; border:2px solid #FFD700; border-radius:16px; padding:16px; text-align:center; font-family:sans-serif;">
      <div id="estado" style="color:white; font-size:18px; font-weight:bold;">🎤 Escuchando... Di: Hola Tutor</div>
      <div id="escuchado" style="color:#FFD700; font-size:15px; margin-top:8px;"></div>
      <button onclick="iniciar()" style="background:#FFD700; color:black; font-weight:900; border:none; border-radius:12px; padding:12px 20px; font-size:16px; margin-top:10px; cursor:pointer;">🎤 ACTIVAR HOLA TUTOR - Como Hey Google</button>
      <p style="color:#AAAAAA; font-size:13px;">Deja la página abierta. No toques nada, solo di Hola Tutor.</p>
    </div>
    <script>
    let rec = null;
    let escuchando = false;
    function hablarTexto(texto){
      let u = new SpeechSynthesisUtterance(texto);
      u.lang = 'es-PE'; u.rate = 0.95;
      speechSynthesis.speak(u);
    }
    function iniciar(){
      if(!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)){
        document.getElementById('estado').innerText = '❌ Tu celular no soporta escucha continua, usa Chrome';
        return;
      }
      let SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      rec = new SR();
      rec.lang = 'es-PE';
      rec.continuous = true;
      rec.interimResults = false;
      rec.onresult = function(e){
        let texto = e.results[e.results.length-1][0].transcript.toLowerCase();
        document.getElementById('escuchado').innerText = 'Escuché: ' + texto;
        if(texto.includes('hola tutor')){
          document.getElementById('estado').innerText = '🤖 ¡Te escuché! Hola, soy tu Tutor. ¿Qué quieres aprender hoy?';
          document.getElementById('estado').style.color = '#00E5FF';
          hablarTexto('Hola, soy tu Tutor. Te escuché. ¿Qué tema quieres aprender hoy? Dime tu tema y te preparo tu clase.');
        }
      };
      rec.onend = function(){ if(escuchando){ rec.start(); } };
      rec.onerror = function(){ if(escuchando){ setTimeout(()=>{try{rec.start()}catch(e){}}, 1000); } };
      escuchando = true;
      rec.start();
      document.getElementById('estado').innerText = '🟢 ESCUCHANDO... Di: Hola Tutor';
      document.getElementById('estado').style.color = '#00FF88';
    }
    </script>
    """, height=180)
def voz_a_texto(API_KEY, archivo_bytes):
    try:
        url="https://api.groq.com/openai/v1/audio/transcriptions"
        head={"Authorization": f"Bearer {API_KEY}"}
        r=requests.post(url, headers=head, files={"file":("voz.wav", archivo_bytes)}, data={"model":"whisper-large-v3"}, timeout=30)
        return r.json().get("text","")
    except: return ""

def llamar_groq(API_KEY, prompt, modelo=MODELO):
    url="https://api.groq.com/openai/v1/chat/completions"
    head={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"}
    data={"model":modelo, "messages":[{"role":"user","content":prompt}], "temperature":0.7}
    r=requests.post(url, headers=head, json=data, timeout=90)
    d=r.json()
    if "choices" not in d: return ""
    return d["choices"][0]["message"]["content"]

def generar_clase(API_KEY, curso, nivel, tema):
    prompt=f"""Eres un profesor humano experto en {curso}, nivel {nivel}. Tema: {tema}.
Da una CLASE COMPLETA, no solo definición. Devuelve SOLO JSON:
{{"slides": [
{{"titulo":"1. ¿Qué es? Definición ampliada","texto":"Explica con palabras simples y con mucho detalle qué es {tema}, para qué sirve, de dónde viene, con 6-8 líneas largas, como si estuvieras en clase frente a alumnos. Incluye la definición completa.","ejemplo":"Ejemplo de la vida real","dato_curioso":"Dato que enganche","pregunta":"Pregunta facil de esta parte","opciones":["...","...","...","..."],"correcta":"A","porque":"Explicacion de por que es correcta"}},
{{"titulo":"2. Partes y elementos","texto":"Explica cada parte, cada símbolo, con detalle de profesor, 6-8 líneas","ejemplo":"Ejemplo con cada parte señalada","dato_curioso":"...","pregunta":"...","opciones":["...","...","...","..."],"correcta":"B","porque":"..."}},
{{"titulo":"3. Paso a paso para resolver","texto":"Explica paso 1, paso 2, paso 3, paso 4, con mucho detalle, 6-8 líneas","ejemplo":"Ejercicio resuelto paso a paso con numeros","dato_curioso":"...","pregunta":"...","opciones":["...","...","...","..."],"correcta":"C","porque":"..."}},
{{"titulo":"4. Ejemplo resuelto completo","texto":"Resuelve un ejercicio completo de {tema} explicando cada operación, 6-8 líneas","ejemplo":"Ejercicio: 2x+3=7 -> x=2, explicado paso a paso","dato_curioso":"...","pregunta":"...","opciones":["...","...","...","..."],"correcta":"A","porque":"..."}},
{{"titulo":"5. Errores que todos cometen","texto":"Explica los 3 errores más comunes y cómo evitarlos, 6-8 líneas","ejemplo":"Error típico y como corregirlo","dato_curioso":"...","pregunta":"...","opciones":["...","...","...","..."],"correcta":"D","porque":"..."}},
{{"titulo":"6. Para qué sirve en tu vida","texto":"Explica donde se usa en Tumbes, en tu carrera, en tu trabajo, 6-8 líneas","ejemplo":"Ejemplo de la vida real en Perú","dato_curioso":"...","pregunta":"...","opciones":["...","...","...","..."],"correcta":"B","porque":"..."}}
]}}
Haz exactamente 6 slides."""
    txt=llamar_groq(API_KEY, prompt)
    txt=re.sub(r'```json|```','',txt).strip()
    try: return json.loads(txt)
    except: return None

def generar_tarea(API_KEY, curso, nivel, tema):
    prompt=f"""Eres profesor en {curso} nivel {nivel}. Tema {tema}. Devuelve SOLO JSON:
{{"tarea": [{{"pregunta":"...","opciones":["...","...","...","..."],"correcta":"B","porque":"Explicacion corta de por que es correcta y por que las otras estan mal"}}] }}
Haz EXACTAMENTE 10 ejercicios de practica de {tema}, adaptados a {curso} y nivel {nivel}.
Los 3 primeros faciles, los 4 siguientes intermedios, los 3 ultimos dificiles.
Cada pregunta diferente, con alternativas A, B, C, D, que no se repitan las respuestas correctas siempre en la misma letra."""
    txt=llamar_groq(API_KEY, prompt)
    txt=re.sub(r'```json|```','',txt).strip()
    try: return json.loads(txt)["tarea"]
    except: return []

def dibujar_slide(tema, titulo, ruta):
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7,3.2))
        fig.patch.set_facecolor("#1a1a2e"); ax.set_facecolor("#1a1a2e")
        ax.set_xlim(0,10); ax.set_ylim(0,6); ax.axis("off")
        t=tema.lower()
        if "ecuacion" in t or "lineal" in t:
            ax.plot([1,9],[1,5], color="#FFD700", linewidth=4)
            ax.text(5,5.5,"Ecuación lineal: y = 2x + 3", color="white", ha="center", fontsize=13, weight="bold")
            ax.text(5,0.4,"Si x=2, entonces y=7", color="#FFD700", ha="center", fontsize=13, weight="bold")
        elif "triang" in t or "pitag" in t:
            ax.plot([1,9,1,1],[1,1,5,1], color="#FFD700", linewidth=4)
            ax.text(5,0.3,"Base", color="white", ha="center", fontsize=14, weight="bold")
            ax.text(5.2,3.6,"Hipotenusa", color="#FFD700", fontsize=13, weight="bold")
        else:
            ax.text(5,4.2,titulo, color="#FFD700", ha="center", fontsize=18, weight="bold", wrap=True)
            ax.text(5,2.8,tema, color="white", ha="center", fontsize=16)
            ax.text(5,1.2,"Mira, escucha y responde", color="#AAAAAA", ha="center", fontsize=12)
        plt.tight_layout(); plt.savefig(ruta, facecolor="#1a1a2e"); plt.close()
    except: pass
if "puntos" not in st.session_state:
    st.session_state.puntos=0; st.session_state.racha=0; st.session_state.tareas=0
    st.session_state.clase_activa=False; st.session_state.slides=[]; st.session_state.slide_idx=0
    st.session_state.audio_key=""; st.session_state.tarea=[]; st.session_state.tarea_idx=0
    st.session_state.tarea_correctas=0; st.session_state.feedback=""; st.session_state.modo_tarea=False
    st.session_state.pregunta_slide_ok=False; st.session_state.audio_activado=False
    st.session_state.ultimo_audio=""; st.session_state.modo_sustentar=False

try: API_KEY=st.secrets["GROQ_API_KEY"]
except: API_KEY=""
if not API_KEY: API_KEY=st.sidebar.text_input("API KEY Groq", type="password")

st.markdown("### 🎤 Hola Tutor - Como Hey Google")
st.caption("Dale 1 vez a ACTIVAR, deja la página abierta y solo di: Hola Tutor. No toques nada más.")
despertador_hola_tutor()
if not st.session_state.clase_activa:
    st.markdown('<div class="titulo-neon">🎮 TUTOR IA <br><span>APRENDE JUGANDO</span></div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;'>Di Hola Tutor y aprende con voz, como un profesor de verdad</p>", unsafe_allow_html=True)
    nombre = st.text_input("Como te llamas?", placeholder="Escribe tu nombre")
    if nombre: st.success(f"Hola {nombre} 👋")
    else: nombre="amigo"
    c1,c2,c3,c4=st.columns(4)
    with c1: st.markdown(f"<div class='card'><p>Puntos</p><h2>⭐ {st.session_state.puntos}</h2></div>", unsafe_allow_html=True)
    with c2:
        nivel_txt="🌱 Aprendiz" if st.session_state.puntos<50 else "🔥 Pro" if st.session_state.puntos<150 else "👑 Maestro"
        st.markdown(f"<div class='card'><p>Nivel</p><h2>{nivel_txt}</h2></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='card'><p>Racha</p><h2>🔥 {st.session_state.racha}</h2></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div class='card'><p>Tareas</p><h2>📝 {st.session_state.tareas}</h2></div>", unsafe_allow_html=True)
    st.progress(min(st.session_state.puntos,100)/100)
    curso=st.selectbox("Elige tu curso", CURSOS_TODOS)
    nivel=st.selectbox("Elige tu nivel", ["Basico","Intermedio","Avanzado","Universitario"])
    tema=st.text_input("¿Qué tema quieres aprender hoy?", "Ecuaciones lineales")
    if st.button("▶ INICIAR CLASE", use_container_width=True):
        if not API_KEY: st.warning("Pon tu API KEY")
        else:
            with st.spinner("🎨 Tu profesor está preparando tu clase completa + tus 10 ejercicios... espera 15 segundos..."):
                data=generar_clase(API_KEY, curso, nivel, tema)
                tarea=generar_tarea(API_KEY, curso, nivel, tema)
                if not data: st.error("Dale de nuevo, Groq falló")
                else:
                    st.session_state.slides=data["slides"];
                    st.session_state.slide_idx=0
                    st.session_state.tarea=tarea;
                    st.session_state.tarea_idx=0;
                    st.session_state.tarea_correctas=0
                    st.session_state.clase_activa=True;
                    st.session_state.feedback=""
                    st.session_state.modo_tarea=False;
                    st.session_state.pregunta_slide_ok=False;
                    st.session_state.modo_sustentar=False
                    st.session_state.curso=curso;
                    st.session_state.tema=tema;
                    st.session_state.nivel=nivel;
                    st.session_state.nombre=nombre
                    st.session_state.ultimo_audio=""
                    st.rerun()
else:
    slides=st.session_state.slides; idx=st.session_state.slide_idx; tema=st.session_state.tema
    colA,colB=st.columns([4,1])
    colA.markdown(f"### 🎮 {st.session_state.curso} | {tema} - Diapositiva {min(idx+1,len(slides))} de {len(slides)}")
    if colB.button("❌ Salir"):
        st.session_state.clase_activa=False; st.rerun()
    st.progress((min(idx,len(slides)))/len(slides) if len(slides)>0 else 0)

    if not st.session_state.audio_activado:
        if st.button("🔊 ESCUCHAR CLASE - Dale aquí para que suene la voz", use_container_width=True):
            st.session_state.audio_activado=True; st.session_state.ultimo_audio=""; st.rerun()
    else:
        st.success("🔊 Voz activada - Ahora el tutor te va a hablar en cada parte")

    if not st.session_state.modo_tarea and not st.session_state.modo_sustentar and idx < len(slides):
        slide=slides[idx]
        ruta=tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
        dibujar_slide(tema, slide["titulo"], ruta)
        st.image(ruta, use_container_width=True)
        st.markdown(f"<div class='slide'><h2>📚 {slide['titulo']}</h2><p style='font-size:18px; line-height:1.6;'>{slide['texto']}</p><div style='background:#FFD700; color:#000; padding:12px; border-radius:12px; font-weight:bold;'>💡 Ejemplo: {slide['ejemplo']}</div><p>🤯 {slide['dato_curioso']}</p></div>", unsafe_allow_html=True)
        texto_voz=f"{slide['titulo']}. {slide['texto']}. Ejemplo: {slide['ejemplo']}. Ahora te pregunto. {slide['pregunta']}"
        if not st.session_state.pregunta_slide_ok:
            hablar(texto_voz, key=f"slide_{idx}")
        st.markdown(f"<div class='pregunta-box'><h3>✋ Te pregunto:</h3><p><b>{slide['pregunta']}</b></p></div>", unsafe_allow_html=True)
        letras=["A","B","C","D"]
        op = st.radio("Marca tu respuesta:", [f"{letras[i]} - {slide['opciones'][i]}" for i in range(4)], key=f"preg_slide_{idx}", index=None)
        if st.button("✅ Confirmar mi respuesta", use_container_width=True):
            if op is None: st.warning("Marca una primero")
            else:
                elegida=op[0]; correcta=slide["correcta"]
                if elegida==correcta:
                    st.session_state.feedback=f"✅ ¡MUY BIEN! Correcto. {slide['porque']} Ganaste 10 puntos."
                    st.session_state.puntos+=10; st.session_state.racha+=1
                else:
                    st.session_state.feedback=f"❌ Casi. Tú marcaste {elegida}, la correcta es {correcta}. {slide['porque']} Te lo explico de nuevo: {slide['texto'][:400]}"
                    st.session_state.puntos+=2; st.session_state.racha=0
                st.session_state.pregunta_slide_ok=True; st.session_state.ultimo_audio=""; st.rerun()
        if st.session_state.feedback and st.session_state.pregunta_slide_ok:
            st.info(st.session_state.feedback)
            hablar(st.session_state.feedback, key=f"feed_slide_{idx}")
            if st.button("🔁 No entendí, explícamelo otra vez con voz", use_container_width=True):
                st.session_state.ultimo_audio=""; st.rerun()
            if idx < len(slides)-1:
                if st.button("➡ Ya entendí, siguiente diapositiva", use_container_width=True):
                    st.session_state.slide_idx+=1; st.session_state.pregunta_slide_ok=False; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()
            else:
                if st.button("📝 Ir a los 10 Ejercicios de Prueba", use_container_width=True):
                    st.session_state.modo_tarea=True; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()

    elif st.session_state.modo_tarea and not st.session_state.modo_sustentar:
        st.markdown("### 📝 10 Ejercicios de Prueba - El Tutor te califica con voz")
        if st.session_state.tarea_idx < len(st.session_state.tarea):
            preg=st.session_state.tarea[st.session_state.tarea_idx]
            st.markdown(f"<div class='pregunta-box'><h3>Ejercicio {st.session_state.tarea_idx+1} de {len(st.session_state.tarea)}</h3><p><b>{preg['pregunta']}</b></p></div>", unsafe_allow_html=True)
            hablar(f"Ejercicio {st.session_state.tarea_idx+1}. {preg['pregunta']}. Marca tu respuesta.", key=f"tarea_voz_{st.session_state.tarea_idx}")
            letras=["A","B","C","D"]
            op2=st.radio("Marca:", [f"{letras[i]} - {preg['opciones'][i]}" for i in range(4)], key=f"tarea_{st.session_state.tarea_idx}", index=None)
            if st.button("✅ Entregar esta respuesta", use_container_width=True):
                if op2 is None: st.warning("Marca una")
                else:
                    elegida=op2[0]
                    if elegida==preg["correcta"]:
                        st.session_state.feedback=f"✅ ¡EXCELENTE! Correcto. {preg['porque']}"
                        st.session_state.tarea_correctas+=1; st.session_state.puntos+=10
                    else:
                        st.session_state.feedback=f"❌ Te equivocaste. Marcaste {elegida}, la correcta es {preg['correcta']}. {preg['porque']} Te lo explico de nuevo con calma para que lo entiendas."
                    st.session_state.ultimo_audio=""; st.rerun()
            if st.session_state.feedback:
                st.info(st.session_state.feedback)
                hablar(st.session_state.feedback, key=f"tarea_feed_{st.session_state.tarea_idx}")
                if st.button("➡ Siguiente ejercicio", use_container_width=True):
                    st.session_state.tarea_idx+=1; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()
        else:
            total=len(st.session_state.tarea); buenas=st.session_state.tarea_correctas
            nota=round((buenas/total)*20) if total>0 else 0
            st.balloons()
            st.success(f"🎉 Terminaste los 10 ejercicios, {st.session_state.get('nombre','amigo')}!")
            st.markdown(f"### Tu nota: **{nota} / 20** - Acertaste {buenas} de {total}")
            if nota>=16: msg="¡Eres un capo! Sigue así."
            elif nota>=11: msg="¡Bien! Vas bien, solo repasa un poquito."
            else: msg="No te rindas. Vamos a repasarlo juntos otra vez."
            st.info(msg)
            hablar(f"Terminaste. Sacaste {nota} de 20. {msg}", key="nota_final")
            st.session_state.tareas+=1
            st.markdown("### 🎬 Videos de apoyo - se ven aquí dentro")
            q1=f"{st.session_state.curso} {tema} explicacion facil".replace(" ","+")
            q2=f"{st.session_state.curso} {tema} ejercicios resueltos".replace(" ","+")
            st.markdown("**1. Explicación**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q1}", height=315)
            st.markdown("**2. Ejercicios**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q2}", height=315)
            if st.button("📤 Sustentarlo con foto o PDF de tu cuaderno", use_container_width=True):
                st.session_state.modo_sustentar=True; st.session_state.ultimo_audio=""; st.rerun()
            if st.button("🏠 Volver al inicio", use_container_width=True):
                st.session_state.clase_activa=False; st.session_state.modo_tarea=False; st.session_state.slide_idx=0; st.rerun()

    elif st.session_state.modo_sustentar:
        st.markdown("### 📤 Sustenta tu tarea - Sube foto o PDF")
        st.write("Sube foto de tu cuaderno o tu PDF. El Tutor lo revisa y con VOZ te dice dónde estás mal.")
        archivo = st.file_uploader("Sube tu tarea", type=["png","jpg","jpeg","pdf"])
        if archivo is not None:
            if archivo.type == "application/pdf":
                st.success(f"PDF: {archivo.name}")
                try:
                    import fitz
                    doc = fitz.open(stream=archivo.getvalue(), filetype="pdf")
                    texto_pdf = ""
                    for p in doc: texto_pdf += p.get_text() + "\n"
                    texto_pdf = texto_pdf[:3000]
                except: texto_pdf = "No pude leer el PDF"
                if st.button("🤖 Que el Tutor revise mi PDF", use_container_width=True):
                    with st.spinner("El Tutor está revisando..."):
                        correccion = llamar_groq(API_KEY, f"Eres profesor de {st.session_state.curso}, tema {tema}. El alumno entregó este trabajo: {texto_pdf}. Califica del 0 al 20, dime donde está mal paso a paso, y vuelve a explicar lo que no entendió, como profesor humano y con cariño. Max 8 líneas.")
                        st.info(correccion)
                        hablar(correccion, key="correccion_pdf")
            else:
                st.image(archivo, width=300)
                if st.button("🤖 Que el Tutor revise mi foto", use_container_width=True):
                    with st.spinner("El Tutor está viendo tu foto..."):
                        b64_img = base64.b64encode(archivo.getvalue()).decode()
                        url="https://api.groq.com/openai/v1/chat/completions"
                        head={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"}
                        data={"model":MODELO_VISION, "messages":[{"role":"user","content":[{"type":"text","text":f"Eres profesor de {st.session_state.curso}, tema {tema}. Mira esta foto de la tarea del alumno. Califica 0-20, dime donde está mal paso a paso y vuelve a explicar lo que no entendió, como profesor humano. Max 8 líneas."},{"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64_img}"}}]}]}
                        r=requests.post(url, headers=head, json=data, timeout=90)
                        d=r.json()
                        corr = d["choices"][0]["message"]["content"] if "choices" in d else "No pude ver la foto, intenta de nuevo"
                        st.info(corr)
                        hablar(corr, key="correccion_foto")
        if st.button("🏠 Volver al inicio", use_container_width=True):
            st.session_state.clase_activa=False; st.session_state.modo_tarea=False; st.session_state.modo_sustentar=False; st.rerun()