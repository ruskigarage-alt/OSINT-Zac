from flask import Flask, render_template_string, jsonify, send_from_directory
import subprocess
import sys
import os

app = Flask(__name__)

# Importar el módulo data_miner
sys.path.append(os.path.dirname(__file__))
from data_miner import DataMiner

@app.route('/')
def index():
    # Leer el index.html y servirlo
    with open('index.html', 'r', encoding='utf-8') as f:
        html_content = f.read()
    return render_template_string(html_content)

@app.route('/output/<path:filename>')
def output_file(filename):
    if filename.endswith('.json'):
        return send_from_directory('output', filename, mimetype='application/json')
    return send_from_directory('output', filename)

@app.route('/minar', methods=['POST'])
def minar_datos():
    try:
        # Crear instancia de DataMiner
        miner = DataMiner(output_dir='output')
        
        # Ejecutar los ejemplos
        print("Minando desde Wikipedia...")
        miner.minar_desde_url('https://es.wikipedia.org/wiki/Python', 'p')
        
        print("Minando desde API...")
        miner.minar_desde_api('https://jsonplaceholder.typicode.com/posts', {'_limit': 5})
        
        # Agregar datos manuales
        miner.agregar_dato_manual({'nombre': 'Dato 1', 'valor': 100})
        miner.agregar_dato_manual({'nombre': 'Dato 2', 'valor': 200})
        miner.agregar_dato_manual({'nombre': 'Dato 3', 'valor': 300})
        
        # Limpiar duplicados
        miner.limpiar_duplicados()
        
        # Guardar
        miner.guardar_json()
        miner.guardar_json('datos_ejemplo.json')
        
        return jsonify({'status': 'success', 'message': 'Datos minados exitosamente'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)