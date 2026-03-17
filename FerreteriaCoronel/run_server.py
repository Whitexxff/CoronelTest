from waitress import serve
from FerreteriaCoronel.wsgi import application
import socket

hostname = socket.gethostname()
ip = socket.gethostbyname(hostname)

print(f"\n🚀 SISTEMA FERRETERÍA INICIADO")
print(f"👉 En este PC:   http://localhost:8000")
print(f"👉 Desde otros:  http://{ip}:8000")
print("Cierre esta ventana para apagar el sistema.\n")

# 4 Hilos es ideal para un Celeron de 2 núcleos/4GB RAM
serve(application, host='0.0.0.0', port=8000, threads=4)