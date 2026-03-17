from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum, Q, F
from django.http import JsonResponse, HttpResponse
from django.core.serializers.json import DjangoJSONEncoder
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
import json
import os
from .models import Producto, Venta, DetalleVenta, Categoria, Proveedor
from .forms import ProductoForm, CategoriaForm, ProveedorForm
import csv
import io
# --- DASHBOARD & UTILS ---
def dashboard_view(request):
    hoy = timezone.now().date()
    ayer = hoy - timedelta(days=1)
    
    # 1. Ventas de Hoy vs Ayer
    venta_hoy = Venta.objects.filter(fecha__date=hoy).aggregate(Sum('total'))['total__sum'] or 0
    venta_ayer = Venta.objects.filter(fecha__date=ayer).aggregate(Sum('total'))['total__sum'] or 0
    
    if venta_ayer > 0:
        porcentaje = ((venta_hoy - venta_ayer) / venta_ayer) * 100
    else:
        porcentaje = 100 if venta_hoy > 0 else 0

    # 2. Contadores
    total_productos = Producto.objects.filter(activo=True).count()
    ordenes_pendientes = Venta.objects.filter(fecha__date=hoy).count()
    
    # 3. ALERTAS DE STOCK (AQUÍ ESTÁ LA CORRECCIÓN CLAVE)
    # Usamos F('stock_critico') para comparar columna con columna
    lista_criticos = Producto.objects.filter(
        activo=True, 
        stock_actual__lte=F('stock_critico')
    ).select_related('proveedor').order_by('stock_actual')

    # 4. Últimas Ventas
    ultimas_ventas = Venta.objects.all().order_by('-fecha')[:10]

    # 5. Gráfico Top Productos
    top_productos = DetalleVenta.objects.filter(venta__fecha__date=hoy).values('producto__nombre') \
        .annotate(total_vendido=Sum('cantidad')) \
        .order_by('-total_vendido')[:5]

    nombres_top = [item['producto__nombre'] for item in top_productos]
    cantidades_top = [item['total_vendido'] for item in top_productos]

    context = {
        'venta_hoy': int(venta_hoy),
        'porcentaje': int(porcentaje),
        'total_productos': total_productos,
        'ordenes_pendientes': ordenes_pendientes,
        'lista_criticos': lista_criticos,
        'ultimas_ventas': ultimas_ventas,
        'nombres_top': nombres_top,
        'cantidades_top': cantidades_top,
        'fecha_hoy': hoy,
    }
    
    return render(request, 'dashboard.html', context)

def descargar_respaldo(request):
    db_path = os.path.join(settings.BASE_DIR, 'db.sqlite3')
    if os.path.exists(db_path):
        with open(db_path, 'rb') as fh:
            response = HttpResponse(fh.read(), content_type="application/x-sqlite3")
            response['Content-Disposition'] = f'attachment; filename=Respaldo_{timezone.now().strftime("%Y-%m-%d")}.sqlite3'
            return response
    return redirect('dashboard')

# --- POS (PUNTO DE VENTA) ---
def pos_view(request):
    # Corrección: usar stock_actual y mapearlo para el JS
    productos_db = list(Producto.objects.filter(activo=True, stock_actual__gt=0).values('id', 'codigo', 'nombre', 'precio', 'stock_actual'))
    
    # Ajuste para que el JavaScript entienda 'stock' aunque la BD diga 'stock_actual'
    productos_js = []
    for p in productos_db:
        p['stock'] = p.pop('stock_actual')
        productos_js.append(p)

    return render(request, 'pos.html', {'productos_json': json.dumps(productos_js, cls=DjangoJSONEncoder)})

def procesar_venta(request):
    if request.method == 'POST':
        datos = json.loads(request.body)
        items = datos.get('carrito', [])
        
        try:
            with transaction.atomic():
                nueva_venta = Venta.objects.create()
                total_venta = 0

                for item in items:
                    prod_id = item['id']
                    cantidad = int(item['cantidad'])

                    producto = Producto.objects.select_for_update().get(id=prod_id)

                    if producto.stock_actual < cantidad:
                        raise ValueError(f"Stock insuficiente para {producto.nombre}. Quedan {producto.stock_actual}")

                    producto.stock_actual -= cantidad
                    producto.save()

                    subtotal = producto.precio * cantidad
                    DetalleVenta.objects.create(
                        venta=nueva_venta,
                        producto=producto,
                        cantidad=cantidad,
                        precio_unitario=producto.precio,
                        subtotal=subtotal
                    )
                    total_venta += subtotal

                nueva_venta.total = total_venta
                nueva_venta.save()

            return JsonResponse({'status': 'ok', 'mensaje': 'Venta registrada correctamente'})

        except ValueError as e:
            return JsonResponse({'status': 'error', 'mensaje': str(e)}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'mensaje': 'Error interno del servidor'}, status=500)

# --- INVENTARIO & CRUD ---
def inventory_view(request):
    q = request.GET.get('q')
    categoria_id = request.GET.get('categoria')

    # Corrección: Filtrar solo productos activos
    prods = Producto.objects.filter(activo=True)
    
    if q:
        prods = prods.filter(Q(nombre__icontains=q) | Q(codigo__icontains=q))
    
    if categoria_id:
        prods = prods.filter(categoria_id=categoria_id)

    categorias = Categoria.objects.all()
    
    return render(request, 'inventory.html', {
        'productos': prods, 
        'categorias': categorias,
        'cat_seleccionada': int(categoria_id) if categoria_id else None
    })

def product_create_view(request):
    if request.method == 'POST':
        # 1. Obtenemos el código que el usuario escribió
        codigo_ingresado = request.POST.get('codigo', '').strip().upper()
        
        # 2. Buscamos si existe algún producto CON ese código pero que esté INACTIVO
        producto_inactivo = Producto.objects.filter(codigo=codigo_ingresado, activo=False).first()
        
        if producto_inactivo:
            # CASO A: El producto existe pero estaba "borrado". Lo reactivamos.
            # Pasamos 'instance=producto_inactivo' para que Django sepa que vamos a ACTUALIZAR ese, no crear uno nuevo.
            form = ProductoForm(request.POST, instance=producto_inactivo)
            messages.info(request, "Este producto existía anteriormente. Se ha reactivado y actualizado.")
        else:
            # CASO B: Es un producto totalmente nuevo (o ya existe uno activo y el form dará error normal)
            form = ProductoForm(request.POST)

        if form.is_valid():
            prod = form.save(commit=False)
            prod.activo = True # Nos aseguramos de marcarlo como vivo
            prod.save()
            messages.success(request, "Producto guardado correctamente.")
            return redirect('inventory')
            
    else:
        form = ProductoForm()

    return render(request, 'product_form.html', {'form': form})

def product_edit_view(request, pk):
    prod = get_object_or_404(Producto, pk=pk)
    form = ProductoForm(request.POST or None, instance=prod)
    if form.is_valid():
        form.save()
        messages.success(request, "Producto actualizado.")
        return redirect('inventory')
    return render(request, 'product_form.html', {'form': form, 'editar': True})

def product_delete_view(request, pk):
    if request.method == 'POST':
        p = get_object_or_404(Producto, pk=pk)
        # Corrección: Usar el campo activo en lugar de borrar
        p.activo = False
        p.save()
        messages.warning(request, "Producto eliminado.")
    return redirect('inventory')

def history_view(request):
    ventas = Venta.objects.all().order_by('-fecha')
    return render(request, 'history.html', {'ventas': ventas})

def sale_detail_view(request, pk):
    venta = get_object_or_404(Venta, pk=pk)
    return render(request, 'sale_detail.html', {'venta': venta})

def add_stock_view(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    
    if request.method == 'POST':
        cantidad = int(request.POST.get('cantidad_agregar'))
        if cantidad > 0:
            producto.stock_actual += cantidad
            producto.save()
            messages.success(request, f"Se agregaron {cantidad} unidades a {producto.nombre}.")
        return redirect('inventory')
        
    # Si intentan entrar por GET, los devolvemos al inventario
    return redirect('inventory')

# ==========================================
#              CRUD CATEGORÍAS
# ==========================================
def category_list_view(request):
    categorias = Categoria.objects.all()
    return render(request, 'category_list.html', {'categorias': categorias})

def category_create_view(request):
    form = CategoriaForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Categoría creada correctamente.")
        return redirect('category_list')
    return render(request, 'category_form.html', {'form': form, 'titulo': 'Nueva Categoría'})

def category_edit_view(request, pk):
    cat = get_object_or_404(Categoria, pk=pk)
    form = CategoriaForm(request.POST or None, instance=cat)
    if form.is_valid():
        form.save()
        messages.success(request, "Categoría actualizada.")
        return redirect('category_list')
    return render(request, 'category_form.html', {'form': form, 'titulo': 'Editar Categoría'})

def category_delete_view(request, pk):
    cat = get_object_or_404(Categoria, pk=pk)
    if request.method == 'POST':
        cat.delete()
        messages.warning(request, "Categoría eliminada.")
    return redirect('category_list')

# ==========================================
#              CRUD PROVEEDORES
# ==========================================
def supplier_list_view(request):
    proveedores = Proveedor.objects.all()
    return render(request, 'supplier_list.html', {'proveedores': proveedores})

def supplier_create_view(request):
    form = ProveedorForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Proveedor registrado.")
        return redirect('supplier_list')
    return render(request, 'category_form.html', {'form': form, 'titulo': 'Nuevo Proveedor'}) # Reusamos el HTML del form

def supplier_edit_view(request, pk):
    prov = get_object_or_404(Proveedor, pk=pk)
    form = ProveedorForm(request.POST or None, instance=prov)
    if form.is_valid():
        form.save()
        messages.success(request, "Proveedor actualizado.")
        return redirect('supplier_list')
    return render(request, 'category_form.html', {'form': form, 'titulo': 'Editar Proveedor'})

def supplier_delete_view(request, pk):
    prov = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        prov.delete()
        messages.warning(request, "Proveedor eliminado.")
    return redirect('supplier_list')

# ==========================================
#          EXPORTAR E IMPORTAR CSV
# ==========================================
def export_inventory_csv(request):
    # Configuramos la respuesta para que se descargue un archivo CSV
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="inventario.csv"'
    
    # Agregamos BOM para que Excel (en Windows) reconozca los tildes y ñ correctamente
    response.write('\ufeff'.encode('utf8'))
    
    # Usamos punto y coma porque el Excel latinoamericano usa la coma para decimales
    writer = csv.writer(response, delimiter=';') 
    writer.writerow(['Codigo', 'Nombre', 'Categoria', 'Precio', 'Stock'])
    
    productos = Producto.objects.filter(activo=True)
    for p in productos:
        cat_nombre = p.categoria.nombre if p.categoria else 'General'
        writer.writerow([p.codigo, p.nombre, cat_nombre, p.precio, p.stock_actual])
        
    return response

def import_inventory_csv(request):
    if request.method == 'POST' and request.FILES.get('archivo_csv'):
        csv_file = request.FILES['archivo_csv']
        
        # Filtro de seguridad 1: Extensión
        if not csv_file.name.endswith('.csv'):
            messages.error(request, "El archivo debe tener formato .csv")
            return redirect('inventory')
            
        try:
            # Filtro de seguridad 2: Decodificación segura
            data_set = csv_file.read().decode('utf-8-sig')
            io_string = io.StringIO(data_set)
            
            # Detectar el separador (algunos exportan con coma, otros con punto y coma)
            primera_linea = io_string.readline()
            delimitador = ';' if ';' in primera_linea else ','
            io_string.seek(0)
            
            reader = csv.reader(io_string, delimiter=delimitador)
            header = next(reader, None)
            
            if not header:
                messages.error(request, "El archivo parece estar vacío.")
                return redirect('inventory')
            
            # Normalizamos los encabezados eliminando espacios y poniéndolos en minúscula
            header = [str(h).strip().lower() for h in header]
            
            # Filtro de seguridad 3: Columnas mínimas requeridas
            if 'codigo' not in header or 'nombre' not in header or 'precio' not in header:
                messages.error(request, "El CSV debe contener al menos las columnas: 'codigo', 'nombre' y 'precio'.")
                return redirect('inventory')

            idx_codigo = header.index('codigo')
            idx_nombre = header.index('nombre')
            idx_precio = header.index('precio')
            idx_stock = header.index('stock') if 'stock' in header else -1
            
            nuevos, actualizados = 0, 0
            
            # Usamos atomic para evitar que se guarde a medias si algo explota
            with transaction.atomic():
                for row in reader:
                    # Ignoramos filas rotas
                    if len(row) <= idx_precio: continue 
                    
                    codigo = str(row[idx_codigo]).strip()
                    nombre = str(row[idx_nombre]).strip()
                    
                    if not codigo or not nombre: continue
                    
                    # Filtro de seguridad 4: Conversión segura de números
                    try:
                        precio_str = str(row[idx_precio]).replace('$', '').replace('.', '').replace(',', '').strip()
                        precio = float(precio_str)
                    except ValueError:
                        continue # Si el precio es letra o basura, nos saltamos el producto
                        
                    stock = 0
                    if idx_stock >= 0:
                        try:
                            stock = int(str(row[idx_stock]).strip())
                        except ValueError:
                            pass
                    
                    # Actualiza el producto si el código existe, o lo crea si es nuevo
                    producto, creado = Producto.objects.update_or_create(
                        codigo=codigo,
                        defaults={'nombre': nombre, 'precio': precio, 'activo': True}
                    )
                    
                    if creado:
                        producto.stock_actual = stock
                        producto.save()
                        nuevos += 1
                    else:
                        actualizados += 1
            
            messages.success(request, f"Importación exitosa: {nuevos} productos nuevos y {actualizados} actualizados.")
        except Exception as e:
            messages.error(request, f"Error al procesar el archivo. Revisa el formato. Detalles: {str(e)}")
            
    return redirect('inventory')