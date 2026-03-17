from django.db import models
from django.core.validators import MinValueValidator, RegexValidator
from decimal import Decimal
import urllib.parse

class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name_plural = "Categorías"

class Proveedor(models.Model):
    nombre_empresa = models.CharField(max_length=200)
    # Agregamos default='General' para solucionar tu error anterior
    nombre_contacto = models.CharField(max_length=100, help_text="A quién le hablamos", default='General')
    
    phone_regex = RegexValidator(
        regex=r'^569\d{8}$', 
        message="El teléfono debe tener formato 56912345678 (sin +)"
    )
    telefono = models.CharField(validators=[phone_regex], max_length=11, help_text="Formato: 569XXXXXXXX")
    email = models.EmailField(blank=True)

    def __str__(self):
        return self.nombre_empresa

    class Meta:
        verbose_name_plural = "Proveedores"

class Producto(models.Model):
    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True, null=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name='productos')
    proveedor = models.ForeignKey(Proveedor, on_delete=models.SET_NULL, null=True, blank=True, related_name='productos')
    precio = models.DecimalField(max_digits=10, decimal_places=0, validators=[MinValueValidator(0)])
    stock_actual = models.PositiveIntegerField(default=0)
    stock_critico = models.PositiveIntegerField(default=5)
    activo = models.BooleanField(default=True)
    UNIDADES = [
        ('UNIDAD', 'Unidad'),
        ('METRO', 'Metro'),
        ('KILO', 'Kilo'),
    ]
    unidad_medida = models.CharField(max_length=10, choices=UNIDADES, default='UNIDAD')

    
    def __str__(self):
        return self.nombre

    @property
    def link_whatsapp_pedido(self):
        if not self.proveedor or not self.proveedor.telefono:
            return None
        
        cantidad_sugerida = 20 - self.stock_actual
        if cantidad_sugerida <= 0: cantidad_sugerida = 10

        mensaje = (
            f"Hola {self.proveedor.nombre_contacto}, soy de la Ferretería. "
            f"Necesito hacer un pedido de: {self.nombre} (Cod: {self.codigo}). "
            f"Necesito unas {cantidad_sugerida} unidades aprox. "
            f"¿Me confirmas precio y disponibilidad?"
        )
        mensaje_encoded = urllib.parse.quote(mensaje)
        return f"https://wa.me/{self.proveedor.telefono}?text={mensaje_encoded}"

class Venta(models.Model):
    fecha = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    
    def __str__(self):
        return f"Venta #{self.id} - {self.fecha.strftime('%d/%m/%Y')}"

class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=0)
    subtotal = models.DecimalField(max_digits=12, decimal_places=0)