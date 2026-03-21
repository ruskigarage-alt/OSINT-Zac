# DataMiner - Script de Minería de Datos

Script Python para extraer datos de múltiples fuentes y guardarlos en formato JSON.

## Características

✅ **Web Scraping**: Extrae datos de sitios web  
✅ **API REST**: Obtiene datos de APIs JSON  
✅ **Archivos locales**: Importa CSV y JSON  
✅ **Datos manuales**: Agrega registros directamente  
✅ **Limpieza**: Elimina duplicados  
✅ **Exportación**: Guarda en JSON organizado  

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

### Opción 1: Servidor web interactivo
Para usar el scoreboard con botón de minería:

```bash
pip install -r requirements.txt
python3 app.py
```

Luego abre http://localhost:5000 en tu navegador. El botón "Iniciar Minería de Datos" ejecutará el proceso de minado y actualizará el scoreboard automáticamente.

### Opción 2: Script básico
```bash
python3 data_miner.py
```

### Opción 3: Ver scoreboard estático
Abre `index.html` directamente en tu navegador (requiere que los archivos JSON existan en `output/`).

```python
from data_miner import DataMiner

# Crear minero de datos
miner = DataMiner(output_dir='datos')

# Minar desde web
miner.minar_desde_url('https://ejemplo.com', 'p')

# Minar desde API
miner.minar_desde_api('https://api.ejemplo.com/datos')

# Minar archivo local
miner.minar_desde_archivo('archivo.csv')

# Agregar datos manualmente
miner.agregar_dato_manual({'nombre': 'John', 'edad': 30})

# Filtrar datos
datos_filtrados = miner.filtrar_datos('nombre', 'John')

# Limpiar duplicados
miner.limpiar_duplicados()

# Guardar
miner.guardar_json('mi_archivo.json')
```

## Métodos disponibles

| Método | Descripción |
|--------|------------|
| `minar_desde_url(url, selector)` | Extrae datos de una página web |
| `minar_desde_api(url, params)` | Obtiene datos más de una API |
| `minar_desde_archivo(ruta)` | Importa datos de CSV/JSON |
| `agregar_dato_manual(dato)` | Añade datos manualmente |
| `filtrar_datos(clave, valor)` | Filtra registros |
| `limpiar_duplicados()` | Elimina duplicados |
| `guardar_json(nombre)` | Exporta a JSON |
| `obtener_resumen()` | Genera resumen de datos |

## Ejemplos

### Ejemplo 1: Web Scraping
```python
miner = DataMiner()
miner.minar_desde_url('https://es.wikipedia.org/wiki/Python', 'p')
miner.guardar_json('wikipedia.json')
```

### Ejemplo 2: API Pública
```python
miner = DataMiner()
miner.minar_desde_api('https://jsonplaceholder.typicode.com/posts')
miner.guardar_json('posts.json')
```

### Ejemplo 3: Datos locales
```python
miner = DataMiner()
miner.minar_desde_archivo('datos.csv')
miner.limpiar_duplicados()
miner.guardar_json('datos_procesados.json')
```

## Estructura de salida JSON

```json
[
  {
    "nombre": "John",
    "edad": 30,
    "fuente": "manual",
    "fecha": "2026-03-17T10:30:45.123456"
  }
]
```

## Visualización en GitHub Pages

El proyecto incluye un scoreboard estático en `docs/index.html` que se puede visualizar en GitHub Pages:

1. Sube el repositorio a GitHub.
2. Ve a Settings > Pages.
3. Selecciona "Deploy from a branch" > Branch: main > Folder: /docs.
4. Guarda y espera a que se despliegue.
5. La URL será `https://tuusuario.github.io/DataMiner/`.

El scoreboard muestra datos embebidos y es completamente navegable por robots.

## Requisitos

- Python 3.7+
- requests
- beautifulsoup4
