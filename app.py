import streamlit as st
import streamlit.components.v1 as components
import re, base64, asyncio, os, json, requests, tempfile
import edge_tts

st.set_page_config(page_title="TUTOR IA", page_icon="🎮", layout="wide")
st.markdown("""
<style>
.stApp { background: linear-gradient(180deg, #0f0f1a 0%, #0e0e0e 100%); }
h1, h2, h3, p, li, label, span { color: #FFFFFF !important; }
.titulo-neon { font-size: 42px; font-weight: 900; text-align: center; line-height: 1.1; }
.titulo-neon span { color: #FFD700; text-shadow: 0 0 20px #FFD700; }
.card { background: #1c1c2e; border: 1px solid #333; border-radius: 18px; padding: 18px; }
.slide { background: #1a1a2e; border: 2px solid #FFD700; border-radius: 20px; padding: 25px; }
.pregunta-box { background: #25253a; border: 2px solid #00E5FF; border-radius: 16px; padding: 18px; margin-top: 15px; }
.stButton > button { background: linear-gradient(90deg,#FFD700,#FF9D00) !important; color: #000 !important; font-weight: 900 !important; border-radius: 14px !important; font-size: 18px !important; padding: 12px !important; border: none !important; }
</style>
""", unsafe_allow_html=True)

VOZ = "es-PE-SabinaNeural"
MODELO = "openai/gpt-oss-120b"

CURSOS_TODOS = [
 "Matemáticas","Comunicación","Ciencia y Tecnología","Ciencias Sociales","Arte y Cultura","Inglés","Educación Física","Religión",
 "Competencias Digitales para la Industria","Introducción a las Tecnologías","Electricidad","Mecánica","Soldadura","Gastronomía",
 "Ingeniería de Sistemas","Ingeniería Civil","Ingeniería Industrial","Ingeniería Mecánica","Ingeniería Eléctrica","Arquitectura",
 "Medicina Humana","Enfermería","Odontología","Psicología","Nutrición","Farmacia",
 "Derecho","Administración","Contabilidad","Economía","Marketing","Negocios Internacionales",
 "Educación","Comunicación Social","Turismo","Agronomía","Veterinaria","Programación","Inteligencia Artificial y Ciencia de Datos"
]

def limpiar_voz(t):
    t = re.sub(r'[*#`_>\[\]{}]', '', t)
    t = t.replace("sqrt"," raiz cuadrada de ").replace("^2"," al cuadrado ").replace("/"," dividido entre ").replace("+"," mas ").replace("="," es igual a ").replace("\n",". ")
    return t[:1800]

async def _voz(texto):
    c = edge_tts.Communicate(texto, VOZ, rate="-5%")
    mp3=b""
    async for chunk in c.stream():
        if chunk["type"]=="audio": mp3+=chunk["data"]
    return mp3

def crear_mp3(texto):
    try:
        loop=asyncio.new_event_loop(); asyncio.set_event_loop(loop)
        mp3=loop.run_until_complete(_voz(limpiar_voz(texto))); loop.close(); return mp3
    except: return None

def hablar_auto(texto, key):
    if st.session_state.get("audio_key")==key: return
    st.session_state["audio_key"]=key
    mp3=crear_mp3(texto)
    if mp3:
        b64=base64.b64encode(mp3).decode()
        st.markdown(f'<audio autoplay controls src="data:audio/mp3;base64,{b64}" style="width:100%">', unsafe_allow_html=True)
def voz_a_texto(API_KEY, archivo_bytes):
    try:
        url="https://api.groq.com/openai/v1/audio/transcriptions"
        head={"Authorization": f"Bearer {API_KEY}"}
        r=requests.post(url, headers=head, files={"file":("voz.wav", archivo_bytes)}, data={"model":"whisper-large-v3"}, timeout=30)
        return r.json().get("text","")
    except: return ""

def llamar_groq(API_KEY, prompt):
    url="https://api.groq.com/openai/v1/chat/completions"
    head={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"}
    data={"model":MODELO, "messages":[{"role":"user","content":prompt}], "temperature":0.7}
    r=requests.post(url, headers=head, json=data, timeout=60)
    d=r.json()
    if "choices" not in d: return ""
    return d["choices"][0]["message"]["content"]

def generar_clase(API_KEY, curso, nivel, tema):
    prompt=f"""Eres tutor experto en {curso} nivel {nivel}. Tema: {tema}. Devuelve SOLO JSON:
{{"slides": [{{"titulo":"...","texto":"Explicacion 4 lineas simple","ejemplo":"Ejemplo con numeros","dato_curioso":"Dato que enganche","pregunta":"Pregunta de esta diapositiva","opciones":["...","...","...","..."],"correcta":"A","porque":"Por que es correcta"}}] }}
Haz 4 slides, cada slide con su pregunta."""
    txt=llamar_groq(API_KEY, prompt)
    txt=re.sub(r'```json|```','',txt).strip()
    try: return json.loads(txt)
    except: return None

def generar_tarea(API_KEY, curso, nivel, tema):
    prompt=f"""Eres profesor que califica como humano en {curso} nivel {nivel}. Tema: {tema}. Devuelve SOLO JSON:
{{"tarea": [{{"pregunta":"...","opciones":["...","...","...","..."],"correcta":"B","porque":"Explicacion corta de por que es correcta y por que las otras estan mal"}}] }}
Haz 5 preguntas de tarea, de facil a dificil, sobre {tema}."""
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
        if "triang" in t or "pitag" in t:
            ax.plot([1,9,1,1],[1,1,5,1], color="#FFD700", linewidth=4)
            ax.text(5,0.3,"Base", color="white", ha="center", fontsize=14, weight="bold")
            ax.text(0.4,3,"Altura", color="white", ha="center", rotation=90, fontsize=14, weight="bold")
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
    st.session_state.pregunta_slide_ok=False; st.session_state.despertado=False

try: API_KEY=st.secrets["GROQ_API_KEY"]
except: API_KEY=""
if not API_KEY: API_KEY=st.sidebar.text_input("API KEY Groq", type="password")

st.markdown("### 🎤 Di: Hola Tutor")
st.caption("Dale al micrófono, di 'Hola Tutor, explícame...' y tu tutor se despierta como Siri / Alexa")
audio_wake = st.audio_input("Habla con tu tutor", key="wake_mic")
if audio_wake is not None and API_KEY:
    texto_wake = voz_a_texto(API_KEY, audio_wake.getvalue())
    if texto_wake:
        st.write(f"🗣️ Dijiste: {texto_wake}")
        if "hola tutor" in texto_wake.lower() or "hola" in texto_wake.lower():
            st.session_state.despertado=True
            resp = llamar_groq(API_KEY, f"Eres Tutor IA amable, hablas como profesor humano, corto y claro. El alumno dijo: {texto_wake}. Responde con cariño, pregúntale qué tema quiere aprender y anímalo. Max 4 líneas.")
            st.success(f"🤖 Tutor despierto: {resp}")
            hablar_auto(resp, key=f"wake_{texto_wake[:20]}")
            st.balloons()
if not st.session_state.clase_activa:
    st.markdown('<div class="titulo-neon">🎮 TUTOR IA <br><span>APRENDE JUGANDO</span></div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;'>Mejor que Khan Academy: más cursos, con voz, juegos y profesor que te pregunta</p>", unsafe_allow_html=True)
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
    curso=st.selectbox("Elige tu curso - Todos los cursos y carreras", CURSOS_TODOS)
    nivel=st.selectbox("Elige tu nivel", ["Basico","Intermedio","Avanzado","Universitario"])
    tema=st.text_input("¿Qué tema quieres aprender hoy?", "Teorema de Pitagoras")
    if st.button("▶ INICIAR CLASE", use_container_width=True):
        if not API_KEY: st.warning("Pon tu API KEY")
        else:
            with st.spinner("🎨 Preparando tu clase, tus preguntas y tu tarea..."):
                data=generar_clase(API_KEY, curso, nivel, tema)
                tarea=generar_tarea(API_KEY, curso, nivel, tema)
                if not data: st.error("Dale de nuevo, Groq falló")
                else:
                    st.session_state.slides=data["slides"]; st.session_state.slide_idx=0
                    st.session_state.tarea=tarea; st.session_state.tarea_idx=0; st.session_state.tarea_correctas=0
                    st.session_state.clase_activa=True; st.session_state.audio_key=""; st.session_state.feedback=""
                    st.session_state.modo_tarea=False; st.session_state.pregunta_slide_ok=False
                    st.session_state.curso=curso; st.session_state.tema=tema; st.session_state.nivel=nivel; st.session_state.nombre=nombre
                    st.rerun()
else:
    slides=st.session_state.slides; idx=st.session_state.slide_idx; tema=st.session_state.tema
    colA,colB=st.columns([4,1])
    colA.markdown(f"### 🎮 {st.session_state.curso} | {tema} - Diapositiva {min(idx+1,len(slides))} de {len(slides)}")
    if colB.button("❌ Salir"):
        st.session_state.clase_activa=False; st.session_state.audio_key=""; st.rerun()
    st.progress((min(idx,len(slides)))/len(slides) if len(slides)>0 else 0)

    if not st.session_state.modo_tarea and idx < len(slides):
        slide=slides[idx]
        ruta=tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
        dibujar_slide(tema, slide["titulo"], ruta)
        st.image(ruta, use_container_width=True)
        st.markdown(f"<div class='slide'><h2>📚 {slide['titulo']}</h2><p style='font-size:18px;'>{slide['texto']}</p><div style='background:#FFD700; color:#000; padding:12px; border-radius:12px; font-weight:bold;'>💡 Ejemplo: {slide['ejemplo']}</div><p>🤯 {slide['dato_curioso']}</p></div>", unsafe_allow_html=True)
        texto_voz=f"{slide['titulo']}. {slide['texto']}. Ejemplo: {slide['ejemplo']}. Ahora te pregunto. {slide['pregunta']}. Te espero."
        if not st.session_state.pregunta_slide_ok:
            hablar_auto(texto_voz, key=f"slide_{idx}")
        st.markdown(f"<div class='pregunta-box'><h3>✋ Te pregunto, como profesor humano:</h3><p><b>{slide['pregunta']}</b></p></div>", unsafe_allow_html=True)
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
                    st.session_state.feedback=f"❌ Casi. Tú marcaste {elegida}, la correcta es {correcta}. {slide['porque']} No te preocupes, así se aprende. Ganaste 2 puntos por intentarlo."
                    st.session_state.puntos+=2; st.session_state.racha=0
                st.session_state.pregunta_slide_ok=True; st.session_state.audio_key=""; st.rerun()
        if st.session_state.feedback and st.session_state.pregunta_slide_ok:
            st.info(st.session_state.feedback)
            hablar_auto(st.session_state.feedback, key=f"feed_slide_{idx}")
            c1,c2=st.columns(2)
            if idx < len(slides)-1:
                if c2.button("➡ Ya entendí, siguiente diapositiva", use_container_width=True):
                    st.session_state.slide_idx+=1; st.session_state.pregunta_slide_ok=False; st.session_state.feedback=""; st.session_state.audio_key=""; st.rerun()
            else:
                if c2.button("📝 Ir a la Tarea Final", use_container_width=True):
                    st.session_state.modo_tarea=True; st.session_state.feedback=""; st.session_state.audio_key=""; st.rerun()

    elif st.session_state.modo_tarea:
        st.markdown("### 📝 Tarea Final - El Tutor te califica como profesor humano")
        if st.session_state.tarea_idx < len(st.session_state.tarea):
            preg=st.session_state.tarea[st.session_state.tarea_idx]
            st.markdown(f"<div class='pregunta-box'><h3>Pregunta {st.session_state.tarea_idx+1} de {len(st.session_state.tarea)}</h3><p><b>{preg['pregunta']}</b></p></div>", unsafe_allow_html=True)
            hablar_auto(f"Pregunta {st.session_state.tarea_idx+1}. {preg['pregunta']}. Marca tu respuesta.", key=f"tarea_voz_{st.session_state.tarea_idx}")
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
                        st.session_state.feedback=f"❌ En esta te equivocaste. Marcaste {elegida}, la correcta es {preg['correcta']}. {preg['porque']} Yo sé que puedes, sigue."
                    st.session_state.audio_key=""; st.rerun()
            if st.session_state.feedback:
                st.info(st.session_state.feedback)
                hablar_auto(st.session_state.feedback, key=f"tarea_feed_{st.session_state.tarea_idx}")
                if st.button("➡ Siguiente pregunta de tarea", use_container_width=True):
                    st.session_state.tarea_idx+=1; st.session_state.feedback=""; st.session_state.audio_key=""; st.rerun()
        else:
            total=len(st.session_state.tarea); buenas=st.session_state.tarea_correctas
            nota=round((buenas/total)*20) if total>0 else 0
            st.balloons()
            st.success(f"🎉 Terminaste la tarea, {st.session_state.get('nombre','amigo')}!")
            st.markdown(f"### Tu nota: **{nota} / 20** - Acertaste {buenas} de {total}")
            if nota>=16: msg="¡Eres un capo! Sigue así, vas para Maestro."
            elif nota>=11: msg="¡Bien! Vas bien, solo repasa un poquito y la próxima sacas 20."
            else: msg="No te rindas. Todos los capos empezaron así. Repasamos juntos otra vez."
            st.info(msg)
            hablar_auto(f"Terminaste tu tarea. Sacaste {nota} de 20. {msg}", key="nota_final")
            st.session_state.tareas+=1
            st.markdown("### 🎬 Videos de apoyo - se ven aquí dentro")
            q1=f"{st.session_state.curso} {tema} explicacion facil".replace(" ","+")
            q2=f"{st.session_state.curso} {tema} ejercicios resueltos".replace(" ","+")
            st.markdown("**1. Explicación**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q1}", height=315)
            st.markdown("**2. Ejercicios**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q2}", height=315)
            if st.button("🏠 Volver al inicio", use_container_width=True):
                st.session_state.clase_activa=False; st.session_state.modo_tarea=False; st.session_state.slide_idx=0; st.rerun()
