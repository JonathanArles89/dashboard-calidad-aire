# Dashboard Interactivo: Calidad del Aire en Colombia (Promedio Anual)

## Descripción del proyecto

Este proyecto transforma el Análisis Exploratorio de Datos (EDA) desarrollado sobre el monitoreo atmosférico en Colombia en una aplicación web interactiva construida con **Streamlit**. Su objetivo es comunicar de forma clara y accesible los patrones espaciales, temporales y normativos de la calidad del aire a tomadores de decisiones, directivos y profesionales no especializados en estadística.

La aplicación utiliza el conjunto de datos oficiales **Calidad del Aire en Colombia (Promedio Anual)** publicado por el **IDEAM** a través del portal de datos abiertos (`datos.gov.co`), tomando como referencia los límites máximos permisibles establecidos en la **Resolución 2254 de 2017** del Ministerio de Ambiente y Desarrollo Sostenible.

## Acceso al Dashboard y Vista Previa

* **Aplicación publicada en Streamlit Community Cloud:** https://dashboard-calidad-aire-ar4pykebcqbwenyxb6syjk.streamlit.app/

![Vista general del dashboard interactivo](docs/captura_dashboard.png)

## Hallazgos principales del EDA

* **Impacto del tráfico e industria:** Las estaciones ubicadas en corredores de alto flujo vehicular y zonas industriales registran concentraciones promedio anuales de material particulado fino ($\text{PM}_{2.5}$) significativamente mayores que las estaciones de fondo ($p < 0.05$), concentrando los episodios que superan el límite legal de $25\ \mu\text{g/m}^3$.
* **Co-variación entre partículas respirables y finas:** Existe una fuerte asociación lineal positiva ($r \approx 0.81$) entre $\text{PM}_{10}$ y $\text{PM}_{2.5}$, explicada por su relación física granulométrica y por compartir fuentes urbanas de combustión y resuspensión.
* **Alta variabilidad puntual en gases:** Contaminantes como el $\text{SO}_2$ y el $\text{NO}_2$ presentan coeficientes de variación superiores al $80\%$, reflejando focos localizados de emisión industrial y vehicular.
* **Tendencia nacional y sesgo de cobertura:** Aunque los promedios nacionales de $\text{PM}_{10}$ y $\text{PM}_{2.5}$ muestran una tendencia descendente en los últimos años, persisten focos críticos locales y existe una marcada concentración de estaciones en la región Andina frente a la baja cobertura en la Orinoquía y la Amazonía.

## Instrucciones de instalación y ejecución local

1. Clonar este repositorio en el equipo local:
   ```bash
   git clone https://github.com/JonathanArles89/dashboard-calidad-aire.git
   cd dashboard-calidad-aire
