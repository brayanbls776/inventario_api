from datetime import datetime
from sqlalchemy import (Column, Integer, String, Float, DateTime,
                        ForeignKey, Boolean, Text, CheckConstraint)
from sqlalchemy.orm import relationship
from database import Base

class Producto(Base):
    __tablename__ = "productos"
    id                   = Column(Integer, primary_key=True, index=True)
    nombre               = Column(String(200), nullable=False)
    categoria            = Column(String(100), nullable=True)
    unidad_compra        = Column(String(30), nullable=False)   # Cja, Saco, Pqt…
    contenido_por_unidad = Column(Float, nullable=False, default=1)
    # Ej: Cja aceite 1L → contenido=12, unidad_menor="Und"
    # Ej: Saco arroz 50Kg → contenido=50, unidad_menor="Kg"
    unidad_menor         = Column(String(30), nullable=False, default="Und")
    stock_actual         = Column(Float, nullable=False, default=0)
    stock_minimo         = Column(Float, nullable=False, default=0)
    costo_ultimo         = Column(Float, nullable=True)
    activo               = Column(Boolean, default=True)
    notas                = Column(Text, nullable=True)
    creado_en            = Column(DateTime, default=datetime.utcnow)

    precios  = relationship("PrecioVenta",  back_populates="producto", cascade="all, delete")
    entradas = relationship("Entrada",      back_populates="producto")
    detalles = relationship("DetalleVenta", back_populates="producto")


class PrecioVenta(Base):
    """
    nivel = 'unidad'  → 1 und suelta            (precio más alto)
    nivel = 'medio'   → 1 a 6 unidades           (descuento parcial)
    nivel = 'mayor'   → caja/saco/paquete completo (precio más bajo)
    """
    __tablename__ = "precios_venta"
    __table_args__ = (
        CheckConstraint("nivel IN ('unidad','medio','mayor')", name="chk_nivel"),
    )
    id             = Column(Integer, primary_key=True, index=True)
    producto_id    = Column(Integer, ForeignKey("productos.id"), nullable=False)
    nivel          = Column(String(10), nullable=False)
    cantidad_desde = Column(Float, nullable=False)   # mínimo de este nivel
    cantidad_hasta = Column(Float, nullable=True)    # None = sin límite superior
    precio         = Column(Float, nullable=False)
    activo         = Column(Boolean, default=True)
    actualizado_en = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    producto = relationship("Producto", back_populates="precios")


class Entrada(Base):
    """Compra / ingreso al inventario. Cada entrada guarda su propio costo."""
    __tablename__ = "entradas"
    id              = Column(Integer, primary_key=True, index=True)
    producto_id     = Column(Integer, ForeignKey("productos.id"), nullable=False)
    fecha           = Column(DateTime, default=datetime.utcnow)
    proveedor       = Column(String(150), nullable=True)
    cantidad_compra = Column(Float, nullable=False)   # en unidad_compra
    unidad_compra   = Column(String(30), nullable=False)
    cantidad_menor  = Column(Float, nullable=False)   # convertido a unidad_menor
    costo_unitario  = Column(Float, nullable=False)   # costo por unidad_compra
    costo_total     = Column(Float, nullable=False)
    notas           = Column(Text, nullable=True)

    producto = relationship("Producto", back_populates="entradas")


class Venta(Base):
    __tablename__ = "ventas"
    id       = Column(Integer, primary_key=True, index=True)
    fecha    = Column(DateTime, default=datetime.utcnow)
    cliente  = Column(String(150), nullable=True, default="Mostrador")
    total    = Column(Float, nullable=False, default=0)
    notas    = Column(Text, nullable=True)

    detalles = relationship("DetalleVenta", back_populates="venta", cascade="all, delete")


class DetalleVenta(Base):
    __tablename__ = "detalle_ventas"
    id              = Column(Integer, primary_key=True, index=True)
    venta_id        = Column(Integer, ForeignKey("ventas.id"), nullable=False)
    producto_id     = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad        = Column(Float, nullable=False)       # en unidad_menor
    nivel_precio    = Column(String(10), nullable=False)  # unidad|medio|mayor
    precio_aplicado = Column(Float, nullable=False)
    subtotal        = Column(Float, nullable=False)

    venta    = relationship("Venta",    back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles")