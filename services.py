from sqlalchemy.orm import Session
from fastapi import HTTPException
import models, schemas

def obtener_precio(db: Session, producto_id: int, cantidad: float) -> tuple[str, float]:
    """
    Calcula el nivel y precio aplicable según la cantidad pedida.
    Orden de evaluación: mayor → medio → unidad (de más beneficioso al menos).
    """
    precios = (
        db.query(models.PrecioVenta)
        .filter(
            models.PrecioVenta.producto_id == producto_id,
            models.PrecioVenta.activo == True,
        )
        .all()
    )
    if not precios:
        raise HTTPException(status_code=400,
            detail=f"Producto {producto_id} no tiene precios configurados.")

    # Buscar el nivel más alto que aplique
    for nivel_pref in ("mayor", "medio", "unidad"):
        for p in precios:
            if p.nivel != nivel_pref:
                continue
            cumple_min = cantidad >= p.cantidad_desde
            cumple_max = (p.cantidad_hasta is None) or (cantidad <= p.cantidad_hasta)
            if cumple_min and cumple_max:
                return p.nivel, p.precio

    # Fallback: precio unitario
    for p in precios:
        if p.nivel == "unidad":
            return "unidad", p.precio

    raise HTTPException(status_code=400,
        detail=f"No se encontró precio aplicable para producto {producto_id} cantidad {cantidad}.")


def registrar_entrada(db: Session, datos: schemas.EntradaCreate) -> models.Entrada:
    producto = db.query(models.Producto).filter(
        models.Producto.id == datos.producto_id,
        models.Producto.activo == True,
    ).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado.")

    cantidad_menor = datos.cantidad_compra * producto.contenido_por_unidad
    costo_total    = datos.cantidad_compra * datos.costo_unitario

    entrada = models.Entrada(
        producto_id     = datos.producto_id,
        proveedor       = datos.proveedor,
        cantidad_compra = datos.cantidad_compra,
        unidad_compra   = producto.unidad_compra,
        cantidad_menor  = cantidad_menor,
        costo_unitario  = datos.costo_unitario,
        costo_total     = costo_total,
        notas           = datos.notas,
    )
    db.add(entrada)

    # Actualizar stock y costo
    producto.stock_actual += cantidad_menor
    producto.costo_ultimo  = datos.costo_unitario
    db.commit()
    db.refresh(entrada)
    return entrada


def registrar_venta(db: Session, datos: schemas.VentaCreate) -> models.Venta:
    venta = models.Venta(cliente=datos.cliente, notas=datos.notas, total=0)
    db.add(venta)
    db.flush()  # obtener venta.id antes de commit

    total_venta = 0.0
    for item in datos.detalles:
        producto = db.query(models.Producto).filter(
            models.Producto.id == item.producto_id,
            models.Producto.activo == True,
        ).first()
        if not producto:
            db.rollback()
            raise HTTPException(status_code=404,
                detail=f"Producto id={item.producto_id} no encontrado.")

        if producto.stock_actual < item.cantidad:
            db.rollback()
            raise HTTPException(status_code=400,
                detail=f"Stock insuficiente para '{producto.nombre}'. "
                       f"Disponible: {producto.stock_actual} {producto.unidad_menor}.")

        # Determinar nivel y precio
        if item.nivel_precio:
            nivel = item.nivel_precio
            precio = next(
                (p.precio for p in producto.precios
                 if p.nivel == nivel and p.activo),
                None,
            )
            if precio is None:
                db.rollback()
                raise HTTPException(status_code=400,
                    detail=f"Nivel '{nivel}' no encontrado para producto {item.producto_id}.")
        else:
            nivel, precio = obtener_precio(db, item.producto_id, item.cantidad)

        subtotal = round(item.cantidad * precio, 2)
        total_venta += subtotal

        detalle = models.DetalleVenta(
            venta_id        = venta.id,
            producto_id     = item.producto_id,
            cantidad        = item.cantidad,
            nivel_precio    = nivel,
            precio_aplicado = precio,
            subtotal        = subtotal,
        )
        db.add(detalle)

        # Descontar stock en tiempo real
        producto.stock_actual = round(producto.stock_actual - item.cantidad, 4)

    venta.total = round(total_venta, 2)
    db.commit()
    db.refresh(venta)
    return venta