from django.contrib import admin
from .models import Producto, Venta, DetalleVenta, Categoria, Proveedor

# Esto permite administrar todo desde el panel de control (/admin)
admin.site.register(Producto)
admin.site.register(Venta)
admin.site.register(DetalleVenta)
admin.site.register(Categoria)
admin.site.register(Proveedor)