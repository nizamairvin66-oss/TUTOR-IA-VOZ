import streamlit as st
import urllib.parse
import streamlit.components.v1 as components

st.set_page_config(page_title="Tutor IA", page_icon="🎓")
st.title("🎓 Tutor IA")
st.write("Tu tutor que explica, pone videos y deja tarea en PDF")

# --- 1. ELEGIR CURSO ---
curso = st.selectbox("Curso", ["Matemáticas", "Comunicación", "Ciencia", "Historia", "Inglés", "Otro"])
nivel = st.selectbox("Nivel", ["Primaria", "Secundaria", "Preuniversitario"])
tema = st.text_input("Tema que quieres aprender", placeholder="Ej: Pitágoras, Fotosíntesis, Comprensión lectora")
cantidad = st.number_input("¿Cuántos ejercicios?", min_value=1, max_value=10, value=5)

if st.button("Iniciar Clase 🚀"):
    if tema == "":
        st.warning("Escribe un tema primero")
    else:
        st.session_state["curso"] = curso
        st.session_state["nivel"] = nivel
        st.session_state["tema"] = tema
        st.session_state["cantidad_ejercicios"] = cantidad
        # Aquí va tu clase generada con IA o texto
        st.session_state["clase"] = f"""
### Clase de {curso} - {tema} ({nivel})

**1. ¿Qué es?**
Hoy vamos a aprender {tema} de forma fácil.

**2. Explicación paso a paso:**
Paso 1: Entendemos el concepto de {tema}
Paso 2: Vemos un ejemplo fácil
Paso 3: Practicamos juntos

**3. Ejemplo:**
Ejemplo de {tema} explicado paso a paso.

**4. Truco para recordar:**
Recuerda siempre repasar con un ejemplo.
"""
        st.rerun()

# --- 2. MOSTRAR CLASE ---
if "clase" in st.session_state:
    st.markdown("---")
    st.subheader("Tu clase de hoy")
    st.markdown(st.session_state["clase"])

    curso = st.session_state.get("curso", "Matemáticas")
    tema = st.session_state.get("tema", "")
    nivel = st.session_state.get("nivel", "Secundaria")
    cantidad = st.session_state.get("cantidad_ejercicios", 5)

    # --- 3. VIDEOS PARA TODOS LOS CURSOS SEGÚN EL TEMA ---
    st.markdown("---")
    st.subheader("🎬 Videos para entender mejor")
    st.write(f"Videos para **{curso} - {tema} - {nivel}**")

    if curso == "Matemáticas":
        q1 = f"{tema} explicación fácil matemáticas {nivel}"
        q2 = f"{tema} ejercicios resueltos paso a paso"
        q3 = f"{tema} ejemplos fáciles"
    elif curso == "Comunicación":
        q1 = f"{tema} comunicación explicación fácil {nivel}"
        q2 = f"{tema} ejemplos comunicación"
        q3 = f"{tema} resumen fácil"
    elif curso in ["Ciencia", "Ciencias"]:
        q1 = f"{tema} ciencia experimento explicación {nivel}"
        q2 = f"{tema} ejemplos ciencia fácil"
        q3 = f"{tema} experimento casero"
    elif curso == "Historia":
        q1 = f"{tema} historia explicación fácil"
        q2 = f"{tema} resumen historia"
        q3 = f"{tema} documental corto"
    elif curso == "Inglés":
        q1 = f"{tema} inglés explicación fácil"
        q2 = f"{tema} inglés ejemplos"
        q3 = f"{tema} inglés pronunciación"
    else:
        q1 = f"{curso} {tema} explicación fácil {nivel}"
        q2 = f"{curso} {tema} ejercicios resueltos"
        q3 = f"{curso} {tema} ejemplos"

    def mostrar_video(titulo, busqueda):
        st.markdown(f"**{titulo}**")
        b = urllib.parse.quote_plus(busqueda)
        components.iframe(f"https://www.youtube.com/embed?listType=search&list={b}", height=315)
        st.link_button(f"🔎 Ver más videos de: {busqueda}", f"https://www.youtube.com/results?search_query={b}")

    mostrar_video("1. Explicación del tema", q1)
    mostrar_video("2. Ejercicios resueltos / Ejemplos", q2)
    mostrar_video("3. Más ejemplos / Resumen", q3)

    # --- 4. TAREA EN PDF PARA COMPLETAR DENTRO DEL TUTOR IA ---
    st.markdown("---")
    st.subheader("📝 Tarea para resolver - En PDF")

    if st.button("📄 Generar PDF de la Tarea"):
        try:
            from fpdf import FPDF
            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(0, 10, f"Tarea de {curso}", ln=True, align="C")
            pdf.set_font("Arial", "", 12)
            pdf.cell(0, 10, f"Tema: {tema}", ln=True)
            pdf.cell(0, 10, "Nombre: _________________________  Fecha: __________", ln=True)
            pdf.ln(5)
            for i in range(1, cantidad + 1):
                pdf.set_font("Arial", "B", 12)
                pdf.cell(0, 10, f"Ejercicio {i}:", ln=True)
                pdf.set_font("Arial", "", 12)
                pdf.cell(0, 10, "Enunciado: ________________________________________", ln=True)
                pdf.cell(0, 10, "A) ______   B) ______   C) ______   D) ______", ln=True)
                pdf.cell(0, 10, "Marca con X:  A [ ]  B [ ]  C [ ]  D [ ]", ln=True)
                pdf.cell(0, 10, "Respuesta: ________________________________________", ln=True)
                pdf.cell(0, 10, "Procedimiento:", ln=True)
                pdf.cell(0, 8, "__________________________________________________", ln=True)
                pdf.cell(0, 8, "__________________________________________________", ln=True)
                pdf.ln(5)
            pdf_bytes = pdf.output(dest="S").encode("latin-1", errors="ignore")
            st.session_state["pdf_tarea"] = pdf_bytes
            st.success("PDF creado ✅")
        except Exception as e:
            st.error(f"Falta librería fpdf2. Pon en requirements.txt: fpdf2. Error: {e}")

    if "pdf_tarea" in st.session_state:
        st.download_button("⬇️ Descargar Tarea en PDF", data=st.session_state["pdf_tarea"], file_name=f"Tarea_{curso}_{tema}.pdf", mime="application/pdf")

    st.markdown("**Sube tu tarea completada (PDF o foto)**")
    archivo_completado = st.file_uploader("Sube tu PDF completado", type=["pdf", "png", "jpg", "jpeg"], key="pdf_completado")
    if archivo_completado is not None:
        if archivo_completado.type == "application/pdf":
            st.success(f"PDF recibido: {archivo_completado.name} ✅")
        else:
            st.image(archivo_completado, caption="Tu tarea completada", width=300)
            st.success("Imagen recibida ✅")

    st.markdown("**O responde aquí mismo:**")
    for i in range(1, cantidad + 1):
        st.markdown(f"**Ejercicio {i}**")
        st.radio(f"Marca alternativa {i}", ["A", "B", "C", "D"], key=f"alt_pdf_{i}", horizontal=True)
        if curso == "Matemáticas":
            st.number_input(f"Tu respuesta {i}", key=f"resp_pdf_{i}", step=0.1)
        else:
            st.text_input(f"Tu respuesta {i}", key=f"resp_pdf_{i}")
        st.file_uploader(f"Sube foto de tu procedimiento {i} (opcional)", type=["png", "jpg", "jpeg", "pdf"], key=f"foto_{i}")

    if st.button("Entregar tarea ✅", key="entregar_pdf"):
        st.success("¡Tarea entregada! Tu tutor la va a revisar.")
        st.balloons()