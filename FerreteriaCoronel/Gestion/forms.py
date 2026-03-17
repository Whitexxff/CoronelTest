from django import forms
from .models import Producto, Categoria, Proveedor

class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        # 1. AGREGAMOS 'stock_critico' A LA LISTA DE CAMPOS
        fields = ['codigo', 'nombre', 'categoria', 'proveedor', 'precio', 'stock_actual', 'stock_critico', 'descripcion', 'unidad_medida']
        
        widgets = {
            'codigo': forms.TextInput(attrs={'placeholder': 'Escanea el código aquí'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'proveedor': forms.Select(attrs={'class': 'form-select'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'stock_actual': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'stock_critico': forms.NumberInput(attrs={'placeholder': 'Avisar cuando quede menos de...'}),
            
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo')
        if codigo:
            return codigo.upper().strip()
        return codigo
    
class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Herramientas Eléctricas'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ['nombre_empresa', 'nombre_contacto', 'telefono', 'email']
        widgets = {
            'nombre_empresa': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre_contacto': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '56912345678'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }