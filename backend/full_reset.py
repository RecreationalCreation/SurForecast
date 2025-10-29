import os
import sqlite3

# Remove o banco de dados E todas as caches
db_path = 'app.db'
pycache_dirs = ['__pycache__', 'app/__pycache__', 'migrations/__pycache__']

# Remove banco
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Removed {db_path}")

# Remove pycaches
for pdir in pycache_dirs:
    if os.path.exists(pdir):
        import shutil
        shutil.rmtree(pdir)
        print(f"Removed {pdir}")

print("Cleaned up!")
