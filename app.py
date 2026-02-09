import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="La Manada Feliz", layout="wide", initial_sidebar_state="collapsed")
DB_FILE = 'inventario_santuario_final.csv'

METAS = {"Comida": 25, "Medicina": 10, "Otros": 15}
TOTAL_META = 50

# --- GESTIÓN DE ESTADO ---
if 'df_inventario' not in st.session_state:
    if os.path.exists(DB_FILE):
        st.session_state.df_inventario = pd.read_csv(DB_FILE)
    else:
        # Datos semilla
        data = {
            'Producto': ['Croquetas Adulto', 'Galletas Premio', 'Ivermectina', 'Gasas', 'Juguetes', 'Cloro', 'Escobas'],
            'Categoria': ['Comida', 'Comida', 'Medicina', 'Medicina', 'Otros', 'Otros', 'Otros'],
            'Cantidad': [20, 3, 8, 40, 5, 5, 2],
            'Unidad': ['Sacos', 'Cajas', 'Frascos', 'Paquetes', 'Piezas', 'Galones', 'Piezas']
        }
        st.session_state.df_inventario = pd.DataFrame(data)

if 'cambios_sin_guardar' not in st.session_state:
    st.session_state.cambios_sin_guardar = False


# --- FUNCIONES ---

def guardar_en_disco():
    st.session_state.df_inventario.to_csv(DB_FILE, index=False)
    st.session_state.cambios_sin_guardar = False
    st.toast("Cambios guardados exitosamente", icon="💾")


def deshacer_cambios():
    """Vuelve a cargar los datos desde el disco, ignorando los cambios en memoria."""
    if os.path.exists(DB_FILE):
        st.session_state.df_inventario = pd.read_csv(DB_FILE)

        # IMPORTANTE: También debemos resetear los inputs manuales
        # Buscamos todas las llaves que empiecen con 'input_' y las actualizamos
        df = st.session_state.df_inventario
        for index, row in df.iterrows():
            key = f"input_{row['Producto']}"
            if key in st.session_state:
                st.session_state[key] = row['Cantidad']

        st.session_state.cambios_sin_guardar = False
        st.toast("Cambios revertidos. Volvimos al último guardado.", icon="🔄")


def ajustar_cantidad_botones(nombre_producto, delta):
    df = st.session_state.df_inventario
    idx = df[df['Producto'] == nombre_producto].index

    if not idx.empty:
        i = idx[0]
        nuevo_val = max(0, df.at[i, 'Cantidad'] + delta)
        df.at[i, 'Cantidad'] = nuevo_val

        # Sincronizar input visual
        key_input = f"input_{nombre_producto}"
        st.session_state[key_input] = nuevo_val

        st.session_state.cambios_sin_guardar = True


def actualizar_desde_input(nombre_producto, key_input):
    nuevo_valor = st.session_state[key_input]
    df = st.session_state.df_inventario
    idx = df[df['Producto'] == nombre_producto].index
    if not idx.empty:
        df.at[idx[0], 'Cantidad'] = nuevo_valor
        st.session_state.cambios_sin_guardar = True


def agregar_nuevo(nombre, cat, cant, unit):
    nuevo = pd.DataFrame([{'Producto': nombre, 'Categoria': cat, 'Cantidad': cant, 'Unidad': unit}])
    st.session_state.df_inventario = pd.concat([st.session_state.df_inventario, nuevo], ignore_index=True)
    st.session_state.cambios_sin_guardar = True


def obtener_consejo(actual, meta, categoria):
    if meta == 0: return "N/A", "gray", "Sin meta"
    porcentaje = (actual / meta) * 100
    iconos = {"Comida": "🍖", "Medicina": "💊", "Otros": "🎾"}
    icono = iconos.get(categoria, "📦")

    if actual > meta:
        titulo = f"⚠️ ALTO ({actual}/{meta})"
        consejo = f"**{categoria}:** Exceso ({porcentaje:.0f}%)."
    elif 80 <= porcentaje <= 100:
        titulo = f"✅ BIEN ({actual}/{meta})"
        consejo = f"**{categoria}:** Nivel óptimo."
    elif 60 <= porcentaje < 80:
        titulo = f"⚠️ BAJO ({actual}/{meta})"
        consejo = f"**{categoria}:** Stock bajando ({porcentaje:.0f}%)."
    else:
        titulo = f"🚨 CRÍTICO ({actual}/{meta})"
        consejo = f"**{categoria}:** ¡Riesgo de desabasto!"

    return f"{icono} {categoria}: {titulo}", consejo


# --- INTERFAZ ---
st.title("🐾 La Manada Feliz")

# 1. BARRA DE ACCIONES (GUARDAR / DESHACER)
if st.session_state.cambios_sin_guardar:
    with st.container(border=True):
        st.warning("⚠️ Tienes cambios pendientes sin guardar.")
        col_save, col_undo = st.columns([1, 1])

        with col_save:
            if st.button("💾 GUARDAR CAMBIOS", type="primary", use_container_width=True):
                guardar_en_disco()
                st.rerun()

        with col_undo:
            if st.button("🔄 DESHACER CAMBIOS", use_container_width=True):
                deshacer_cambios()
                st.rerun()

# 2. DASHBOARD
with st.container():
    df_actual = st.session_state.df_inventario
    totales = df_actual.groupby('Categoria')['Cantidad'].sum().reindex(["Comida", "Medicina", "Otros"], fill_value=0)
    total_items = totales.sum()
    faltante = max(0, TOTAL_META - total_items)

    col_graph, col_kpi = st.columns([1, 1])

    with col_graph:
        labels = ["Comida", "Medicina", "Otros", "Espacio Vacío"]
        values = [totales["Comida"], totales["Medicina"], totales["Otros"], faltante]
        colors = ['#ff9f9f', '#9eff9e', '#9fe2ff', '#e0e0e0']

        fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=.6,
                                     marker=dict(colors=colors), sort=False, textinfo='label+value')])
        fig.update_layout(margin=dict(t=0, b=0, l=0, r=0), height=220, showlegend=False)
        fig.add_annotation(text=f"<b>{int((total_items / TOTAL_META) * 100)}%</b><br>Lleno", x=0.5, y=0.5,
                           showarrow=False, font_size=20)
        st.plotly_chart(fig, use_container_width=True)

    with col_kpi:
        for cat in ["Comida", "Medicina", "Otros"]:
            titulo, consejo = obtener_consejo(totales[cat], METAS[cat], cat)
            with st.expander(titulo):
                st.info(consejo)

st.divider()

# 3. GESTIÓN MÓVIL HÍBRIDA
st.subheader("📋 Inventario Rápido")
filtro = st.radio("Categoría:", ["Todo", "Comida", "Medicina", "Otros"], horizontal=True, label_visibility="collapsed")

if filtro == "Todo":
    df_view = df_actual
else:
    df_view = df_actual[df_actual['Categoria'] == filtro]

for index, row in df_view.iterrows():
    prod_name = row['Producto']
    prod_cant = int(row['Cantidad'])
    prod_unit = row['Unidad']

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([2.5, 1, 1.5, 1])

        with c1:
            st.markdown(f"**{prod_name}**")
            st.caption(f"{prod_unit}")

        with c2:
            st.button("➖", key=f"btn_minus_{prod_name}", on_click=ajustar_cantidad_botones, args=(prod_name, -1))

        with c3:
            key_input = f"input_{prod_name}"
            if key_input not in st.session_state:
                st.session_state[key_input] = prod_cant

            st.number_input(
                "Cantidad", min_value=0, step=1, label_visibility="collapsed",
                key=key_input, on_change=actualizar_desde_input, args=(prod_name, key_input)
            )

        with c4:
            st.button("➕", key=f"btn_plus_{prod_name}", on_click=ajustar_cantidad_botones, args=(prod_name, 1))

# 4. AGREGAR NUEVO
with st.expander("✨ Agregar Producto Nuevo"):
    with st.form("nuevo_prod"):
        n_nombre = st.text_input("Nombre")
        n_cat = st.selectbox("Categoría", ["Comida", "Medicina", "Otros"])
        c_col1, c_col2 = st.columns(2)
        n_cant = c_col1.number_input("Cantidad Inicial", min_value=1, value=1)
        n_unit = c_col2.text_input("Unidad (ej. latas)", value="Piezas")

        if st.form_submit_button("Agregar al Inventario"):
            if n_nombre:
                agregar_nuevo(n_nombre, n_cat, n_cant, n_unit)
                st.success("Agregado")
                st.rerun()
            else:
                st.error("Falta el nombre")