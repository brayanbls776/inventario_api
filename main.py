from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import models, schemas, services
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API Inventario Abarrotes",
    description="Control de stock, precios por nivel y ventas con descuento automático.",
    version="1.0.0",
)
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ══════════════════════════════════════════════════════════════════════
# PRODUCTOS
# ══════════════════════════════════════════════════════════════════════

@app.get("/productos", response_model=List[schemas.ProductoOut], tags=["Productos"])
def listar_productos(
    activo: Optional[bool] = True,
    categoria: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.Producto)
    if activo is not None:
        q = q.filter(models.Producto.activo == activo)
    if categoria:
        q = q.filter(models.Producto.categoria.ilike(f"%{categoria}%"))
    return q.order_by(models.Producto.nombre).all()


@app.get("/productos/{id}", response_model=schemas.ProductoOut, tags=["Productos"])
def obtener_producto(id: int, db: Session = Depends(get_db)):
    p = db.query(models.Producto).filter(models.Producto.id == id).first()
    if not p:
        raise HTTPException(404, "Producto no encontrado.")
    return p


@app.post("/productos", response_model=schemas.ProductoOut, status_code=201, tags=["Productos"])
def crear_producto(datos: schemas.ProductoCreate, db: Session = Depends(get_db)):
    p = models.Producto(**datos.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@app.put("/productos/{id}", response_model=schemas.ProductoOut, tags=["Productos"])
def actualizar_producto(id: int, datos: schemas.ProductoCreate, db: Session = Depends(get_db)):
    p = db.query(models.Producto).filter(models.Producto.id == id).first()
    if not p:
        raise HTTPException(404, "Producto no encontrado.")
    for k, v in datos.model_dump().items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


# ══════════════════════════════════════════════════════════════════════
# PRECIOS
# ══════════════════════════════════════════════════════════════════════

@app.get("/productos/{id}/precios", response_model=List[schemas.PrecioOut], tags=["Precios"])
def listar_precios(id: int, db: Session = Depends(get_db)):
    return db.query(models.PrecioVenta).filter(
        models.PrecioVenta.producto_id == id
    ).all()


@app.post("/productos/{id}/precios", response_model=schemas.PrecioOut,
          status_code=201, tags=["Precios"])
def crear_precio(id: int, datos: schemas.PrecioCreate, db: Session = Depends(get_db)):
    p = models.PrecioVenta(producto_id=id, **datos.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@app.put("/precios/{precio_id}", response_model=schemas.PrecioOut, tags=["Precios"])
def actualizar_precio(precio_id: int, datos: schemas.PrecioCreate,
                      db: Session = Depends(get_db)):
    precio = db.query(models.PrecioVenta).filter(
        models.PrecioVenta.id == precio_id
    ).first()
    if not precio:
        raise HTTPException(404, "Precio no encontrado.")
    for k, v in datos.model_dump().items():
        setattr(precio, k, v)
    db.commit()
    db.refresh(precio)
    return precio


@app.get("/precio-consulta", tags=["Precios"])
def consultar_precio(
    producto_id: int,
    cantidad: float,
    db: Session = Depends(get_db),
):
    """Consulta qué precio y nivel aplica para una cantidad dada."""
    nivel, precio = services.obtener_precio(db, producto_id, cantidad)
    return {"producto_id": producto_id, "cantidad": cantidad,
            "nivel": nivel, "precio_unitario": precio,
            "subtotal": round(cantidad * precio, 2)}


# ══════════════════════════════════════════════════════════════════════
# ENTRADAS (COMPRAS)
# ══════════════════════════════════════════════════════════════════════

@app.post("/entradas", response_model=schemas.EntradaOut, status_code=201, tags=["Entradas"])
def registrar_entrada(datos: schemas.EntradaCreate, db: Session = Depends(get_db)):
    """
    Registra una compra. Convierte automáticamente cajas/sacos a unidades menores
    y actualiza el stock. Guarda el costo para ese ingreso específico.
    """
    return services.registrar_entrada(db, datos)


@app.get("/entradas", response_model=List[schemas.EntradaOut], tags=["Entradas"])
def listar_entradas(
    producto_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.Entrada)
    if producto_id:
        q = q.filter(models.Entrada.producto_id == producto_id)
    return q.order_by(models.Entrada.fecha.desc()).all()


# ══════════════════════════════════════════════════════════════════════
# VENTAS
# ══════════════════════════════════════════════════════════════════════

@app.post("/ventas", response_model=schemas.VentaOut, status_code=201, tags=["Ventas"])
def registrar_venta(datos: schemas.VentaCreate, db: Session = Depends(get_db)):
    """
    Registra la venta. Por cada línea:
    - Verifica stock suficiente (si no alcanza, rechaza toda la venta)
    - Aplica el nivel de precio correcto según cantidad
    - Descuenta el stock en tiempo real
    """
    return services.registrar_venta(db, datos)


@app.get("/ventas", response_model=List[schemas.VentaOut], tags=["Ventas"])
def listar_ventas(db: Session = Depends(get_db)):
    return db.query(models.Venta).order_by(models.Venta.fecha.desc()).limit(100).all()


@app.get("/ventas/{id}", response_model=schemas.VentaOut, tags=["Ventas"])
def obtener_venta(id: int, db: Session = Depends(get_db)):
    v = db.query(models.Venta).filter(models.Venta.id == id).first()
    if not v:
        raise HTTPException(404, "Venta no encontrada.")
    return v


# ══════════════════════════════════════════════════════════════════════
# STOCK Y ALERTAS
# ══════════════════════════════════════════════════════════════════════

@app.get("/stock/alertas", response_model=List[schemas.StockAlerta], tags=["Stock"])
def productos_bajo_stock(db: Session = Depends(get_db)):
    """Devuelve productos cuyo stock_actual <= stock_minimo."""
    return db.query(models.Producto).filter(
        models.Producto.stock_actual <= models.Producto.stock_minimo,
        models.Producto.activo == True,
    ).all()


@app.patch("/productos/{id}/stock", tags=["Stock"])
def ajustar_stock_manual(
    id: int,
    nuevo_stock: float = Query(..., description="Nuevo valor de stock en unidad_menor"),
    db: Session = Depends(get_db),
):
    """Ajuste manual de stock (inventario físico, merma, etc.)."""
    p = db.query(models.Producto).filter(models.Producto.id == id).first()
    if not p:
        raise HTTPException(404, "Producto no encontrado.")
    p.stock_actual = nuevo_stock
    db.commit()
    return {"id": id, "nombre": p.nombre, "stock_actual": p.stock_actual}