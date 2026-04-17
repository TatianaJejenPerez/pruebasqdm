import pandas as pd
from sqlalchemy import create_engine
import urllib
import re
from rapidfuzz import fuzz
from datetime import datetime

# =========================================================
# 1. CONEXIÓN
# =========================================================

input_path = r"C:\Users\tatia\Downloads\prueba_claro\\"

params = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost\\SQLEXPRESS;"
    "DATABASE=prueba_Cla;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# =========================================================
# 2. EXTRACCIÓN
# =========================================================

clientes = pd.read_csv(input_path + "01_clientes_b2b.csv")
fact = pd.read_csv(input_path + "02_productos_facturacion.csv")
interacciones = pd.read_csv(input_path + "03_interacciones_comerciales.csv")
empresas = pd.read_csv(input_path + "04_maestro_empresas.csv")

# =========================================================
# 3. LIMPIEZA BASE (STAGING)
# =========================================================

def clean_text(df):
    for col in df.select_dtypes(include="object").columns:
        df[col] = (
            df[col]
            .astype(str)
            .str.strip()
            .str.lower()
            .str.replace(r"\s+", " ", regex=True)
        )
    return df

clientes = clean_text(clientes)
fact = clean_text(fact)
interacciones = clean_text(interacciones)
empresas = clean_text(empresas)

# =========================================================
# 4. MAPEO DE VALORES (CALIDAD DE DATOS)
# =========================================================

mapa_canal = {
    "eventO": "evento",
    "evento ": "evento",
    "whatsapp ": "whatsapp"
}

interacciones["canal_contacto"] = interacciones["canal_contacto"].replace(mapa_canal)

# =========================================================
# 5. NORMALIZACIÓN DE RAZÓN SOCIAL (MASTER DATA)
# =========================================================

def clean_razon(text):
    if pd.isna(text):
        return text
    text = text.lower()
    text = re.sub(r"\.", "", text)
    text = re.sub(r"s\.a\.s|sas", "sas", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

empresas["razon_social_limpia"] = empresas["razon_social_maestro"].apply(clean_razon)

# =========================================================
# 6. DATA QUALITY (FUZZY MATCHING - CONTROL)
# =========================================================

def find_similar_names(df):
    results = []

    names = df["razon_social_limpia"].dropna().unique()

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            score = fuzz.ratio(names[i], names[j])

            if score > 85:
                results.append({
                    "nombre_1": names[i],
                    "nombre_2": names[j],
                    "score": score
                })

    return pd.DataFrame(results)

dq_empresas = find_similar_names(empresas)

# =========================================================
# 7. NORMALIZACIÓN DE NIT (CLAVE DE NEGOCIO)
# =========================================================

for df in [clientes, empresas, interacciones]:
    if "nit" in df.columns:
        df["nit"] = df["nit"].astype(str).str.strip()

# =========================================================
# 8. FECHA DE CARGUE (TRAZABILIDAD)
# =========================================================

fecha_cargue = datetime.now()

clientes["fecha_cargue"] = fecha_cargue
fact["fecha_cargue"] = fecha_cargue
interacciones["fecha_cargue"] = fecha_cargue
empresas["fecha_cargue"] = fecha_cargue

# =========================================================
# 9. CONTROL DE DUPLICADOS (CLIENTES Y EMPRESAS)
# =========================================================

# CLIENTES: evitar duplicados por NIT
clientes = clientes.drop_duplicates(subset=["nit"])

# EMPRESAS: evitar duplicados por NIT o razón social limpia
empresas = empresas.drop_duplicates(subset=["nit", "razon_social_limpia"])

# =========================================================
# 10. CARGA A STAGING (NO DIM NI FACT)
# =========================================================

clientes.to_sql("stg_clientes", engine, schema="stg", if_exists="append", index=False)
fact.to_sql("stg_facturacion", engine, schema="stg", if_exists="append", index=False)
interacciones.to_sql("stg_interacciones", engine, schema="stg", if_exists="append", index=False)
empresas.to_sql("stg_empresas", engine, schema="stg", if_exists="append", index=False)

# DATA QUALITY OUTPUT
if not dq_empresas.empty:
    dq_empresas.to_sql("dq_empresas_similares", engine, schema="stg", if_exists="append", index=False)

# =========================================================
# 11. VALIDACIÓN FINAL
# =========================================================

print("✔ Clientes:", len(clientes))
print("✔ Facturación:", len(fact))
print("✔ Interacciones:", len(interacciones))
print("✔ Empresas:", len(empresas))
print("✔ DQ registros:", len(dq_empresas))

print("✅ ETL COMPLETA EJECUTADA (STAGING + DATA QUALITY + CONTROL DUPLICADOS)")