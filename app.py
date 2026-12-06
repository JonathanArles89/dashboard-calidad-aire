from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import streamlit as st

# ------------------------------------------------------------------------------
# 1. Configuración general de la página
# ------------------------------------------------------------------------------
st.set_page_config(
    page_title="Calidad del Aire en Colombia | Dashboard Ejecutivo",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

sns.set_theme(style="whitegrid", context="notebook")

# Límites máximos permisibles anuales según Resolución 2254 de 2017 (Colombia)
LIMITES_NORMATIVOS = {
    "PM10": 50.0,
    "PM2.5": 25.0,
    "NO2": 40.0,
    "SO2": 50.0
}

# ------------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando registros de calidad del aire del IDEAM...")
@st.cache_data(show_spinner="Cargando registros de calidad del aire del IDEAM...")
def cargar_datos() -> pd.DataFrame:
    base_dir = Path(__file__).resolve().parent
    rutas_locales = [
        base_dir / "data" / "processed" / "calidad_aire_colombia.csv",
        base_dir / "calidad_aire_colombia.csv"
    ]

    df = None
    for ruta in rutas_locales:
        if ruta.exists():
            df = pd.read_csv(ruta)
            break

    if df is None:
        url_datos = "https://www.datos.gov.co/resource/kekd-7v7h.csv?$limit=50000"
        df = pd.read_csv(url_datos)

    # Estandarización segura de nombres de columnas (sin duplicar cod_departamento / cod_municipio)
    mapeo = {}
    for col in df.columns:
        c_low = col.lower().strip()
        if c_low in ["a_o", "año", "anio", "fecha"]:
            mapeo[col] = "anio"
        elif "autoridad" in c_low:
            mapeo[col] = "autoridad_ambiental"
        elif c_low in ["estaci_n", "estacion", "nombre_de_la_estacion"] or ("nombre_de_la_estaci" in c_low):
            mapeo[col] = "estacion"
        elif "tecnolog" in c_low:
            mapeo[col] = "tecnologia"
        elif c_low == "latitud":
            mapeo[col] = "latitud"
        elif c_low == "longitud":
            mapeo[col] = "longitud"
        elif "digo_del_departamento" in c_low or "codigo_del_departamento" in c_low or c_low == "cod_departamento":
            mapeo[col] = "cod_departamento"
        elif "departamento" in c_low and "digo" not in c_low and not c_low.startswith("cod_"):
            mapeo[col] = "departamento"
        elif "digo_del_municipio" in c_low or "codigo_del_municipio" in c_low or c_low == "cod_municipio":
            mapeo[col] = "cod_municipio"
        elif "municipio" in c_low and "digo" not in c_low and not c_low.startswith("cod_"):
            mapeo[col] = "municipio"
        elif "tipo_de_estaci" in c_low or "tipo_estacion" in c_low:
            mapeo[col] = "tipo_estacion"
        elif "tiempo_de_exposici" in c_low or "tiempo_exposicion" in c_low:
            mapeo[col] = "tiempo_exposicion"
        elif c_low == "variable":
            mapeo[col] = "variable"
        elif "unidad" in c_low:
            mapeo[col] = "unidades"
        elif c_low == "promedio" or "concentraci" in c_low:
            mapeo[col] = "concentracion"

    df = df.rename(columns=mapeo)
    df = df.loc[:, ~df.columns.duplicated()].copy()

    df["concentracion"] = pd.to_numeric(df["concentracion"], errors="coerce")
    df["anio"] = pd.to_numeric(df["anio"], errors="coerce")
    df = df.dropna(subset=["anio", "variable", "concentracion"]).copy()
    df["anio"] = df["anio"].astype(int)

    if "tipo_estacion" in df.columns:
        df["tipo_estacion"] = df["tipo_estacion"].fillna("Sin clasificar").replace({"Trafico": "Tráfico"})

    return df

df = cargar_datos()

# ------------------------------------------------------------------------------
# 3. Encabezado principal
# ------------------------------------------------------------------------------
st.title("🌿 Monitoreo de la Calidad del Aire en Colombia (Promedio Anual)")
st.markdown(
    "Herramienta interactiva de apoyo a la toma de decisiones ambientales basada en los registros "
    "históricos del **IDEAM (`datos.gov.co`)** y la normativa colombiana (**Resolución 2254 de 2017**)."
)

# ------------------------------------------------------------------------------
# 4. Panel lateral (Sidebar) con filtros interactivos
# ------------------------------------------------------------------------------
with st.sidebar:
    st.header("🎛️ Panel de Filtros")
    st.caption("Ajusta los criterios para actualizar dinámicamente las métricas y gráficos.")

    # Filtro 1 (Categórico - Selectbox): Contaminante (evita mezclar unidades físicas)
    orden_preferido = ["PM2.5", "PM10", "O3", "NO2", "SO2", "CO"]
    vars_disponibles = df["variable"].unique().tolist()
    opciones_var = [v for v in orden_preferido if v in vars_disponibles] + [
        v for v in sorted(vars_disponibles) if v not in orden_preferido
    ]
    contaminante_sel = st.selectbox(
        "1. Selecciona el contaminante:",
        options=opciones_var,
        index=0,
        help="Cada contaminante se mide en su propia unidad física (µg/m³ o ppm)."
    )

    df_var = df[df["variable"] == contaminante_sel].copy()
    unidad_actual = (
        df_var["unidades"].dropna().iloc[0]
        if ("unidades" in df_var.columns and not df_var["unidades"].dropna().empty)
        else "µg/m³"
    )

    # Filtro 2 (Categórico - Multiselect): Tipo de estación de monitoreo
    tipos_disponibles = sorted(df_var["tipo_estacion"].dropna().unique().tolist())
    tipos_sel = st.multiselect(
        "2. Tipo de estación de monitoreo:",
        options=tipos_disponibles,
        default=tipos_disponibles,
        help="Filtra según el entorno de la estación (Tráfico, Industrial, Fondo, Suburbana, etc.)."
    )

    # Filtro 3 (Numérico - Slider): Rango de años
    anio_min = int(df_var["anio"].min())
    anio_max = int(df_var["anio"].max())
    if anio_min < anio_max:
        rango_anios = st.slider(
            "3. Rango de años de monitoreo:",
            min_value=anio_min,
            max_value=anio_max,
            value=(anio_min, anio_max),
            step=1
        )
    else:
        rango_anios = (anio_min, anio_max)
        st.info(f"Año único disponible: {anio_min}")

    st.divider()
    st.markdown(
        "**Fuente:** IDEAM / SISAIRE (`datos.gov.co`)  \n"
        "**Autor:** Jonathan Arles Ramírez Sánchez  \n"
        "**Curso:** Programación para el Análisis de Datos (UNAD)"
    )

# Aplicar filtros al DataFrame
df_filtrado = df_var[
    (df_var["tipo_estacion"].isin(tipos_sel))
    & (df_var["anio"] >= rango_anios[0])
    & (df_var["anio"] <= rango_anios[1])
].copy()

if df_filtrado.empty:
    st.warning("⚠️ No hay registros disponibles con la combinación de filtros actual. Selecciona al menos un tipo de estación en el panel izquierdo.")
    st.stop()

# ------------------------------------------------------------------------------
# 5. Navegación por secciones principales
# ------------------------------------------------------------------------------
tab_exp, tab_viz, tab_stat, tab_hallazgos = st.tabs([
    "📋 Exploración de datos",
    "📊 Visualizaciones",
    "⚖️ Validación estadística",
    "💡 Hallazgos (Audiencia no técnica)"
])

# ==============================================================================
# SECCIÓN 1: EXPLORACIÓN DE DATOS
# ==============================================================================
with tab_exp:
    st.subheader(f"Resumen ejecutivo de mediciones — {contaminante_sel} ({unidad_actual})")

    conteo_reg = len(df_filtrado)
    media_conc = df_filtrado["concentracion"].mean()
    std_conc = df_filtrado["concentracion"].std()
    estaciones_unicas = df_filtrado["estacion"].nunique() if "estacion" in df_filtrado.columns else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Registros analizados", f"{conteo_reg:,}")
    col2.metric(f"Promedio ({unidad_actual})", f"{media_conc:.2f}")
    col3.metric(f"Variación típica ± ({unidad_actual})", f"{std_conc:.2f}")
    col4.metric("Estaciones activas", f"{estaciones_unicas:,}")

    limite_norma = LIMITES_NORMATIVOS.get(contaminante_sel)
    if limite_norma is not None:
        excedencias = (df_filtrado["concentracion"] > limite_norma).sum()
        pct_exc = (excedencias / conteo_reg) * 100
        st.info(
            f"📌 **Referencia normativa colombiana (Resolución 2254 de 2017):** El límite máximo permisible anual "
            f"para **{contaminante_sel}** es de **{limite_norma:.0f} {unidad_actual}**. Bajo los filtros actuales, "
            f"**{excedencias:,} registros ({pct_exc:.1f}%)** superaron dicho umbral."
        )

    st.markdown("#### Detalle de registros filtrados")
    cols_vista = [
        c for c in ["anio", "departamento", "municipio", "estacion", "tipo_estacion", "concentracion", "unidades"]
        if c in df_filtrado.columns
    ]
    st.dataframe(
        df_filtrado[cols_vista].sort_values(by=["anio", "concentracion"], ascending=[False, False]),
        use_container_width=True,
        height=360
    )

# ==============================================================================
# SECCIÓN 2: VISUALIZACIONES (Gráficos reactivos de Tarea 3 Parte 3)
# ==============================================================================
with tab_viz:
    st.subheader(f"Comportamiento espacial, temporal y por entorno de {contaminante_sel}")

    col_g1, col_g2 = st.columns(2)

    # Gráfico 1 (Tarea 3 Parte 3): Boxplot por tipo de estación
    with col_g1:
        st.markdown("**1. Niveles de contaminación según el entorno de la estación**")
        fig1, ax1 = plt.subplots(figsize=(7, 4.5))
        orden_tipos = (
            df_filtrado.groupby("tipo_estacion")["concentracion"]
            .median()
            .sort_values(ascending=False)
            .index
        )
        sns.boxplot(
            data=df_filtrado,
            x="tipo_estacion",
            y="concentracion",
            order=orden_tipos,
            palette="Set2",
            flierprops=dict(marker="o", markerfacecolor="#d62728", markersize=4, alpha=0.6),
            ax=ax1
        )
        if limite_norma is not None:
            ax1.axhline(
                limite_norma,
                color="#d62728",
                linestyle="--",
                linewidth=1.3,
                label=f"Límite legal anual ({limite_norma:.0f} {unidad_actual})"
            )
            ax1.legend(loc="upper right", fontsize=8.5)

        ax1.set_title(f"Distribución de {contaminante_sel} por tipo de estación", fontsize=11, fontweight="bold")
        ax1.set_xlabel("Tipo de estación")
        ax1.set_ylabel(f"Concentración anual ({unidad_actual})")
        ax1.tick_params(axis="x", rotation=20)
        fig1.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

    # Gráfico 2 (Tarea 3 Parte 3): Evolución temporal anual por tipo de estación
    with col_g2:
        st.markdown("**2. Evolución histórica del promedio anual**")
        fig2, ax2 = plt.subplots(figsize=(7, 4.5))
        serie_anual = (
            df_filtrado.groupby(["anio", "tipo_estacion"])["concentracion"]
            .mean()
            .reset_index()
        )
        sns.lineplot(
            data=serie_anual,
            x="anio",
            y="concentracion",
            hue="tipo_estacion",
            marker="o",
            linewidth=2.0,
            ax=ax2
        )
        if limite_norma is not None:
            ax2.axhline(
                limite_norma,
                color="black",
                linestyle="--",
                alpha=0.6,
                label=f"Límite legal ({limite_norma:.0f} {unidad_actual})"
            )

        ax2.set_title(f"Tendencia anual de {contaminante_sel} por entorno", fontsize=11, fontweight="bold")
        ax2.set_xlabel("Año de monitoreo")
        ax2.set_ylabel(f"Promedio anual ({unidad_actual})")
        ax2.legend(title="Tipo de estación", fontsize=8, loc="upper right")
        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    # Gráfico 3 (Tarea 3 Parte 3): Comparación entre principales departamentos
    st.markdown("**3. Comparación territorial: Top 10 departamentos con mayor concentración promedio**")
    if "departamento" in df_filtrado.columns:
        top_deptos = (
            df_filtrado.groupby("departamento")["concentracion"]
            .agg(["mean", "count"])
            .sort_values(by="mean", ascending=False)
            .head(10)
            .reset_index()
        )
        fig3, ax3 = plt.subplots(figsize=(10, 4.2))
        sns.barplot(
            data=top_deptos,
            x="mean",
            y="departamento",
            palette="viridis",
            ax=ax3
        )
        if limite_norma is not None:
            ax3.axvline(
                limite_norma,
                color="#d62728",
                linestyle="--",
                linewidth=1.4,
                label=f"Límite legal anual ({limite_norma:.0f} {unidad_actual})"
            )
            ax3.legend(loc="lower right")

        for i, row in top_deptos.iterrows():
            ax3.text(row["mean"] + (top_deptos["mean"].max() * 0.01), i, f"{row['mean']:.1f}", va="center", fontsize=9)

        ax3.set_title(
            f"Departamentos con mayores niveles promedio de {contaminante_sel} (período seleccionado)",
            fontsize=11.5,
            fontweight="bold"
        )
        ax3.set_xlabel(f"Concentración promedio ({unidad_actual})")
        ax3.set_ylabel("Departamento")
        ax3.set_xlim(0, top_deptos["mean"].max() * 1.12)
        fig3.tight_layout()
        st.pyplot(fig3)
        plt.close(fig3)

# ==============================================================================
# SECCIÓN 3: VALIDACIÓN ESTADÍSTICA (Prueba t de Student de Tarea 3 Parte 1)
# ==============================================================================
with tab_stat:
    st.subheader("¿Influye realmente el tráfico vehicular en la contaminación del aire?")
    st.markdown(
        "En la etapa exploratoria comparamos las mediciones de partículas finas (**PM2.5**, las más "
        "perjudiciales para la salud respiratoria) entre dos entornos muy distintos: **estaciones ubicadas "
        "junto a vías de alto tráfico** frente a **estaciones de fondo** (alejadas de fuentes directas de emisión)."
    )

    df_pm25_rango = df[
        (df["variable"] == "PM2.5")
        & (df["anio"] >= rango_anios[0])
        & (df["anio"] <= rango_anios[1])
    ].copy()

    g_trafico = df_pm25_rango[df_pm25_rango["tipo_estacion"].str.contains("Tráfico|Trafico", case=False, na=False)]["concentracion"].dropna()
    g_fondo = df_pm25_rango[df_pm25_rango["tipo_estacion"].str.contains("Fondo", case=False, na=False)]["concentracion"].dropna()

    if len(g_trafico) >= 5 and len(g_fondo) >= 5:
        t_stat, p_val = stats.ttest_ind(g_trafico, g_fondo, equal_var=False)
        diferencia_pct = ((g_trafico.mean() - g_fondo.mean()) / g_fondo.mean()) * 100

        c1, c2, c3 = st.columns(3)
        c1.metric("Promedio en zonas de Tráfico", f"{g_trafico.mean():.2f} µg/m³", f"{len(g_trafico)} mediciones")
        c2.metric("Promedio en zonas de Fondo", f"{g_fondo.mean():.2f} µg/m³", f"{len(g_fondo)} mediciones")
        c3.metric("Diferencia relativa", f"+{diferencia_pct:.1f}%", "Mayor carga en vías")

        if p_val < 0.05:
            st.success(
                "✅ **Conclusión en lenguaje claro:** La diferencia observada **no es producto de la casualidad**. "
                f"Las zonas con alto flujo vehicular presentan en promedio un **{diferencia_pct:.1f}% más de partículas "
                "finas (PM2.5)** que las zonas urbanas de fondo. Esto confirma con respaldo numérico que el transporte "
                "automotor es uno de los principales responsables de la exposición crónica en nuestras ciudades."
            )
        else:
            st.info(
                "ℹ️ En el subconjunto de años seleccionado no se observa una diferencia suficientemente marcada "
                "entre ambos tipos de estación como para descartar variaciones aleatorias."
            )

        with st.expander("🔍 Ver detalle técnico de la prueba estadística (auditoría académica)"):
            st.write(
                f"- **Prueba aplicada:** Prueba *t* de Student para muestras independientes con varianzas desiguales (Welch), nivel de confianza del 95% ($\alpha = 0.05$).\n"
                f"- **Grupo 1 (Tráfico):** $n = {len(g_trafico)}$, media = ${g_trafico.mean():.2f}\ \mu\text{{g/m}}^3$, desviación estándar = ${g_trafico.std():.2f}$.\n"
                f"- **Grupo 2 (Fondo):** $n = {len(g_fondo)}$, media = ${g_fondo.mean():.2f}\ \mu\text{{g/m}}^3$, desviación estándar = ${g_fondo.std():.2f}$.\n"
                f"- **Resultados:** Estadístico $t = {t_stat:.4f}$ | Valor $p = {p_val:.6e}$."
            )
    else:
        st.warning("Amplía el rango de años en el panel izquierdo para contar con suficientes mediciones en ambos grupos.")

# ==============================================================================
# SECCIÓN 4: HALLAZGOS (Componente 2 — Narrativa para audiencia no técnica)
# ==============================================================================
with tab_hallazgos:
    st.subheader("Resumen Ejecutivo para la Toma de Decisiones Ambientales")

    st.markdown("""
### 1. ¿Qué analicé?
Revisamos el historial oficial de calidad del aire en Colombia recopilado por el **IDEAM** a través de las estaciones de monitoreo ambiental ubicadas en distintos departamentos y municipios del país. El estudio se enfocó especialmente en el polvo y las partículas microscópicas suspendidas en el aire (**PM10** y **PM2.5**), que son los contaminantes más vigilados en Colombia porque penetran en las vías respiratorias y afectan directamente la salud de la población.

### 2. ¿Qué encontré?
* **Las zonas de tráfico e industria concentran los niveles más altos:** Las estaciones ubicadas junto a avenidas principales y corredores industriales registran concentraciones de partículas finas muy superiores a las de zonas residenciales tranquilas o de fondo, superando en varios puntos críticos el límite anual permitido por la ley colombiana.
* **Ambos tipos de partículas suben y bajan al mismo ritmo:** En las ciudades y años donde aumenta el polvo respirable (PM10), también aumenta de forma proporcional el material particulado fino (PM2.5). Esto ocurre porque las partículas finas forman parte del mismo conjunto de partículas en el aire y ambos contaminantes provienen de fuentes compartidas, como motores diésel, procesos industriales y quema de combustibles.
* **Mejora gradual en el promedio nacional, pero con focos críticos persistentes:** Aunque el promedio general del país muestra una tendencia a disminuir en los últimos años, existen puntos específicos (como sectores industriales y de transporte pesado en Bogotá, el Valle de Aburrá y Yumbo) que mantienen niveles preocupantes. Además, la red de medición está concentrada en la región Andina y tiene muy poca cobertura en la Orinoquía y la Amazonía.

### 3. ¿Qué significa?
Para un directivo o gestor ambiental, estos resultados indican que **los promedios nacionales pueden ocultar emergencias locales**: aunque el país en conjunto parezca cumplir la norma, quienes viven o trabajan cerca de corredores de transporte pesado e industrias siguen respirando aire por encima de los límites saludables. Asimismo, combatir únicamente el polvo grueso de las calles no basta si no se reducen las emisiones de combustión que generan las partículas más finas.

### 4. ¿Qué se recomendaría?
1. **Priorizar zonas de bajas emisiones:** Focalizar los controles vehiculares, la renovación de flotas de carga y transporte público (hacia tecnologías eléctricas o Euro VI) y la vigilancia industrial en los corredores críticos ya identificados.
2. **Adoptar alertas preventivas basadas en el monitoreo continuo:** Utilizar las estaciones de tráfico e industria como sistema de alerta temprana para activar medidas de movilidad sostenible en épocas secas o de baja dispersión de vientos.
3. **Ampliar la cobertura geográfica de medición:** Invertir en sensores y estaciones en regiones subrepresentadas (como la Orinoquía y la Amazonía) para detectar oportunamente el impacto de quemas forestales y expansión urbana.
""")

    # Dos visualizaciones en lenguaje no técnico que ilustran los hallazgos principales
    st.markdown("#### Evidencia visual de los hallazgos clave")
    col_h1, col_h2 = st.columns(2)

    df_pm25_all = df[df["variable"] == "PM2.5"].copy()

    with col_h1:
        fig_h1, ax_h1 = plt.subplots(figsize=(6.8, 4.3))
        resumen_entorno = (
            df_pm25_all[df_pm25_all["tipo_estacion"].isin(["Tráfico", "Industrial", "Suburbana", "Fondo"])]
            .groupby("tipo_estacion")["concentracion"]
            .mean()
            .sort_values(ascending=False)
            .reset_index()
        )
        sns.barplot(
            data=resumen_entorno,
            x="tipo_estacion",
            y="concentracion",
            palette=["#d62728", "#ff7f0e", "#2b8cbe", "#4daf4a"],
            ax=ax_h1
        )
        ax_h1.axhline(25, color="black", linestyle="--", linewidth=1.2, label="Límite máximo legal en Colombia (25 µg/m³)")
        ax_h1.set_title("Contaminación promedio según el entorno urbano", fontsize=11, fontweight="bold")
        ax_h1.set_xlabel("Entorno donde se ubica la estación")
        ax_h1.set_ylabel("Partículas finas en el aire (µg/m³)")
        ax_h1.legend(loc="upper right", fontsize=8.5)
        fig_h1.tight_layout()
        st.pyplot(fig_h1)
        plt.close(fig_h1)

    with col_h2:
        fig_h2, ax_h2 = plt.subplots(figsize=(6.8, 4.3))
        df_piv = df[df["variable"].isin(["PM10", "PM2.5"])].pivot_table(
            index=["anio", "estacion", "tipo_estacion"],
            columns="variable",
            values="concentracion",
            aggfunc="mean"
        ).dropna().reset_index()

        sns.scatterplot(
            data=df_piv,
            x="PM10",
            y="PM2.5",
            alpha=0.65,
            color="#1f77b4",
            s=45,
            ax=ax_h2
        )
        sns.regplot(
            data=df_piv,
            x="PM10",
            y="PM2.5",
            scatter=False,
            color="#d62728",
            line_kws={"linewidth": 1.5, "label": "Comportamiento conjunto observado"},
            ax=ax_h2
        )
        ax_h2.set_title("Comportamiento conjunto de partículas gruesas y finas", fontsize=11, fontweight="bold")
        ax_h2.set_xlabel("Polvo y partículas respirables PM10 (µg/m³)")
        ax_h2.set_ylabel("Partículas finas PM2.5 (µg/m³)")
        ax_h2.legend(loc="upper left", fontsize=8.5)
        fig_h2.tight_layout()
        st.pyplot(fig_h2)
        plt.close(fig_h2)
