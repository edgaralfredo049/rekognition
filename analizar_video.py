#!/usr/bin/env python3
"""
Script para analizar un video y buscar personas indexadas usando Amazon Rekognition.
Retorna los timestamps donde aparece cada persona.
"""

import boto3
import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
import sys
from datetime import timedelta

# Cargar variables de entorno
load_dotenv()

class VideoAnalyzer:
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
        self.s3_bucket = os.getenv('AWS_S3_BUCKET', None)

    def formatear_timestamp(self, milisegundos):
        """Convierte milisegundos a formato MM:SS o HH:MM:SS."""
        segundos_totales = milisegundos / 1000
        td = timedelta(seconds=segundos_totales)
        horas = int(td.total_seconds() // 3600)
        minutos = int((td.total_seconds() % 3600) // 60)
        segundos = int(td.total_seconds() % 60)

        if horas > 0:
            return f"{horas:02d}:{minutos:02d}:{segundos:02d}"
        else:
            return f"{minutos:02d}:{segundos:02d}"

    def subir_video_a_s3(self, ruta_video):
        """Sube el video a S3 para procesamiento."""
        if not self.s3_bucket:
            print("✗ No se especificó AWS_S3_BUCKET en el archivo .env")
            return None

        nombre_archivo = Path(ruta_video).name
        s3_key = f"videos/{nombre_archivo}"

        try:
            print(f"📤 Subiendo video a S3...")
            self.s3.upload_file(
                ruta_video,
                self.s3_bucket,
                s3_key,
                Callback=self._progreso_subida
            )
            print(f"\n✓ Video subido: s3://{self.s3_bucket}/{s3_key}")
            return s3_key
        except Exception as e:
            print(f"✗ Error al subir video: {e}")
            return None

    def _progreso_subida(self, bytes_transferidos):
        """Callback para mostrar progreso de subida."""
        print(".", end="", flush=True)

    def iniciar_busqueda_rostros(self, s3_key, threshold=80):
        """
        Inicia la búsqueda asíncrona de rostros en el video.

        Args:
            s3_key: Clave del video en S3
            threshold: Umbral de similitud (0-100)
        """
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

            job_id = response['JobId']
            print(f"✓ Análisis iniciado (Job ID: {job_id})")
            return job_id

        except Exception as e:
            print(f"✗ Error al iniciar búsqueda: {e}")
            return None

    def esperar_analisis(self, job_id):
        """Espera a que el análisis del video termine."""
        print("⏳ Analizando video", end="", flush=True)

        while True:
            response = self.rekognition.get_face_search(JobId=job_id)
            status = response['JobStatus']

            if status == 'SUCCEEDED':
                print(" ✓")
                return response
            elif status == 'FAILED':
                print(" ✗")
                print(f"Error: {response.get('StatusMessage', 'Desconocido')}")
                return None

            print(".", end="", flush=True)
            time.sleep(5)

    def obtener_resultados_completos(self, job_id):
        """Obtiene todos los resultados del análisis (maneja paginación)."""
        resultados = []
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
                resultados.extend(response['Persons'])

            next_token = response.get('NextToken')
            if not next_token:
                break

        return resultados

    def procesar_resultados(self, resultados, agrupar_segundos=5):
        """
        Procesa los resultados y agrupa detecciones cercanas en el tiempo.

        Args:
            resultados: Lista de detecciones del análisis
            agrupar_segundos: Segundos para agrupar detecciones consecutivas
        """
        # Organizar por persona
        detecciones_por_persona = {}

        for persona in resultados:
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
                    'timestamp': self.formatear_timestamp(timestamp),
                    'similitud': round(similitud, 2)
                })

        # Agrupar detecciones cercanas
        resultados_agrupados = {}

        for nombre, detecciones in detecciones_por_persona.items():
            # Ordenar por timestamp
            detecciones.sort(key=lambda x: x['timestamp_ms'])

            grupos = []
            grupo_actual = [detecciones[0]]

            for i in range(1, len(detecciones)):
                diff_ms = detecciones[i]['timestamp_ms'] - grupo_actual[-1]['timestamp_ms']

                if diff_ms <= agrupar_segundos * 1000:
                    # Agregar a grupo actual
                    grupo_actual.append(detecciones[i])
                else:
                    # Iniciar nuevo grupo
                    grupos.append(grupo_actual)
                    grupo_actual = [detecciones[i]]

            # Agregar último grupo
            grupos.append(grupo_actual)

            # Crear intervalos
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

    def generar_reporte(self, resultados, archivo_salida='resultados.json'):
        """Genera un reporte en JSON con los resultados."""
        try:
            with open(archivo_salida, 'w', encoding='utf-8') as f:
                json.dump(resultados, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Reporte guardado en: {archivo_salida}")
        except Exception as e:
            print(f"✗ Error al guardar reporte: {e}")

    def mostrar_resultados(self, resultados):
        """Muestra los resultados en consola de forma legible."""
        print("\n" + "=" * 60)
        print("   RESULTADOS DEL ANÁLISIS")
        print("=" * 60 + "\n")

        if not resultados:
            print("ℹ No se detectaron personas conocidas en el video")
            return

        for nombre, intervalos in sorted(resultados.items()):
            print(f"👤 {nombre.upper()}")
            print(f"   Detectado en {len(intervalos)} segmento(s):\n")

            for i, intervalo in enumerate(intervalos, 1):
                if intervalo['inicio'] == intervalo['fin']:
                    print(f"   {i}. {intervalo['inicio']}")
                else:
                    print(f"   {i}. {intervalo['inicio']} - {intervalo['fin']}")
                print(f"      Similitud: {intervalo['similitud_max']}%")
                print(f"      Apariciones: {intervalo['apariciones']}")
            print()

    def analizar_video(self, ruta_video, threshold=80, guardar_json=True):
        """
        Analiza un video completo buscando personas indexadas.

        Args:
            ruta_video: Ruta al archivo de video
            threshold: Umbral de similitud (0-100)
            guardar_json: Si se debe guardar el reporte en JSON
        """
        # Verificar que el video existe
        if not Path(ruta_video).exists():
            print(f"✗ El archivo {ruta_video} no existe")
            return

        print("\n" + "=" * 60)
        print("   ANÁLISIS DE VIDEO - AMAZON REKOGNITION")
        print("=" * 60 + "\n")

        # Subir video a S3
        s3_key = self.subir_video_a_s3(ruta_video)
        if not s3_key:
            return

        # Iniciar búsqueda
        job_id = self.iniciar_busqueda_rostros(s3_key, threshold)
        if not job_id:
            return

        # Esperar resultados
        response = self.esperar_analisis(job_id)
        if not response:
            return

        # Obtener todos los resultados
        print("📊 Obteniendo resultados completos...")
        resultados = self.obtener_resultados_completos(job_id)
        print(f"✓ {len(resultados)} detecciones procesadas")

        # Procesar y agrupar resultados
        resultados_agrupados = self.procesar_resultados(resultados)

        # Mostrar resultados
        self.mostrar_resultados(resultados_agrupados)

        # Guardar reporte
        if guardar_json:
            nombre_video = Path(ruta_video).stem
            archivo_salida = f"resultados_{nombre_video}.json"
            self.generar_reporte(resultados_agrupados, archivo_salida)


def main():
    if len(sys.argv) < 2:
        print("Uso:")
        print(f"  python {sys.argv[0]} <ruta_video> [threshold]")
        print("\nArgumentos:")
        print("  ruta_video  - Ruta al archivo de video a analizar")
        print("  threshold   - Umbral de similitud 0-100 (default: 80)")
        print("\nEjemplo:")
        print(f"  python {sys.argv[0]} video.mp4 85")
        return

    ruta_video = sys.argv[1]
    threshold = int(sys.argv[2]) if len(sys.argv) > 2 else 80

    analyzer = VideoAnalyzer()
    analyzer.analizar_video(ruta_video, threshold)


if __name__ == '__main__':
    main()
