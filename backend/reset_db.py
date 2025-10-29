import os
import sqlite3

# Remove o banco de dados
db_path = 'app.db'
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Removed {db_path}")

# Criar nova conexão (cria o banco novo)
conn = sqlite3.connect(db_path)
conn.close()
print("Created new database")
