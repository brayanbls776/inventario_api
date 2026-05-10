"""
Ejecutar UNA sola vez: python seed_productos.py
Carga los 447 productos del Excel con stock inicial y precios en 3 niveles.
"""

import pandas as pd
from database import SessionLocal, engine
import models

models.Base.metadata.create_all(bind=engine)

# Normalizar unidades (el Excel tiene variantes con espacios)
UNIDAD_MAP = {
    "Cja": "Cja", "Cajas": "Cja", "Caja": "Cja", "Caja ": "Cja",
    "Pqt": "Pqt", "Paqt": "Pqt",
    "Saco": "Saco", "Saco ": "Saco", "Sacos": "Saco",
    "Pl": "Pl", "Pl ": "Pl", "Planchas": "Pl", "Plancha": "Pl", "Plancha ": "Pl",
    "Und": "Und",
    "Kg": "Kg", "KJg": "Kg",
    "Bolsa": "Bolsa",
    "Doc": "Doc",
    "Displey": "Displey", "Displ": "Displey",
    "Sixpack": "Sixpack",
    "Tiras": "Tiras",
}

# Contenido por unidad según el texto del producto
# Ajusta si conoces los valores exactos de tu proveedor
def inferir_contenido(nombre: str, unidad: str) -> tuple[float, str]:
    n = nombre.lower()
    if unidad == "Kg":
        return 1.0, "Kg"
    if "50kg" in n or "50 kg" in n:
        return 50.0, "Kg"
    if "49kg" in n or "49 kg" in n:
        return 49.0, "Kg"
    if "25kg" in n or "25 kg" in n:
        return 25.0, "Kg"
    if "15kg" in n or "15 kg" in n:
        return 15.0, "Kg"
    if "x 72" in n or "x72" in n:
        return 72.0, "Und"
    if "x 48" in n or "x48" in n:
        return 48.0, "Und"
    if "x 24" in n or "x24" in n:
        return 24.0, "Und"
    if "x 20" in n or "x20" in n:
        return 20.0, "Und"
    if "x 16" in n or "x16" in n:
        return 16.0, "Und"
    if "x 15" in n or "x15" in n:
        return 15.0, "Und"
    if "x 12" in n or "x12" in n:
        return 12.0, "Und"
    if "x 6" in n or "x6" in n or "x 6u" in n:
        return 6.0, "Und"
    if "x 5" in n or "x5" in n:
        return 5.0, "Und"
    return 1.0, "Und"


def categoria_inferida(nombre: str) -> str:
    n = nombre.lower()
    if any(x in n for x in ["aceite", "mantequilla", "manteca"]):
        return "Aceites y grasas"
    if any(x in n for x in ["fideo", "pasta", "molitalia", "victorio", "anita", "nicolini", "lavagge", "codo", "semola"]):
        return "Fideos y pastas"
    if any(x in n for x in ["arroz", "arrocillo", "camanejo", "saman", "campero"]):
        return "Arroz y granos"
    if any(x in n for x in ["azucar", "sal ", "vinagre"]):
        return "Condimentos y endulzantes"
    if any(x in n for x in ["deterg", "deter.", "lejia", "limpiat", "lav.", "lesly", "ayudin", "poet", "opal", "ace ", "ariel", "bolivar", "dofy", "marsella", "vely", "clorandina", "clorox"]):
        return "Limpieza del hogar"
    if any(x in n for x in ["shampoo", "savital", "dove", "pantene", "herbal", "johnson", "jabon", "suaviz", "dawny", "suavitel", "vanish", "protex", "palmolive"]):
        return "Cuidado personal"
    if any(x in n for x in ["atun", "caballa", "anchoveta", "portola", "incamar", "campomar", "pepache", "grated"]):
        return "Conservas"
    if any(x in n for x in ["galleta", "avena", "harina", "quinua", "cafe", "café", "mermelada", "manty", "mayonesa"]):
        return "Alimentos secos"
    if any(x in n for x in ["papel", "servilleta", "noble", "rendipapel", "elit", "macolins", "herbi", "paramonga", "toalla", "nevado"]):
        return "Papel e higiene"
    if any(x in n for x in ["vela", "ambientador", "mata"]):
        return "Varios"
    return "General"


def seed():
    df = pd.read_excel('BD_Unicachi2025.xlsx')
    df = df.dropna(subset=['Descripción', 'P. Venta'])
    df['Unidad'] = df['Unidad'].str.strip()

    db = SessionLocal()
    try:
        for _, row in df.iterrows():
            nombre   = str(row['Descripción']).strip()
            unidad_raw = str(row.get('Unidad', 'Und')).strip()
            unidad   = UNIDAD_MAP.get(unidad_raw, unidad_raw)
            cantidad = float(row.get('Cantidad', 0) or 0)
            costo    = float(row.get('Costo', 0) or 0)
            p_venta  = float(row.get('P. Venta', 0) or 0)

            contenido, unidad_menor = inferir_contenido(nombre, unidad)
            categoria = categoria_inferida(nombre)

            # Stock en unidades menores
            stock_inicial = cantidad * contenido

            producto = models.Producto(
                nombre               = nombre,
                categoria            = categoria,
                unidad_compra        = unidad,
                contenido_por_unidad = contenido,
                unidad_menor         = unidad_menor,
                stock_actual         = stock_inicial,
                stock_minimo         = 0,
                costo_ultimo         = costo,
            )
            db.add(producto)
            db.flush()  # obtener producto.id

            # Precio mayor = P. Venta del Excel (precio por bulto)
            # Precio medio = +8% sobre mayor
            # Precio unidad = +15% sobre mayor
            precio_mayor  = round(p_venta, 2)
            precio_medio  = round(p_venta * 1.08, 2)
            precio_unidad = round(p_venta * 1.15, 2)

            db.add(models.PrecioVenta(
                producto_id=producto.id, nivel="mayor",
                cantidad_desde=contenido, cantidad_hasta=None,
                precio=precio_mayor,
            ))
            db.add(models.PrecioVenta(
                producto_id=producto.id, nivel="medio",
                cantidad_desde=1, cantidad_hasta=contenido - 1,
                precio=precio_medio,
            ))
            db.add(models.PrecioVenta(
                producto_id=producto.id, nivel="unidad",
                cantidad_desde=1, cantidad_hasta=6,
                precio=precio_unidad,
            ))

        db.commit()
        print(f"✅ {len(df)} productos cargados correctamente.")
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    seed()