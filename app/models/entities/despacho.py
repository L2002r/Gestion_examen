class Despacho:
    """Representa una fila de la tabla de registros (un despacho)."""

    def __init__(self, id, fecha, comprador, segmento, cultivo, categoria,
                 ciudad, zona, kilos, precio_unitario, total, estado):
        self.id = id
        self.fecha = fecha
        self.comprador = comprador
        self.segmento = segmento
        self.cultivo = cultivo
        self.categoria = categoria
        self.ciudad = ciudad
        self.zona = zona
        self.kilos = kilos
        self.precio_unitario = precio_unitario
        self.total = total
        self.estado = estado

    @classmethod
    def desde_fila(cls, fila):
        return cls(
            id=fila["id"],
            fecha=fila["fecha"].strftime("%Y-%m-%d"),
            comprador=fila["comprador"],
            segmento=fila["segmento"],
            cultivo=fila["cultivo"],
            categoria=fila["categoria"],
            ciudad=fila["ciudad"],
            zona=fila["zona"],
            kilos=int(fila["kilos"]),
            precio_unitario=float(fila["precio_unitario"]),
            total=float(fila["total"]),
            estado=fila["estado"],
        )

    def to_dict(self):
        return dict(self.__dict__)
