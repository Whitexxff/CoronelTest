import shutil, os, datetime, time, getpass

DB_FILE = 'db.sqlite3'
DRIVE_FOLDER = 'Respaldo_Ferreteria'

def get_drive_path():
    user = getpass.getuser()
    paths = [
        f"G:\\Mi unidad", f"G:\\My Drive",
        f"C:\\Users\\{user}\\Google Drive", f"C:\\Users\\{user}\\OneDrive"
    ]
    for p in paths:
        if os.path.exists(p): return os.path.join(p, DRIVE_FOLDER)
    return None

def backup():
    destinos = [os.path.join(os.getcwd(), 'Respaldos_Locales')]
    drive = get_drive_path()
    if drive: destinos.append(drive)

    fname = f"Respaldo_{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M')}.sqlite3"

    if os.path.exists(DB_FILE):
        for dest in destinos:
            if not os.path.exists(dest): os.makedirs(dest)
            try:
                shutil.copy2(DB_FILE, os.path.join(dest, fname))
                print(f"✅ Guardado en: {dest}")
                # Limpieza simple (mantiene últimos 30)
                files = sorted([os.path.join(dest, f) for f in os.listdir(dest) if f.endswith('.sqlite3')])
                while len(files) > 30:
                    os.remove(files.pop(0))
            except Exception as e: print(f"Error: {e}")

if __name__ == "__main__":
    backup()
    time.sleep(3)