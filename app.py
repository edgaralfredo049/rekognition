#!/usr/bin/env python3
"""
Servidor Flask para el sistema de reconocimiento facial.
Interfaz web para subir imágenes, videos y ver resultados.
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os
import json
import boto3
from pathlib import Path
from dotenv import load_dotenv
import time
from datetime import timedelta

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max
app.config['UPLOAD_FOLDER_IMAGES'] = 'imagenes_personas'
app.config['UPLOAD_FOLDER_VIDEOS'] = 'videos'
app.config['RESULTS_FOLDER'] = 'resultados'

# Extensiones permitidas
ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg'}
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'mov', 'avi'}


def allowed_file(filename, file_type):
    """Verifica si el archivo tiene una extensión permitida."""
    if file_type == 'image':
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS
    elif file_type == 'video':
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_VIDEO_EXTENSIONS
    return False


class RekognitionService:
    """Servicio para interactuar con Amazon Rekognition."""

    def __init__(self):
        self.rekognition = boto3.client(
            'rekognition',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.s3 = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.collection_id = os.getenv('REKOGNITION_COLLECTION_ID', 'personas-collection')
        self.s3_bucket = os.getenv('AWS_S3_BUCKET')

    def create_collection_if_not_exists(self):
        """Crea la colección si no existe."""
        try:
            self.rekognition.create_collection(CollectionId=self.collection_id)
            return True, "Colección creada"
        except self.rekognition.exceptions.ResourceAlreadyExistsException:
            return True, "Colección ya existe"
        except Exception as e:
            return False, str(e)

    def index_face(self, image_path, person_name):
        """Indexa un rostro en la colección."""
        try:
            with open(image_path, 'rb') as image:
                response = self.rekognition.index_faces(
                    CollectionId=self.collection_id,
                    Image={'Bytes': image.read()},
                    ExternalImageId=person_name,
                    MaxFaces=1,
                    QualityFilter='AUTO',
                    DetectionAttributes=['DEFAULT']
                )

            if response['FaceRecords']:
                face_id = response['FaceRecords'][0]['Face']['FaceId']
                return True, face_id
            else:
                return False, "No se detectaron rostros"
        except Exception as e:
            return False, str(e)

    def upload_to_s3(self, file_path, s3_key):
        """Sube archivo a S3."""
        try:
            self.s3.upload_file(file_path, self.s3_bucket, s3_key)
            return True, s3_key
        except Exception as e:
            return False, str(e)

    def start_face_search(self, s3_key, threshold=80):
        """Inicia búsqueda de rostros en video."""
        try:
            response = self.rekognition.start_face_search(
                Video={
                    'S3Object': {
                        'Bucket': self.s3_bucket,
                        'Name': s3_key
                    }
                },
                CollectionId=self.collection_id,
                FaceMatchThreshold=threshold
            )
            return True, response['JobId']
        except Exception as e:
            return False, str(e)

    def get_face_search_results(self, job_id):
        """Obtiene resultados del análisis."""
        try:
            response = self.rekognition.get_face_search(JobId=job_id)
            status = response['JobStatus']

            if status == 'SUCCEEDED':
                # Obtener todos los resultados
                results = []
                next_token = None

                while True:
                    if next_token:
                        response = self.rekognition.get_face_search(
                            JobId=job_id,
                            NextToken=next_token
                        )
                    else:
                        response = self.rekognition.get_face_search(JobId=job_id)

                    if 'Persons' in response:
                        results.extend(response['Persons'])

                    next_token = response.get('NextToken')
                    if not next_token:
                        break

                return True, 'SUCCEEDED', results
            elif status == 'FAILED':
                return False, 'FAILED', response.get('StatusMessage', 'Error desconocido')
            else:
                return True, status, None

        except Exception as e:
            return False, 'ERROR', str(e)

    def process_results(self, results, agrupar_segundos=5):
        """Procesa y agrupa resultados."""
        detecciones_por_persona = {}

        for persona in results:
            if not persona.get('FaceMatches'):
                continue

            timestamp = persona['Timestamp']

            for match in persona['FaceMatches']:
                nombre = match['Face']['ExternalImageId']
                similitud = match['Similarity']

                if nombre not in detecciones_por_persona:
                    detecciones_por_persona[nombre] = []

                detecciones_por_persona[nombre].append({
                    'timestamp_ms': timestamp,
                    'timestamp': self.format_timestamp(timestamp),
                    'similitud': round(similitud, 2)
                })

        # Agrupar detecciones cercanas
        resultados_agrupados = {}

        for nombre, detecciones in detecciones_por_persona.items():
            detecciones.sort(key=lambda x: x['timestamp_ms'])

            grupos = []
            if detecciones:
                grupo_actual = [detecciones[0]]

                for i in range(1, len(detecciones)):
                    diff_ms = detecciones[i]['timestamp_ms'] - grupo_actual[-1]['timestamp_ms']

                    if diff_ms <= agrupar_segundos * 1000:
                        grupo_actual.append(detecciones[i])
                    else:
                        grupos.append(grupo_actual)
                        grupo_actual = [detecciones[i]]

                grupos.append(grupo_actual)

            intervalos = []
            for grupo in grupos:
                inicio = grupo[0]['timestamp']
                fin = grupo[-1]['timestamp']
                similitud_max = max(d['similitud'] for d in grupo)

                intervalos.append({
                    'inicio': inicio,
                    'fin': fin,
                    'apariciones': len(grupo),
                    'similitud_max': similitud_max
                })

            resultados_agrupados[nombre] = intervalos

        return resultados_agrupados

    def format_timestamp(self, milisegundos):
        """Convierte milisegundos a formato MM:SS."""
        segundos_totales = milisegundos / 1000
        td = timedelta(seconds=segundos_totales)
        horas = int(td.total_seconds() // 3600)
        minutos = int((td.total_seconds() % 3600) // 60)
        segundos = int(td.total_seconds() % 60)

        if horas > 0:
            return f"{horas:02d}:{minutos:02d}:{segundos:02d}"
        else:
            return f"{minutos:02d}:{segundos:02d}"


# Instancia del servicio
rekognition_service = RekognitionService()


@app.route('/')
def index():
    """Página principal."""
    return render_template('index.html')


@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    """Endpoint para subir imagen de persona."""
    if 'image' not in request.files:
        return jsonify({'success': False, 'error': 'No se envió ninguna imagen'}), 400

    file = request.files['image']
    person_name = request.form.get('person_name', '').strip()

    if file.filename == '':
        return jsonify({'success': False, 'error': 'No se seleccionó ningún archivo'}), 400

    if not person_name:
        # Usar nombre del archivo sin extensión
        person_name = Path(file.filename).stem

    if file and allowed_file(file.filename, 'image'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], filename)
        file.save(filepath)

        # Crear colección si no existe
        success, message = rekognition_service.create_collection_if_not_exists()
        if not success:
            return jsonify({'success': False, 'error': f'Error al crear colección: {message}'}), 500

        # Indexar rostro
        success, result = rekognition_service.index_face(filepath, person_name)
        if success:
            return jsonify({
                'success': True,
                'message': 'Imagen indexada correctamente',
                'person_name': person_name,
                'face_id': result,
                'filename': filename
            })
        else:
            return jsonify({'success': False, 'error': f'Error al indexar rostro: {result}'}), 500

    return jsonify({'success': False, 'error': 'Formato de imagen no válido'}), 400


@app.route('/api/upload-video', methods=['POST'])
def upload_video():
    """Endpoint para subir video."""
    if 'video' not in request.files:
        return jsonify({'success': False, 'error': 'No se envió ningún video'}), 400

    file = request.files['video']

    if file.filename == '':
        return jsonify({'success': False, 'error': 'No se seleccionó ningún archivo'}), 400

    if file and allowed_file(file.filename, 'video'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_VIDEOS'], filename)
        file.save(filepath)

        return jsonify({
            'success': True,
            'message': 'Video subido correctamente',
            'filename': filename,
            'filepath': filepath
        })

    return jsonify({'success': False, 'error': 'Formato de video no válido'}), 400


@app.route('/api/analyze', methods=['POST'])
def analyze_video():
    """Endpoint para analizar video."""
    data = request.json
    video_filename = data.get('video_filename')
    threshold = data.get('threshold', 80)

    if not video_filename:
        return jsonify({'success': False, 'error': 'No se especificó el video'}), 400

    video_path = os.path.join(app.config['UPLOAD_FOLDER_VIDEOS'], video_filename)

    if not os.path.exists(video_path):
        return jsonify({'success': False, 'error': 'El video no existe'}), 404

    # Subir a S3
    s3_key = f"videos/{video_filename}"
    success, result = rekognition_service.upload_to_s3(video_path, s3_key)

    if not success:
        return jsonify({'success': False, 'error': f'Error al subir a S3: {result}'}), 500

    # Iniciar análisis
    success, job_id = rekognition_service.start_face_search(s3_key, threshold)

    if not success:
        return jsonify({'success': False, 'error': f'Error al iniciar análisis: {job_id}'}), 500

    return jsonify({
        'success': True,
        'message': 'Análisis iniciado',
        'job_id': job_id
    })


@app.route('/api/status/<job_id>', methods=['GET'])
def check_status(job_id):
    """Endpoint para verificar estado del análisis."""
    success, status, results = rekognition_service.get_face_search_results(job_id)

    if not success:
        return jsonify({'success': False, 'error': results}), 500

    if status == 'SUCCEEDED':
        processed_results = rekognition_service.process_results(results)
        return jsonify({
            'success': True,
            'status': 'COMPLETED',
            'results': processed_results
        })
    elif status == 'FAILED':
        return jsonify({'success': False, 'error': 'El análisis falló'}), 500
    else:
        return jsonify({
            'success': True,
            'status': 'PROCESSING'
        })


@app.route('/videos/<filename>')
def serve_video(filename):
    """Sirve archivos de video."""
    return send_from_directory(app.config['UPLOAD_FOLDER_VIDEOS'], filename)


if __name__ == '__main__':
    # Crear carpetas si no existen
    os.makedirs(app.config['UPLOAD_FOLDER_IMAGES'], exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER_VIDEOS'], exist_ok=True)
    os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

    print("\n" + "=" * 70)
    print("   SERVIDOR WEB - RECONOCIMIENTO FACIAL")
    print("=" * 70)
    print("\n🌐 Abre tu navegador en: http://localhost:5001")
    print("\n⚠️  Presiona Ctrl+C para detener el servidor\n")

    app.run(debug=True, host='0.0.0.0', port=5001)
