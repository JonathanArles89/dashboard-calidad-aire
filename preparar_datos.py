import os
import pandas as pd

url_datos = "https://www.datos.gov.co/resource/kekd-7v7h.csv?$limit=50000"
print("Descargando dataset desde datos.gov.co...")
df = pd.read_csv(url_datos)

mapeo_columnas = {}
for col in df.columns:
    c_low = col.lower().strip()
    if c_low in ['a_o', 'año', 'anio', 'fecha']:
        mapeo_columnas[col] = 'anio'
    elif 'autoridad' in c_low:
        mapeo_columnas[col] = 'autoridad_ambiental'
    elif c_low == 'id_estacion':
        mapeo_columnas[col] = 'id_estacion'
    elif c_low in ['estaci_n', 'estacion', 'nombre_de_la_estacion'] or ('nombre_de_la_estaci' in c_low):
        mapeo_columnas[col] = 'estacion'
    elif 'tecnolog' in c_low:
        mapeo_columnas[col] = 'tecnologia'
    elif c_low == 'latitud':
        mapeo_columnas[col] = 'latitud'
    elif c_low == 'longitud':
        mapeo_columnas[col] = 'longitud'
    elif 'digo_del_departamento' in c_low or 'codigo_del_departamento' in c_low:
        mapeo_columnas[col] = 'cod_departamento'
    elif 'departamento' in c_low and 'digo' not in c_low:
        mapeo_columnas[col] = 'departamento'
    elif 'digo_del_municipio' in c_low or 'codigo_del_municipio' in c_low:
        mapeo_columnas[col] = 'cod_municipio'
    elif 'municipio' in c_low and 'digo' not in c_low:
        mapeo_columnas[col] = 'municipio'
    elif 'tipo_de_estaci' in c_low or 'tipo_estacion' in c_low:
        mapeo_columnas[col] = 'tipo_estacion'
    elif 'tiempo_de_exposici' in c_low or 'tiempo_exposicion' in c_low:
        mapeo_columnas[col] = 'tiempo_exposicion'
    elif c_low == 'variable':
        mapeo_columnas[col] = 'variable'
    elif 'unidad' in c_low:
        mapeo_columnas[col] = 'unidades'
    elif c_low == 'promedio' or 'concentraci' in c_low:
        mapeo_columnas[col] = 'concentracion'

df.rename(columns=mapeo_columnas, inplace=True)
df['concentracion'] = pd.to_numeric(df['concentracion'], errors='coerce')
df['anio'] = pd.to_numeric(df['anio'], errors='coerce')
if 'tipo_estacion' in df.columns:
    df['tipo_estacion'] = df['tipo_estacion'].replace({'Trafico': 'Tráfico'})

os.makedirs("data/processed", exist_ok=True)
archivo_salida = "data/processed/calidad_aire_colombia.csv"
df.to_csv(archivo_salida, index=False, encoding="utf-8")

tamano_mb = os.path.getsize(archivo_salida) / (1024 * 1024)
print(f"Archivo '{archivo_salida}' guardado con éxito.")
print(f"Filas: {df.shape[0]:,} | Columnas: {df.shape[1]} | Peso: {tamano_mb:.2f} MB")