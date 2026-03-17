from django.contrib import admin
from django.urls import path
from Gestion import views 

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Dashboard
    path('', views.dashboard_view, name='dashboard'),
    path('respaldo/', views.descargar_respaldo, name='descargar_respaldo'),
    
    # Inventario
    path('inventario/', views.inventory_view, name='inventory'),
    path('producto/nuevo/', views.product_create_view, name='product_create'),
    path('producto/editar/<int:pk>/', views.product_edit_view, name='product_edit'),
    path('producto/eliminar/<int:pk>/', views.product_delete_view, name='product_delete'),
    
    # --- NUEVA RUTA PARA STOCK (Punto 5) ---
    path('producto/stock/<int:pk>/', views.add_stock_view, name='add_stock'),

    # Ventas y Caja
    path('caja/', views.pos_view, name='pos'),
    path('procesar_venta/', views.procesar_venta, name='procesar_venta'),
    path('historial/', views.history_view, name='history'),

    # --- NUEVA RUTA PARA DETALLE (Puntos 1 y 4) ---
    path('historial/<int:pk>/', views.sale_detail_view, name='sale_detail'),

    # CATEGORÍAS
    path('categorias/', views.category_list_view, name='category_list'),
    path('categorias/nueva/', views.category_create_view, name='category_create'),
    path('categorias/editar/<int:pk>/', views.category_edit_view, name='category_edit'),
    path('categorias/borrar/<int:pk>/', views.category_delete_view, name='category_delete'),

    # PROVEEDORES
    path('proveedores/', views.supplier_list_view, name='supplier_list'),
    path('proveedores/nuevo/', views.supplier_create_view, name='supplier_create'),
    path('proveedores/editar/<int:pk>/', views.supplier_edit_view, name='supplier_edit'),
    path('proveedores/borrar/<int:pk>/', views.supplier_delete_view, name='supplier_delete'),
    # Importacion y Exportacion
    path('inventario/exportar/', views.export_inventory_csv, name='export_inventory'),
    path('inventario/importar/', views.import_inventory_csv, name='import_inventory'),
]