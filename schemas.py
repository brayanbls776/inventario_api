from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# ── Productos ──────────────────────────────────────────────────────────────
class ProductoBase(BaseModel):
    nombre: str
    categoria: Optional[str] = None
    unidad_compra: str
    contenido_por_unidad: float = 1.0
    unidad_menor: str = "Und"
    stock_minimo: float = 0
    notas: Optional[str] = None

class ProductoCreate(ProductoBase):
    pass

class ProductoOut(ProductoBase):
    id: int
    stock_actual: float
    costo_ultimo: Optional[float]
    activo: bool
    creado_en: datetime
    class Config:
        from_attributes = True

# ── Precios ────────────────────────────────────────────────────────────────
class PrecioCreate(BaseModel):
    nivel: str = Field(..., pattern="^(unidad|medio|mayor)$")
    cantidad_desde: float
    cantidad_hasta: Optional[float] = None
    precio: float

class PrecioOut(PrecioCreate):
    id: int
    producto_id: int
    activo: bool
    actualizado_en: datetime
    class Config:
        from_attributes = True

# ── Entradas ───────────────────────────────────────────────────────────────
class EntradaCreate(BaseModel):
    producto_id: int
    proveedor: Optional[str] = None
    cantidad_compra: float        # cuántos bultos/sacos/cajas
    costo_unitario: float         # costo por bulto
    notas: Optional[str] = None

class EntradaOut(EntradaCreate):
    id: int
    fecha: datetime
    unidad_compra: str
    cantidad_menor: float
    costo_total: float
    class Config:
        from_attributes = True

# ── Ventas ─────────────────────────────────────────────────────────────────
class DetalleVentaCreate(BaseModel):
    producto_id: int
    cantidad: float               # en unidad_menor
    # Si no envías nivel_precio, el sistema lo calcula por cantidad automáticamente
    nivel_precio: Optional[str] = None

class DetalleVentaOut(BaseModel):
    id: int
    producto_id: int
    cantidad: float
    nivel_precio: str
    precio_aplicado: float
    subtotal: float
    class Config:
        from_attributes = True

class VentaCreate(BaseModel):
    cliente: Optional[str] = "Mostrador"
    notas: Optional[str] = None
    detalles: List[DetalleVentaCreate]

class VentaOut(BaseModel):
    id: int
    fecha: datetime
    cliente: Optional[str]
    total: float
    detalles: List[DetalleVentaOut]
    class Config:
        from_attributes = True

# ── Stock ──────────────────────────────────────────────────────────────────
class StockAlerta(BaseModel):
    id: int
    nombre: str
    stock_actual: float
    stock_minimo: float
    unidad_menor: str