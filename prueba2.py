import pandas as pd
from sqlalchemy import create_engine
import urllib
import re
from rapidfuzz import fuzz
from datetime import datetime

# ----------------------------
# 🔹 1. CONFIGURACIÓN
# ----------------------------

input_path = r"C:\Users\tatia\Downloads\prueba_claro\\"

params = urllib.parse.quote_plus(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost\\SQLEXPRESS;"
    "DATABASE=prueba_Cla;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)

engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# ----------------------------
# 🔹 2. EXTRACCIÓN
# ----------------------------

clientes = pd.read_csv(input_path + "01_clientes_b2b.csv")
fact = pd.read_csv(input_path + "02_productos_facturacion.csv")
interacciones = pd.read_csv(input_path + "03_interacciones_comerciales.csv")
empresas = pd.read_csv(input_path + "04_maestro_empresas.csv")

# ----------------------------
# 🔹 3. NORMALIZACIÓN GENERAL
# ----------------------------

def normalize_text(df):
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip().str.lower()
    return df

clientes = normalize_text(clientes)
fact = normalize_text(fact)
interacciones = normalize_text(interacciones)
empresas = normalize_text(empresas)

# ----------------------------
# 🔹 4. NORMALIZACIÓN ESPECÍFICA
# ----------------------------

def clean_razon_social(text):
    if pd.isna(text):
        return text
    
    text = text.lower()
    text = re.sub(r'\.', '', text)              # quitar puntos
    text = re.sub(r's\.a\.s|sas', 'sas', text)  # unificar SAS
    text = re.sub(r'\s+', ' ', text)            # quitar dobles espacios
    return text.strip()

if 'razon_social_maestro' in empresas.columns:
    empresas['razon_social_limpia'] = empresas['razon_social_maestro'].apply(clean_razon_social)

# Normalizar NIT (quitar espacios)
if 'nit' in empresas.columns:
    empresas['nit'] = empresas['nit'].astype(str).str.strip()

if 'nit' in clientes.columns:
    clientes['nit'] = clientes['nit'].astype(str).str.strip()

# Estandarizar ciudad (ejemplo simple)
if 'ciudad' in clientes.columns:
    clientes['ciudad'] = clientes['ciudad'].str.replace('bogota', 'bogotá')

# ----------------------------
# 🔹 5. LIMPIEZA BÁSICA
# ----------------------------

# eliminar duplicados clientes
if 'cliente_id' in clientes.columns:
    clientes = clientes.drop_duplicates(subset=['cliente_id'])
    clientes = clientes[clientes['cliente_id'].notnull()]

# limpiar ingresos
if 'ingreso' in fact.columns:
    fact['ingreso'] = pd.to_numeric(fact['ingreso'], errors='coerce')
    fact = fact[fact['ingreso'].notnull()]

fecha_cargue = datetime.now()

# agregar a cada dataframe
clientes['fecha_cargue'] = fecha_cargue
fact['fecha_cargue'] = fecha_cargue
interacciones['fecha_cargue'] = fecha_cargue
empresas['fecha_cargue'] = fecha_cargue

#------------------------------------------------------

def find_similar_names(df):
    results = []
    
    unique_names = df['razon_social_limpia'].dropna().unique()
    
    for i in range(len(unique_names)):
        for j in range(i + 1, len(unique_names)):
            name1 = unique_names[i]
            name2 = unique_names[j]
            
            score = fuzz.ratio(name1, name2)
            
            if score > 85:
                results.append({
                    "nombre_1": name1,
                    "nombre_2": name2,
                    "score": score
                })
    
    return pd.DataFrame(results)

similar_df = find_similar_names(empresas)
if not similar_df.empty:
    similar_df.to_sql("empresas_similares", engine, schema="stg", if_exists="replace", index=False)

# ----------------------------
# 🔹 6. CARGA A SQL SERVER (STAGING)
# ----------------------------

clientes.to_sql("clientes", engine, schema="stg", if_exists="replace", index=False)
clientes = clientes.reset_index(drop=True)
clientes['cliente_id'] = clientes.index + 1
empresas.to_sql("empresas", engine, schema="stg", if_exists="replace", index=False)
fact.to_sql("facturacion", engine, schema="stg", if_exists="replace", index=False)
interacciones.to_sql("interacciones", engine, schema="stg", if_exists="replace", index=False)


print("✅ ETL cargada con normalización a SQL Server (staging)")