#!/usr/bin/env python3
"""
Script para minar datos de múltiples fuentes y guardarlos en JSON
"""

import json
import sqlite3
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DataMiner:
    def __init__(self, output_dir='output'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.history_dir = self.output_dir / 'history'
        self.history_dir.mkdir(exist_ok=True)
        self.db_path = self.output_dir / 'data_miner.db'
        self.data = []
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mined_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fuente TEXT,
                url TEXT,
                contenido TEXT,
                fecha TEXT,
                raw_json TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def _save_to_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        for item in self.data:
            cursor.execute(
                'INSERT INTO mined_entries (fuente, url, contenido, fecha, raw_json) VALUES (?, ?, ?, ?, ?)',
                (
                    item.get('fuente'),
                    item.get('url'),
                    item.get('contenido'),
                    item.get('fecha'),
                    json.dumps(item, ensure_ascii=False)
                )
            )
        conn.commit()
        conn.close()
    
    def _guardar_historial(self, snapshot_path):
        index_file = self.history_dir / 'index.json'
        if index_file.exists():
            with open(index_file, 'r', encoding='utf-8') as f:
                try:
                    index = json.load(f)
                except json.JSONDecodeError:
                    index = []
        else:
            index = []

        index.append({
            'id': len(index) + 1,
            'timestamp': datetime.now().isoformat(),
            'snapshot': str(snapshot_path.name),
            'total_registros': len(self.data),
            'db_file': str(self.db_path.name)
        })

        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, ensure_ascii=False, indent=2)
    
    def minar_desde_url(self, url, selector=None):
        """
        Mina datos desde una URL usando web scraping
        
        Args:
            url: URL a minar
            selector: Selector CSS opcional para filtrar elementos
        """
        try:
            logger.info(f"Minando datos desde: {url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            if selector:
                elementos = soup.select(selector)
            else:
                elementos = soup.find_all(['p', 'h1', 'h2', 'h3'])
            
            for elemento in elementos:
                self.data.append({
                    'fuente': 'web',
                    'url': url,
                    'contenido': elemento.get_text(strip=True),
                    'fecha': datetime.now().isoformat()
                })
            
            logger.info(f"✓ Se extrajeron {len(elementos)} elementos")
            
        except Exception as e:
            logger.error(f"Error minando URL: {e}")
    
    def minar_desde_api(self, url, params=None):
        """
        Mina datos desde una API REST
        
        Args:
            url: URL de la API
            params: Parámetros de la solicitud
        """
        try:
            logger.info(f"Minando datos desde API: {url}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            api_data = response.json()
            
            # Si es una lista, agregar cada elemento
            if isinstance(api_data, list):
                for item in api_data:
                    item['fuente'] = 'api'
                    item['fecha'] = datetime.now().isoformat()
                    self.data.append(item)
            else:
                api_data['fuente'] = 'api'
                api_data['fecha'] = datetime.now().isoformat()
                self.data.append(api_data)
            
            logger.info(f"✓ Se obtuvieron datos de la API")
            
        except Exception as e:
            logger.error(f"Error minando API: {e}")
    
    def minar_desde_archivo(self, ruta_archivo):
        """
        Mina datos desde un archivo CSV o JSON local
        
        Args:
            ruta_archivo: Ruta al archivo
        """
        try:
            logger.info(f"Minando datos desde archivo: {ruta_archivo}")
            ruta = Path(ruta_archivo)
            
            if ruta.suffix == '.json':
                with open(ruta, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                    if isinstance(datos, list):
                        self.data.extend(datos)
                    else:
                        self.data.append(datos)
            
            elif ruta.suffix == '.csv':
                import csv
                with open(ruta, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        row['fuente'] = 'archivo'
                        row['fecha'] = datetime.now().isoformat()
                        self.data.append(row)
            
            logger.info(f"✓ Se importaron datos del archivo")
            
        except Exception as e:
            logger.error(f"Error minando archivo: {e}")
    
    def agregar_dato_manual(self, dato):
        """Agregar un dato manualmente"""
        if isinstance(dato, dict):
            dato['fecha'] = datetime.now().isoformat()
            self.data.append(dato)
        else:
            self.data.append({'contenido': dato, 'fecha': datetime.now().isoformat()})
    
    def filtrar_datos(self, clave, valor):
        """Filtrar datos por clave y valor"""
        return [d for d in self.data if d.get(clave) == valor]
    
    def limpiar_duplicados(self):
        """Eliminar registros duplicados basados en contenido"""
        visto = set()
        datos_limpios = []
        
        for dato in self.data:
            # Crear una firma del dato
            firma = str(dato)
            if firma not in visto:
                visto.add(firma)
                datos_limpios.append(dato)
        
        self.data = datos_limpios
        logger.info(f"✓ Duplicados eliminados. Registros: {len(self.data)}")
    
    def guardar_json(self, nombre_archivo=None):
        """
        Guardar datos en formato JSON y historial en DB + archivo histórial.

        Args:
            nombre_archivo: Nombre del archivo (si no se proporciona, usa timestamp)
        """
        if not nombre_archivo:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            nombre_archivo = f"datos_{timestamp}.json"

        ruta_salida = self.output_dir / nombre_archivo

        try:
            with open(ruta_salida, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)

            # Guardar snapshot en historial
            snapshot_path = self.history_dir / f"hist_{timestamp}.json"
            with open(snapshot_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)

            self._guardar_historial(snapshot_path)
            self._save_to_db()

            logger.info(f"✓ Datos guardados en: {ruta_salida}")
            logger.info(f"  Total de registros: {len(self.data)}")
            return ruta_salida

        except Exception as e:
            logger.error(f"Error guardando JSON: {e}")
            return None
    
    def generar_index_html_estatico(self):
        """Generar index.html estático con datos embebidos para GitHub Pages"""
        html_template = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DataMiner Scoreboard</title>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #0a0e17;
            --bg2: #111827;
            --bg3: #1a2235;
            --border: #1e2d45;
            --accent: #00d4ff;
            --accent2: #ff6b35;
            --green: #00ff88;
            --yellow: #ffd700;
            --red: #ff4444;
            --purple: #a855f7;
            --text: #e2e8f0;
            --muted: #64748b;
            --font: 'Space Grotesk', sans-serif;
            --mono: 'JetBrains Mono', monospace;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { background: var(--bg); color: var(--text); font-family: var(--font); min-height: 100vh; }

        /* Header */
        .header {
            background: linear-gradient(135deg, #0a0e17 0%, #0d1a2e 100%);
            border-bottom: 1px solid var(--border);
            padding: 0 24px;
            display: flex; align-items: center; justify-content: space-between;
            height: 56px;
        }
        .logo { display: flex; align-items: center; gap: 10px; }
        .logo-icon { width: 28px; height: 28px; background: var(--accent); border-radius: 6px;
            display: flex; align-items: center; justify-content: center; font-size: 14px; color: #000; font-weight: 700; }
        .logo-text { font-size: 15px; font-weight: 600; letter-spacing: 0.5px; }
        .logo-sub { font-size: 11px; color: var(--muted); margin-top: 1px; }
        .header-status { display: flex; align-items: center; gap: 16px; }
        .status-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green);
            animation: pulse 2s infinite; }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
        .status-text { font-size: 12px; color: var(--muted); font-family: var(--mono); }

        /* Nav */
        .nav { display: flex; gap: 2px; padding: 12px 24px 0; border-bottom: 1px solid var(--border); }
        .nav-tab { padding: 8px 16px; border-radius: 6px 6px 0 0; font-size: 13px; cursor: pointer;
            border: 1px solid transparent; border-bottom: none; transition: all .15s;
            color: var(--muted); background: transparent; }
        .nav-tab.active { background: var(--bg2); border-color: var(--border); color: var(--text); }
        .nav-tab:hover:not(.active) { color: var(--text); }

        /* Main */
        .main { padding: 20px 24px; max-width: 1400px; margin: 0 auto; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }

        /* Grid layouts */
        .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }
        @media (max-width: 900px) { .grid-3 { grid-template-columns: 1fr 1fr; } }

        /* Cards */
        .card {
            background: var(--bg2); border: 1px solid var(--border); border-radius: 10px; padding: 16px;
        }
        .card-title { font-size: 11px; text-transform: uppercase; letter-spacing: 1px;
            color: var(--muted); margin-bottom: 12px; font-weight: 600; }
        .card-big { font-size: 32px; font-weight: 700; line-height: 1; font-family: var(--mono); }
        .card-sub { font-size: 12px; color: var(--muted); margin-top: 4px; }

        /* Metric cards */
        .metric-accent { border-top: 2px solid var(--accent); }
        .metric-green { border-top: 2px solid var(--green); }
        .metric-orange { border-top: 2px solid var(--accent2); }

        /* Table */
        .data-table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        .data-table th, .data-table td { padding: 12px; text-align: left; border-bottom: 1px solid var(--border); }
        .data-table th { background: var(--bg3); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; }
        .data-table tr:hover { background: var(--bg3); }
        .source-web { color: var(--accent); }
        .source-api { color: var(--green); }
        .source-archivo { color: var(--yellow); }
        .source-desconocida { color: var(--muted); }

        /* Chart */
        .chart-wrap { position: relative; margin-bottom: 20px; }
        canvas { width: 100% !important; }
    </style>
</head>
<body>
    <!-- Header -->
    <div class="header">
        <div class="logo">
            <div class="logo-icon">DM</div>
            <div>
                <div class="logo-text">DataMiner</div>
                <div class="logo-sub">Scoreboard</div>
            </div>
        </div>
        <div class="header-status">
            <div class="status-dot"></div>
            <span class="status-text">Datos estáticos</span>
        </div>
    </div>

    <!-- Nav -->
    <div class="nav">
        <div class="nav-tab active" data-tab="dashboard">Dashboard</div>
        <div class="nav-tab" data-tab="datos">Datos</div>
    </div>

    <!-- Main -->
    <div class="main">
        <!-- Dashboard Tab -->
        <div class="tab-content active" id="dashboard">
            <div class="grid-3">
                <div class="card metric-accent">
                    <div class="card-title">Total Registros</div>
                    <div class="card-big" id="totalRegistros">0</div>
                    <div class="card-sub">Datos minados</div>
                </div>
                <div class="card metric-green">
                    <div class="card-title">Fuentes</div>
                    <div class="card-big" id="numFuentes">0</div>
                    <div class="card-sub">Orígenes de datos</div>
                </div>
                <div class="card metric-orange">
                    <div class="card-title">Última Minería</div>
                    <div class="card-big" id="ultimaMinería">-</div>
                    <div class="card-sub">Fecha y hora</div>
                </div>
            </div>
            <div class="card">
                <div class="card-title">Distribución de Fuentes</div>
                <div class="chart-wrap">
                    <canvas id="fuentesChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Datos Tab -->
        <div class="tab-content" id="datos">
            <div class="card">
                <div class="card-title">Tabla de Datos</div>
                <table class="data-table" id="dataTable">
                    <thead>
                        <tr>
                            <th>Fuente</th>
                            <th>Contenido</th>
                            <th>Fecha</th>
                            <th>Detalles</th>
                        </tr>
                    </thead>
                    <tbody id="dataBody">
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <script>
        // Datos embebidos
        const data = {{data}};

        // Nav tabs
        document.querySelectorAll('.nav-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById(tab.dataset.tab).classList.add('active');
            });
        });

        // Chart
        let fuentesChart;
        function updateChart(fuentes) {
            const ctx = document.getElementById('fuentesChart').getContext('2d');
            const labels = Object.keys(fuentes);
            const dataChart = Object.values(fuentes);
            if (fuentesChart) fuentesChart.destroy();
            fuentesChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: labels,
                    datasets: [{
                        data: dataChart,
                        backgroundColor: [var(--accent), var(--green), var(--yellow), var(--muted)]
                    }]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { labels: { color: 'var(--text)' } }
                    }
                }
            });
        }

        // Load data
        function loadData() {
            // Update dashboard
            document.getElementById('totalRegistros').textContent = data.length;
            const fuentes = {};
            data.forEach(item => {
                const fuente = item.fuente || 'desconocida';
                fuentes[fuente] = (fuentes[fuente] || 0) + 1;
            });
            document.getElementById('numFuentes').textContent = Object.keys(fuentes).length;
            document.getElementById('ultimaMinería').textContent = data.length > 0 ? new Date(data[0].fecha).toLocaleString() : '-';
            updateChart(fuentes);

            // Update table
            const tbody = document.getElementById('dataBody');
            tbody.innerHTML = '';
            data.forEach(item => {
                const row = document.createElement('tr');
                const sourceCell = document.createElement('td');
                sourceCell.textContent = item.fuente || 'desconocida';
                sourceCell.className = `source-${item.fuente || 'desconocida'}`;
                row.appendChild(sourceCell);
                
                const contentCell = document.createElement('td');
                const content = item.contenido || JSON.stringify(item);
                contentCell.textContent = content.length > 100 ? content.substring(0, 100) + '...' : content;
                contentCell.title = content;
                row.appendChild(contentCell);
                
                const dateCell = document.createElement('td');
                dateCell.textContent = item.fecha ? new Date(item.fecha).toLocaleString() : 'N/A';
                row.appendChild(dateCell);
                
                const detailsCell = document.createElement('td');
                const details = Object.keys(item).filter(key => !['fuente', 'contenido', 'fecha'].includes(key));
                detailsCell.textContent = details.length > 0 ? details.map(key => `${key}: ${item[key]}`).join(', ') : '-';
                row.appendChild(detailsCell);
                
                tbody.appendChild(row);
            });
        }

        // Load on start
        window.onload = loadData;
    </script>
</body>
</html>"""
        
        try:
            with open('index.html', 'w', encoding='utf-8') as f:
                f.write(html_template.replace('{{data}}', json.dumps(self.data, ensure_ascii=False)))
            logger.info("✓ Index.html estático generado")
        except Exception as e:
            logger.error(f"Error generando index.html: {e}")
    
    def obtener_resumen(self):
        """Obtener resumen de los datos minados"""
        return {
            'total_registros': len(self.data),
            'fuentes': list(set(d.get('fuente', 'desconocida') for d in self.data)),
            'fecha_minado': datetime.now().isoformat()
        }


# Ejemplo de uso
if __name__ == '__main__':
    miner = DataMiner(output_dir='output')
    
    # Ejemplo 1: Minar desde una URL (ejemplo con Wikipedia)
    miner.minar_desde_url('https://es.wikipedia.org/wiki/Python', 'p')
    
    # Ejemplo 2: Minar desde una API pública
    miner.minar_desde_api('https://jsonplaceholder.typicode.com/posts', {'_limit': 5})
    
    # Ejemplo 3: Agregar datos manualmente
    miner.agregar_dato_manual({'nombre': 'Dato 1', 'valor': 100})
    miner.agregar_dato_manual({'nombre': 'Dato 2', 'valor': 200})
    miner.agregar_dato_manual({'nombre': 'Dato 3', 'valor': 300})
    
    # Guardar los datos
    miner.guardar_json()
    
    # Limpiar duplicados (opcional)
    miner.limpiar_duplicados()
    
    # Guardar datos
    miner.guardar_json('datos_ejemplo.json')
    
    # Mostrar resumen
    print("\n" + "="*50)
    print("RESUMEN DE MINERÍA")
    print("="*50)
    resumen = miner.obtener_resumen()
    for clave, valor in resumen.items():
        print(f"{clave}: {valor}")
