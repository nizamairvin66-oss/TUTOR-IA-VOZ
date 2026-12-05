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
        st.warning("Dale a ESCUCHAR CLASE para activar la voz, Chrome bloquea el audio si no lo tocas")
        return
    mp3 = crear_mp3(texto)
    if mp3:
        st.session_state["ultimo_audio"] = key
        st.audio(mp3, format="audio/mp3", autoplay=True)

def despertador_hola_tutor():
    components.html("""
    <div style="background:#1c1c2e; border:2px solid #FFD700; border-radius:16px; padding:16px; text-align:center; font-family:sans-serif;">
      <div id="estado" style="color:white; font-size:18px; font-weight:bold;">Tutor dormido - Di: Hola Tutor</div>
      <div id="escuchado" style="color:#FFD700; font-size:15px; margin-top:8px;"></div>
      <button onclick="iniciar()" style="background:#FFD700; color:black; font-weight:900; border:none; border-radius:12px; padding:12px 20px; font-size:16px; margin-top:10px; cursor:pointer;">ACTIVAR HOLA TUTOR</button>
      <p style="color:#AAAAAA; font-size:13px;">Si dices Hola Tutor por error, te pregunta Me llamaste? Si no respondes, se vuelve a dormir.</p>
      <button onclick="dormir()" style="background:#333; color:white; border:1px solid #666; border-radius:12px; padding:8px 16px; margin-top:5px; cursor:pointer;">Dormir Tutor</button>
    </div>
    <script>
    let rec = null;
    let escuchando = false;
    let esperandoConfirmacion = false;
    let timerDormir = null;
    function hablarTexto(texto){
      let u = new SpeechSynthesisUtterance(texto);
      u.lang = 'es-PE'; u.rate = 0.95;
      speechSynthesis.speak(u);
    }
    function dormir(){
      esperandoConfirmacion = false;
      clearTimeout(timerDormir);
      document.getElementById('estado').innerText = 'Tutor dormido - Di: Hola Tutor';
      document.getElementById('estado').style.color = 'white';
    }
    function iniciar(){
      if(!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)){
        document.getElementById('estado').innerText = 'Usa Chrome, tu navegador no soporta esto';
        return;
      }
      let SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      rec = new SR();
      rec.lang = 'es-PE';
      rec.continuous = true;
      rec.interimResults = false;
      rec.onresult = function(e){
        let texto = e.results[e.results.length-1][0].transcript.toLowerCase();
        document.getElementById('escuchado').innerText = 'Escuche: ' + texto;
        if(!esperandoConfirmacion && texto.includes('hola tutor')){
          esperandoConfirmacion = true;
          document.getElementById('estado').innerText = 'Me llamaste? Di Si para despertarme, o No para seguir dormido';
          document.getElementById('estado').style.color = '#FFD700';
          hablarTexto('Me llamaste? Di si para despertarme, o no para seguir dormido');
          clearTimeout(timerDormir);
          timerDormir = setTimeout(()=>{ dormir(); }, 8000);
          return;
        }
        if(esperandoConfirmacion){
          if(texto.includes('si') || texto.includes('despierta')){
            esperandoConfirmacion = false;
            clearTimeout(timerDormir);
            document.getElementById('estado').innerText = 'Despierto! Que quieres aprender hoy?';
            document.getElementById('estado').style.color = '#00FF88';
            hablarTexto('Perfecto, ya estoy despierto. Que tema quieres aprender hoy?');
          } else if(texto.includes('no')){
            hablarTexto('Ok, me vuelvo a dormir. Cuando me necesites, dime Hola Tutor.');
            dormir();
          }
        }
      };
      rec.onend = function(){ if(escuchando){ try{rec.start()}catch(e){} } };
      rec.onerror = function(){ if(escuchando){ setTimeout(()=>{try{rec.start()}catch(e){}}, 1000); } };
      escuchando = true;
      rec.start();
      document.getElementById('estado').innerText = 'Listo - Di: Hola Tutor';
      document.getElementById('estado').style.color = '#00FF88';
    }
    </script>
    """, height=210)

def modo_ingles_vivo(tema):
    st.markdown("### ENGLISH LIVE - Habla con tu Tutor en vivo")
    st.info("Dale a START SPEAKING. El Tutor te va a hablar en ingles, tu le respondes con tu voz, y el te corrige la pronunciacion al instante.")
    components.html("""
    <div style="background:#1c1c2e; border:2px solid #00E5FF; border-radius:16px; padding:18px; text-align:center; font-family:sans-serif;">
      <div id="tutorDice" style="color:#FFD700; font-size:20px; font-weight:bold;">Hi! I am your English Tutor. Press START and talk to me.</div>
      <div id="tuDices" style="color:white; font-size:16px; margin-top:12px;">Tu dijiste: ...</div>
      <div id="correccion" style="color:#00FF88; font-size:16px; margin-top:10px;"></div>
      <button onclick="empezarIngles()" style="background:#00E5FF; color:black; font-weight:900; border:none; border-radius:12px; padding:14px 22px; font-size:17px; margin-top:14px; cursor:pointer;">START SPEAKING - HABLAR EN VIVO</button>
      <button onclick="pararIngles()" style="background:#333; color:white; border:1px solid #666; border-radius:12px; padding:10px 18px; margin-top:8px; cursor:pointer;">Stop</button>
      <p style="color:#AAAAAA; font-size:13px; margin-top:10px;">Habla en ingles. Si no entiendes, di: I dont understand, y te explico en espanol.</p>
    </div>
    <script>
    let rec2 = null;
    let activo2 = false;
    let paso = 0;
    let preguntas = [
      "Hello! What is your name? Please tell me your name.",
      "Nice to meet you! How old are you?",
      "Great! What is your favorite color?",
      "Very good! Can you say: I want to learn English?",
      "Excellent! Repeat after me: I can speak English very well.",
      "Amazing! Now tell me, what did you learn today?"
    ];
    function hablarIngles(texto){
      let u = new SpeechSynthesisUtterance(texto);
      u.lang = 'en-US'; u.rate = 0.85;
      speechSynthesis.speak(u);
    }
    function hablarEspanol(texto){
      let u = new SpeechSynthesisUtterance(texto);
      u.lang = 'es-PE'; u.rate = 0.95;
      speechSynthesis.speak(u);
    }
    function pararIngles(){ activo2 = false; if(rec2){ try{rec2.stop()}catch(e){} } document.getElementById('tutorDice').innerText = 'See you soon! Bye!'; hablarIngles('See you soon! Bye!'); }
    function empezarIngles(){
      if(!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)){ document.getElementById('tutorDice').innerText = 'Usa Chrome, tu navegador no soporta voz en vivo'; return; }
      let SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      rec2 = new SR();
      rec2.lang = 'en-US';
      rec2.continuous = true;
      rec2.interimResults = false;
      activo2 = true;
      paso = 0;
      document.getElementById('tutorDice').innerText = preguntas[0];
      hablarIngles(preguntas[0]);
      rec2.onresult = function(e){
        let texto = e.results[e.results.length-1][0].transcript;
        let bajo = texto.toLowerCase();
        document.getElementById('tuDices').innerText = 'Tu dijiste: ' + texto;
        if(bajo.includes('i dont understand') || bajo.includes('no entiendo') || bajo.includes('no se')){
          document.getElementById('correccion').innerText = 'No te preocupes, te explico en espanol y repetimos.';
          hablarEspanol('No te preocupes, vamos despacio. Repite conmigo en ingles.');
          setTimeout(function(){ hablarIngles(preguntas[paso]); }, 2500);
          return;
        }
        if(texto.length < 3){
          document.getElementById('correccion').innerText = 'Te escuche muy bajito, habla mas fuerte por favor.';
          hablarIngles('I can not hear you. Please speak louder.');
          return;
        }
        document.getElementById('correccion').innerText = 'Muy bien! Tu pronunciacion va muy bien. Siguiente pregunta...';
        hablarIngles('Very good! Your pronunciation is great! Next question.');
        paso = paso + 1;
        if(paso >= preguntas.length){
          paso = 0;
          document.getElementById('tutorDice').innerText = 'You finished! You are amazing! Lets practice again.';
          setTimeout(function(){ hablarIngles('You finished! You are amazing! Lets practice again. ' + preguntas[0]); }, 2500);
        } else {
          setTimeout(function(){
            document.getElementById('tutorDice').innerText = preguntas[paso];
            hablarIngles(preguntas[paso]);
          }, 2500);
        }
      };
      rec2.onend = function(){ if(activo2){ try{rec2.start()}catch(e){} } };
      rec2.onerror = function(){ if(activo2){ setTimeout(function(){ try{rec2.start()}catch(e){} }, 1000); } };
      rec2.start();
    }
    </script>
    """, height=280)

def tutor_vivo_todo(curso, tema):
    st.markdown("### TUTOR EN VIVO - Habla conmigo, no me leas")
    st.info(f"Estamos en {curso} - Tema: {tema}. Dale a HABLAR EN VIVO. Yo te explico hablando, tu me respondes hablando, y yo te corrijo al instante.")
    html_vivo = """
    <div style="background:#1c1c2e; border:2px solid #FFD700; border-radius:16px; padding:18px; text-align:center; font-family:sans-serif;">
      <div id="tutorVivoDice" style="color:#FFD700; font-size:20px; font-weight:bold;">Hola! Soy tu Tutor en vivo. Dale a HABLAR EN VIVO.</div>
      <div id="tuDicesVivo" style="color:white; font-size:16px; margin-top:12px;">Tu dijiste: ...</div>
      <div id="correccionVivo" style="color:#00FF88; font-size:16px; margin-top:10px;"></div>
      <button onclick="empezarVivo()" style="background:#FFD700; color:black; font-weight:900; border:none; border-radius:12px; padding:14px 22px; font-size:17px; margin-top:14px; cursor:pointer;">HABLAR EN VIVO</button>
      <button onclick="pararVivo()" style="background:#333; color:white; border:1px solid #666; border-radius:12px; padding:10px 18px; margin-top:8px; cursor:pointer;">Parar</button>
      <p style="color:#AAAAAA; font-size:13px; margin-top:10px;">Si no entiendes, di: No entiendo. Si quieres que repita, di: Repite por favor.</p>
    </div>
    <script>
    let recVivo = null;
    let activoVivo = false;
    let pasoVivo = 0;
    let CURSO_VIVO = "CURSO_AQUI";
    let TEMA_VIVO = "TEMA_AQUI";
    let preguntasVivo = [
      "Hola! Hoy vamos a aprender " + TEMA_VIVO + " en " + CURSO_VIVO + ". Dime, que sabes ya de este tema?",
      "Muy bien! Ahora dime con tus palabras, que crees que significa " + TEMA_VIVO + "?",
      "Excelente! Ahora te hago una pregunta: dame un ejemplo de " + TEMA_VIVO + " en tu vida diaria.",
      "Perfecto! Ahora repite conmigo lo mas importante de " + TEMA_VIVO + ".",
      "Genial! Ultima pregunta: si tuvieras que explicarle " + TEMA_VIVO + " a tu amigo, que le dirias?"
    ];
    function hablarVivo(texto, idioma){
      let u = new SpeechSynthesisUtterance(texto);
      u.lang = idioma; u.rate = 0.92;
      speechSynthesis.speak(u);
    }
    function pararVivo(){ activoVivo = false; if(recVivo){ try{recVivo.stop()}catch(e){} } document.getElementById('tutorVivoDice').innerText = 'Muy bien, descansa un ratito. Cuando quieras seguimos.'; hablarVivo('Muy bien, descansa un ratito. Cuando quieras seguimos.', 'es-PE'); }
    function empezarVivo(){
      if(!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)){ document.getElementById('tutorVivoDice').innerText = 'Usa Chrome, tu navegador no soporta voz en vivo'; return; }
      let SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      recVivo = new SR();
      recVivo.lang = 'es-PE';
      recVivo.continuous = true;
      recVivo.interimResults = false;
      activoVivo = true;
      pasoVivo = 0;
      document.getElementById('tutorVivoDice').innerText = preguntasVivo[0];
      hablarVivo(preguntasVivo[0], 'es-PE');
      recVivo.onresult = function(e){
        let texto = e.results[e.results.length-1][0].transcript;
        let bajo = texto.toLowerCase();
        document.getElementById('tuDicesVivo').innerText = 'Tu dijiste: ' + texto;
        if(bajo.includes('no entiendo') || bajo.includes('no se') || bajo.includes('no entendi')){
          document.getElementById('correccionVivo').innerText = 'Tranquilo, te lo explico mas facil y con un ejemplo.';
          hablarVivo('Tranquilo, te lo explico mas facil. Piensa en un ejemplo de tu vida diaria, y dime que se te ocurre.', 'es-PE');
          return;
        }
        if(bajo.includes('repite')){
          document.getElementById('correccionVivo').innerText = 'Claro, te repito la pregunta.';
          hablarVivo(preguntasVivo[pasoVivo], 'es-PE');
          return;
        }
        if(texto.length < 3){
          document.getElementById('correccionVivo').innerText = 'Te escuche bajito, habla un poquito mas fuerte.';
          hablarVivo('Te escuche bajito, habla un poquito mas fuerte por favor.', 'es-PE');
          return;
        }
        document.getElementById('correccionVivo').innerText = 'Muy bien! Vas excelente! Siguiente pregunta...';
        hablarVivo('Muy bien! Vas excelente! Ahora la siguiente pregunta.', 'es-PE');
        pasoVivo = pasoVivo + 1;
        if(pasoVivo >= preguntasVivo.length){
          pasoVivo = 0;
          document.getElementById('tutorVivoDice').innerText = 'Terminaste! Eres un capo! Vamos a practicar otra vez.';
          setTimeout(function(){ hablarVivo('Terminaste! Eres un capo! Vamos a practicar otra vez. ' + preguntasVivo[0], 'es-PE'); }, 2500);
        } else {
          setTimeout(function(){
            document.getElementById('tutorVivoDice').innerText = preguntasVivo[pasoVivo];
            hablarVivo(preguntasVivo[pasoVivo], 'es-PE');
          }, 2500);
        }
      };
      recVivo.onend = function(){ if(activoVivo){ try{recVivo.start()}catch(e){} } };
      recVivo.onerror = function(){ if(activoVivo){ setTimeout(function(){ try{recVivo.start()}catch(e){} }, 1000); } };
      recVivo.start();
    }
    </script>
    """
    html_vivo = html_vivo.replace("CURSO_AQUI", curso).replace("TEMA_AQUI", tema)
    components.html(html_vivo, height=290)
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

def limpiar_json(txt):
    b = chr(96)*3
    txt = txt.replace(b+"json","").replace(b,"").strip()
    return txt

def generar_clase(API_KEY, curso, nivel, tema):
    prompt = "Eres un profesor humano experto en " + curso + ", nivel " + nivel + ". Tema: " + tema + ". Devuelve SOLO JSON, sin texto fuera. Formato exacto: " + '{"slides": [{"titulo":"1. Que es","texto":"Explicacion larga de 6 lineas","ejemplo":"Ejemplo real","dato_curioso":"Dato","pregunta":"Pregunta","opciones":["A1","B1","C1","D1"],"correcta":"A","porque":"Porque"}]} ' + "Haz 6 slides asi. Slide 1 Que es, Slide 2 Partes, Slide 3 Paso a paso, Slide 4 Ejemplo resuelto, Slide 5 Errores comunes, Slide 6 Para que sirve."
    for intento in range(3):
        txt = llamar_groq(API_KEY, prompt)
        txt = limpiar_json(txt)
        try:
            data = json.loads(txt)
            if isinstance(data, dict) and "slides" in data and len(data["slides"]) >= 3:
                return data
            if isinstance(data, list) and len(data) >= 3:
                return {"slides": data}
        except:
            pass
    return None

def generar_tarea(API_KEY, curso, nivel, tema):
    prompt = "Eres profesor en " + curso + " nivel " + nivel + ". Tema " + tema + ". Devuelve SOLO JSON: " + '{"tarea": [{"pregunta":"...","opciones":["...","...","...","..."],"correcta":"B","porque":"Explicacion corta"}]} ' + "Haz EXACTAMENTE 10 ejercicios de practica de " + tema + ", adaptados a " + curso + " y nivel " + nivel + ". Los 3 primeros faciles, los 4 siguientes intermedios, los 3 ultimos dificiles. Cada pregunta diferente, con alternativas A, B, C, D."
    txt = llamar_groq(API_KEY, prompt)
    txt = limpiar_json(txt)
    try:
        return json.loads(txt)["tarea"]
    except:
        return []

def dibujar_slide(tema, titulo, ruta):
    try:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7,3.2))
        fig.patch.set_facecolor("#1a1a2e"); ax.set_facecolor("#1a1a2e")
        ax.set_xlim(0,10); ax.set_ylim(0,6); ax.axis("off")
        t=tema.lower()
        if "ecuacion" in t or "lineal" in t:
            ax.plot([1,9],[1,5], color="#FFD700", linewidth=4)
            ax.text(5,5.5,"Ecuacion lineal: y = 2x + 3", color="white", ha="center", fontsize=13, weight="bold")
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

st.markdown("### Hola Tutor - Con confirmacion, no se confunde")
st.caption("Dale 1 vez a ACTIVAR. Si dices Hola Tutor por error, te pregunta Me llamaste? y si no dices Si, se duerme solo.")
despertador_hola_tutor()
if not st.session_state.clase_activa:
    st.markdown('<div class="titulo-neon">TUTOR IA <br><span>APRENDE JUGANDO</span></div>', unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;'>Habla con tu Tutor en vivo, como un profesor de verdad</p>", unsafe_allow_html=True)
    nombre = st.text_input("Como te llamas?", placeholder="Escribe tu nombre")
    if nombre: st.success(f"Hola {nombre}")
    else: nombre="amigo"
    c1,c2,c3,c4=st.columns(4)
    with c1: st.markdown(f"<div class='card'><p>Puntos</p><h2>{st.session_state.puntos}</h2></div>", unsafe_allow_html=True)
    with c2:
        nivel_txt="Aprendiz" if st.session_state.puntos<50 else "Pro" if st.session_state.puntos<150 else "Maestro"
        st.markdown(f"<div class='card'><p>Nivel</p><h2>{nivel_txt}</h2></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='card'><p>Racha</p><h2>{st.session_state.racha}</h2></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div class='card'><p>Tareas</p><h2>{st.session_state.tareas}</h2></div>", unsafe_allow_html=True)
    st.progress(min(st.session_state.puntos,100)/100)
    curso=st.selectbox("Elige tu curso", CURSOS_TODOS)
    nivel=st.selectbox("Elige tu nivel", ["Basico","Intermedio","Avanzado","Universitario"])
    tema=st.text_input("Que tema quieres aprender hoy?", placeholder="Ej: Ecuaciones lineales, El verbo, El sistema digestivo...")
    if not tema:
        tema="Tema general de " + curso
    if curso == "Inglés":
        st.success("Modo INGLES EN VIVO - Habla en ingles conmigo")
        modo_ingles_vivo(tema)
    else:
        tutor_vivo_todo(curso, tema)
    st.markdown("---")
    st.caption("Arriba hablas en vivo con tu Tutor. Abajo tienes tambien las diapositivas y los 10 ejercicios si quieres practicar escribiendo.")
    if st.button("INICIAR CLASE", use_container_width=True):
        if not API_KEY: st.warning("Pon tu API KEY")
        else:
            with st.spinner("Tu profesor esta preparando tu clase completa + tus 10 ejercicios... espera 15 segundos..."):
                data=generar_clase(API_KEY, curso, nivel, tema)
                tarea=generar_tarea(API_KEY, curso, nivel, tema)
                if not data or "slides" not in data: st.error("Groq se confundio, dale a INICIAR CLASE de nuevo")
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
    colA.markdown(f"### {st.session_state.curso} | {tema} - Diapositiva {min(idx+1,len(slides))} de {len(slides)}")
    if colB.button("Salir"):
        st.session_state.clase_activa=False; st.rerun()
    st.progress((min(idx,len(slides)))/len(slides) if len(slides)>0 else 0)

    if not st.session_state.audio_activado:
        if st.button("ESCUCHAR CLASE - Dale aqui para que suene la voz", use_container_width=True):
            st.session_state.audio_activado=True; st.session_state.ultimo_audio=""; st.rerun()
    else:
        st.success("Voz activada - Ahora el tutor te va a hablar en cada parte")

    if not st.session_state.modo_tarea and not st.session_state.modo_sustentar and idx < len(slides):
        slide=slides[idx]
        ruta=tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
        dibujar_slide(tema, slide["titulo"], ruta)
        st.image(ruta, use_container_width=True)
        st.markdown(f"<div class='slide'><h2>{slide['titulo']}</h2><p style='font-size:18px; line-height:1.6;'>{slide['texto']}</p><div style='background:#FFD700; color:#000; padding:12px; border-radius:12px; font-weight:bold;'>Ejemplo: {slide['ejemplo']}</div><p>{slide['dato_curioso']}</p></div>", unsafe_allow_html=True)
        texto_voz=f"{slide['titulo']}. {slide['texto']}. Ejemplo: {slide['ejemplo']}. Ahora te pregunto. {slide['pregunta']}"
        if not st.session_state.pregunta_slide_ok:
            hablar(texto_voz, key=f"slide_{idx}")
        st.markdown(f"<div class='pregunta-box'><h3>Te pregunto:</h3><p><b>{slide['pregunta']}</b></p></div>", unsafe_allow_html=True)
        letras=["A","B","C","D"]
        op = st.radio("Marca tu respuesta:", [f"{letras[i]} - {slide['opciones'][i]}" for i in range(4)], key=f"preg_slide_{idx}", index=None)
        if st.button("Confirmar mi respuesta", use_container_width=True):
            if op is None: st.warning("Marca una primero")
            else:
                elegida=op[0]; correcta=slide["correcta"]
                if elegida==correcta:
                    st.session_state.feedback=f"MUY BIEN! Correcto. {slide['porque']} Ganaste 10 puntos."
                    st.session_state.puntos+=10; st.session_state.racha+=1
                else:
                    st.session_state.feedback=f"Casi. Tu marcaste {elegida}, la correcta es {correcta}. {slide['porque']} Te lo explico de nuevo: {slide['texto'][:400]}"
                    st.session_state.puntos+=2; st.session_state.racha=0
                st.session_state.pregunta_slide_ok=True; st.session_state.ultimo_audio=""; st.rerun()
        if st.session_state.feedback and st.session_state.pregunta_slide_ok:
            st.info(st.session_state.feedback)
            hablar(st.session_state.feedback, key=f"feed_slide_{idx}")
            if st.button("No entendi, explicamelo otra vez con voz", use_container_width=True):
                st.session_state.ultimo_audio=""; st.rerun()
            if idx < len(slides)-1:
                if st.button("Ya entendi, siguiente diapositiva", use_container_width=True):
                    st.session_state.slide_idx+=1; st.session_state.pregunta_slide_ok=False; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()
            else:
                if st.button("Ir a los 10 Ejercicios de Prueba", use_container_width=True):
                    st.session_state.modo_tarea=True; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()

    elif st.session_state.modo_tarea and not st.session_state.modo_sustentar:
        st.markdown("### 10 Ejercicios de Prueba - El Tutor te califica con voz")
        if st.session_state.tarea_idx < len(st.session_state.tarea):
            preg=st.session_state.tarea[st.session_state.tarea_idx]
            st.markdown(f"<div class='pregunta-box'><h3>Ejercicio {st.session_state.tarea_idx+1} de {len(st.session_state.tarea)}</h3><p><b>{preg['pregunta']}</b></p></div>", unsafe_allow_html=True)
            hablar(f"Ejercicio {st.session_state.tarea_idx+1}. {preg['pregunta']}. Marca tu respuesta.", key=f"tarea_voz_{st.session_state.tarea_idx}")
            letras=["A","B","C","D"]
            op2=st.radio("Marca:", [f"{letras[i]} - {preg['opciones'][i]}" for i in range(4)], key=f"tarea_{st.session_state.tarea_idx}", index=None)
            if st.button("Entregar esta respuesta", use_container_width=True):
                if op2 is None: st.warning("Marca una")
                else:
                    elegida=op2[0]
                    if elegida==preg["correcta"]:
                        st.session_state.feedback=f"EXCELENTE! Correcto. {preg['porque']}"
                        st.session_state.tarea_correctas+=1; st.session_state.puntos+=10
                    else:
                        st.session_state.feedback=f"Te equivocaste. Marcaste {elegida}, la correcta es {preg['correcta']}. {preg['porque']} Te lo explico de nuevo con calma para que lo entiendas."
                    st.session_state.ultimo_audio=""; st.rerun()
            if st.session_state.feedback:
                st.info(st.session_state.feedback)
                hablar(st.session_state.feedback, key=f"tarea_feed_{st.session_state.tarea_idx}")
                if st.button("Siguiente ejercicio", use_container_width=True):
                    st.session_state.tarea_idx+=1; st.session_state.feedback=""; st.session_state.ultimo_audio=""; st.rerun()
        else:
            total=len(st.session_state.tarea); buenas=st.session_state.tarea_correctas
            nota=round((buenas/total)*20) if total>0 else 0
            st.balloons()
            st.success(f"Terminaste los 10 ejercicios, {st.session_state.get('nombre','amigo')}!")
            st.markdown(f"### Tu nota: **{nota} / 20** - Acertaste {buenas} de {total}")
            if nota>=16: msg="Eres un capo! Sigue asi."
            elif nota>=11: msg="Bien! Vas bien, solo repasa un poquito."
            else: msg="No te rindas. Vamos a repasarlo juntos otra vez."
            st.info(msg)
            hablar(f"Terminaste. Sacaste {nota} de 20. {msg}", key="nota_final")
            st.session_state.tareas+=1
            st.markdown("### Videos de apoyo - se ven aqui dentro")
            q1=f"{st.session_state.curso} {tema} explicacion facil".replace(" ","+")
            q2=f"{st.session_state.curso} {tema} ejercicios resueltos".replace(" ","+")
            st.markdown("**1. Explicacion**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q1}", height=315)
            st.markdown("**2. Ejercicios**"); components.iframe(f"https://www.youtube.com/embed?listType=search&list={q2}", height=315)
            if st.button("Sustentarlo con foto o PDF de tu cuaderno", use_container_width=True):
                st.session_state.modo_sustentar=True; st.session_state.ultimo_audio=""; st.rerun()
            if st.button("Volver al inicio", use_container_width=True):
                st.session_state.clase_activa=False; st.session_state.modo_tarea=False; st.session_state.slide_idx=0; st.rerun()

    elif st.session_state.modo_sustentar:
        st.markdown("### Sustenta tu tarea - Sube foto o PDF")
        st.write("Sube foto de tu cuaderno o tu PDF. El Tutor lo revisa y con VOZ te dice donde estas mal.")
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
                if st.button("Que el Tutor revise mi PDF", use_container_width=True):
                    with st.spinner("El Tutor esta revisando..."):
                        correccion = llamar_groq(API_KEY, f"Eres profesor de {st.session_state.curso}, tema {tema}. El alumno entrego este trabajo: {texto_pdf}. Califica del 0 al 20, dime donde esta mal paso a paso, y vuelve a explicar lo que no entendio, como profesor humano y con carino. Max 8 lineas.")
                        st.info(correccion)
                        hablar(correccion, key="correccion_pdf")
            else:
                st.image(archivo, width=300)
                if st.button("Que el Tutor revise mi foto", use_container_width=True):
                    with st.spinner("El Tutor esta viendo tu foto..."):
                        b64_img = base64.b64encode(archivo.getvalue()).decode()
                        url="https://api.groq.com/openai/v1/chat/completions"
                        head={"Authorization": f"Bearer {API_KEY}", "Content-Type":"application/json"}
                        data={"model":MODELO_VISION, "messages":[{"role":"user","content":[{"type":"text","text":f"Eres profesor de {st.session_state.curso}, tema {tema}. Mira esta foto de la tarea del alumno. Califica 0-20, dime donde esta mal paso a paso y vuelve a explicar lo que no entendio, como profesor humano. Max 8 lineas."},{"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64_img}"}}]}]}
                        r=requests.post(url, headers=head, json=data, timeout=90)
                        d=r.json()
                        corr = d["choices"][0]["message"]["content"] if "choices" in d else "No pude ver la foto, intenta de nuevo"
                        st.info(corr)
                        hablar(corr, key="correccion_foto")
        if st.button("Volver al inicio", use_container_width=True):
            st.session_state.clase_activa=False; st.session_state.modo_tarea=False; st.session_state.modo_sustentar=False; st.rerun()