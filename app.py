import streamlit as st
import requests

# Configuración de la URL de tu API
API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Gestión de Inventario", layout="wide")
st.title("📦 Panel de Control de Inventario")

# --- BARRA LATERAL: AGREGAR PRODUCTO ---
st.sidebar.header("Nuevo Producto")
with st.sidebar.form("form_producto"):
    nombre = st.text_input("Nombre del producto")
    categoria = st.text_input("Categoría")
    unidad = st.text_input("Unidad de compra (ej: Caja)")
    stock_min = st.number_input("Stock Mínimo", min_value=0)
    
    submit = st.form_submit_button("Guardar Producto")
    
    if submit:
        payload = {
            "nombre": nombre,
            "categoria": categoria,
            "unidad_compra": unidad,
            "stock_minimo": stock_min
        }
        response = requests.post(f"{API_URL}/productos", json=payload)
        if response.status_code == 200:
            st.sidebar.success("✅ ¡Producto creado!")
        else:
            st.sidebar.error("❌ Error al crear")

# --- CUERPO PRINCIPAL: LISTADO ---
st.subheader("Listado de Productos")

if st.button("🔄 Actualizar Inventario"):
    response = requests.get(f"{API_URL}/productos")
    if response.status_code == 200:
        productos = response.json()
        if productos:
            st.table(productos) # Muestra los datos en una tabla limpia
        else:
            st.info("No hay productos registrados.")
    else:
        st.error("No se pudo conectar con la API.")
