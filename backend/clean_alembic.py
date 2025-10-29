import sqlite3

conn = sqlite3.connect('app.db')
conn.execute('DELETE FROM alembic_version WHERE version_num = "9c2cb41c0581"')
conn.commit()
conn.close()
print('Cleaned alembic_version')
