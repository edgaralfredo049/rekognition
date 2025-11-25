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
import re
from pathlib import Path
from dotenv import load_dotenv
import time
from datetime import timedelta, datetime

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max
app.config['UPLOAD_FOLDER_IMAGES'] = 'imagenes_personas'
app.config['UPLOAD_FOLDER_VIDEOS'] = 'videos'
app.config['RESULTS_FOLDER'] = 'resultados'
app.config['PROCESSING_LOG'] = 'processing_history.json'

# Diccionario para almacenar información temporal de los trabajos en proceso
processing_jobs = {}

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


def sanitize_person_name(name):
    """
    Sanitiza el nombre de la persona para cumplir con las restricciones de AWS Rekognition.
    ExternalImageId debe cumplir con: [a-zA-Z0-9_.\-:]+
    """
    # Reemplazar espacios con guiones bajos
    name = name.replace(' ', '_')
    # Remover caracteres no permitidos (mantener solo a-zA-Z0-9_.-:)
    name = re.sub(r'[^a-zA-Z0-9_.\-:]', '', name)
    # Si el nombre queda vacío, usar un default
    if not name:
        name = 'persona_sin_nombre'
    return name


def get_file_size_mb(filepath):
    """Obtiene el tamaño de un archivo en MB."""
    try:
        size_bytes = os.path.getsize(filepath)
        size_mb = size_bytes / (1024 * 1024)
        return round(size_mb, 2)
    except:
        return 0


def save_processing_to_log(video_filename, video_size_mb, image_info=None, results=None):
    """
    Guarda información del procesamiento en el archivo JSON de historial.

    Args:
        video_filename: Nombre del archivo de video
        video_size_mb: Tamaño del video en MB
        image_info: Información de las imágenes indexadas (opcional)
        results: Resultados del procesamiento (opcional)
    """
    log_file = app.config['PROCESSING_LOG']

    # Leer historial existente
    history = []
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                history = json.load(f)
        except:
            history = []

    # Crear nuevo registro
    record = {
        'fecha_hora': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'video': {
            'nombre': video_filename,
            'tamaño_mb': video_size_mb
        },
        'imagenes_referencia': image_info if image_info else [],
        'personas_detectadas': len(results) if results else 0,
        'resultados': results if results else {}
    }

    # Agregar al historial
    history.append(record)

    # Guardar en archivo
    try:
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error al guardar en log: {e}")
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

    def delete_collection(self):
        """Elimina la colección y todas las caras indexadas."""
        try:
            self.rekognition.delete_collection(CollectionId=self.collection_id)
            return True, "Colección eliminada"
        except self.rekognition.exceptions.ResourceNotFoundException:
            return True, "La colección no existe"
        except Exception as e:
            return False, str(e)

    def list_faces(self):
        """Lista todas las caras en la colección."""
        try:
            response = self.rekognition.list_faces(CollectionId=self.collection_id)
            return True, response.get('Faces', [])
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

    # Sanitizar el nombre para cumplir con restricciones de AWS Rekognition
    person_name = sanitize_person_name(person_name)

    if file and allowed_file(file.filename, 'image'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER_IMAGES'], filename)

        # Guardar archivo temporalmente
        file.save(filepath)

        try:
            # Crear colección si no existe
            success, message = rekognition_service.create_collection_if_not_exists()
            if not success:
                # Eliminar archivo si falla la creación de colección
                if os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({'success': False, 'error': f'Error al crear colección: {message}'}), 500

            # Indexar rostro
            success, result = rekognition_service.index_face(filepath, person_name)
            if success:
                # Imagen guardada e indexada correctamente
                return jsonify({
                    'success': True,
                    'message': 'Imagen indexada correctamente',
                    'person_name': person_name,
                    'face_id': result,
                    'filename': filename
                })
            else:
                # Eliminar archivo si falla la indexación
                if os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({'success': False, 'error': f'Error al indexar rostro: {result}'}), 500
        except Exception as e:
            # Eliminar archivo si hay algún error
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'success': False, 'error': f'Error inesperado: {str(e)}'}), 500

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

    # Obtener tamaño del video
    video_size_mb = get_file_size_mb(video_path)

    # Subir a S3
    s3_key = f"videos/{video_filename}"
    success, result = rekognition_service.upload_to_s3(video_path, s3_key)

    if not success:
        return jsonify({'success': False, 'error': f'Error al subir a S3: {result}'}), 500

    # Iniciar análisis
    success, job_id = rekognition_service.start_face_search(s3_key, threshold)

    if not success:
        return jsonify({'success': False, 'error': f'Error al iniciar análisis: {job_id}'}), 500

    # Guardar información del job en proceso
    processing_jobs[job_id] = {
        'video_filename': video_filename,
        'video_size_mb': video_size_mb,
        'start_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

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

        # Guardar procesamiento en log si tenemos la información del job
        if job_id in processing_jobs:
            job_info = processing_jobs[job_id]

            # Obtener información de imágenes indexadas en la carpeta
            image_info = []
            images_folder = app.config['UPLOAD_FOLDER_IMAGES']
            if os.path.exists(images_folder):
                for img_file in os.listdir(images_folder):
                    img_path = os.path.join(images_folder, img_file)
                    if os.path.isfile(img_path) and allowed_file(img_file, 'image'):
                        image_info.append({
                            'nombre': img_file,
                            'tamaño_mb': get_file_size_mb(img_path)
                        })

            # Guardar en log
            save_processing_to_log(
                video_filename=job_info['video_filename'],
                video_size_mb=job_info['video_size_mb'],
                image_info=image_info,
                results=processed_results
            )

            # Limpiar información temporal del job
            del processing_jobs[job_id]

        return jsonify({
            'success': True,
            'status': 'COMPLETED',
            'results': processed_results
        })
    elif status == 'FAILED':
        # Limpiar información temporal del job en caso de fallo
        if job_id in processing_jobs:
            del processing_jobs[job_id]
        return jsonify({'success': False, 'error': 'El análisis falló'}), 500
    else:
        return jsonify({
            'success': True,
            'status': 'PROCESSING'
        })


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Endpoint para obtener estadísticas desde el historial de procesamientos."""
    try:
        total_images_mb = 0
        total_videos_mb = 0
        processing_count = 0

        log_file = app.config['PROCESSING_LOG']
        if os.path.exists(log_file):
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if content:  # Solo procesar si hay contenido
                        history = json.loads(content)
                        processing_count = len(history)

                        # Sumar todos los videos procesados
                        for record in history:
                            if 'video' in record and 'tamaño_mb' in record['video']:
                                total_videos_mb += record['video']['tamaño_mb']

                            # Sumar todas las imágenes de referencia
                            if 'imagenes_referencia' in record:
                                for img in record['imagenes_referencia']:
                                    if 'tamaño_mb' in img:
                                        total_images_mb += img['tamaño_mb']
            except:
                pass

        return jsonify({
            'success': True,
            'stats': {
                'images': {
                    'total_mb': round(total_images_mb, 2),
                    'count': processing_count  # Número de procesamientos
                },
                'videos': {
                    'total_mb': round(total_videos_mb, 2),
                    'count': processing_count  # Número de procesamientos
                },
                'processings': {
                    'count': processing_count
                }
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/clear-collection', methods=['POST'])
def clear_collection():
    """Endpoint para eliminar la colección y todas las caras indexadas."""
    try:
        success, message = rekognition_service.delete_collection()
        if success:
            # Recrear la colección vacía
            rekognition_service.create_collection_if_not_exists()
            return jsonify({
                'success': True,
                'message': 'Colección limpiada correctamente'
            })
        else:
            return jsonify({'success': False, 'error': message}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/list-faces', methods=['GET'])
def list_faces():
    """Endpoint para listar todas las caras indexadas."""
    try:
        success, faces = rekognition_service.list_faces()
        if success:
            return jsonify({
                'success': True,
                'faces': faces,
                'count': len(faces)
            })
        else:
            return jsonify({'success': False, 'error': faces}), 500
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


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
