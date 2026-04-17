from sqlalchemy import create_engine
import urllib

# 🔹 conexión
params = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost\\SQLEXPRESS;"
    "DATABASE=prueba_Cla;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# 🔹 test
conn = engine.connect()
print("✅ conexión exitosa")
conn.close()