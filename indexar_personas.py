#!/usr/bin/env python3
"""
Script para indexar imágenes de personas en Amazon Rekognition.
Las imágenes se almacenan en una colección para su posterior búsqueda en videos.
"""

import boto3
import os
from pathlib import Path
from dotenv import load_dotenv
import sys

# Cargar variables de entorno
load_dotenv()

class RekognitionIndexer:
    def __init__(self):
        self.rekognition = boto3.client(
            'rekognition',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.collection_id = os.getenv('REKOGNITION_COLLECTION_ID', 'personas-collection')

    def crear_coleccion(self):
        """Crea una colección en Rekognition si no existe."""
        try:
            response = self.rekognition.create_collection(CollectionId=self.collection_id)
            print(f"✓ Colección '{self.collection_id}' creada exitosamente")
            print(f"  ARN: {response['CollectionArn']}")
            return True
        except self.rekognition.exceptions.ResourceAlreadyExistsException:
            print(f"ℹ La colección '{self.collection_id}' ya existe")
            return True
        except Exception as e:
            print(f"✗ Error al crear colección: {e}")
            return False

    def listar_colecciones(self):
        """Lista todas las colecciones disponibles."""
        try:
            response = self.rekognition.list_collections()
            return response['CollectionIds']
        except Exception as e:
            print(f"✗ Error al listar colecciones: {e}")
            return []

    def indexar_imagen(self, ruta_imagen, nombre_persona):
        """
        Indexa una imagen de una persona en la colección.

        Args:
            ruta_imagen: Ruta al archivo de imagen
            nombre_persona: Nombre identificador de la persona
        """
        try:
            with open(ruta_imagen, 'rb') as imagen:
                response = self.rekognition.index_faces(
                    CollectionId=self.collection_id,
                    Image={'Bytes': imagen.read()},
                    ExternalImageId=nombre_persona,
                    MaxFaces=1,
                    QualityFilter='AUTO',
                    DetectionAttributes=['DEFAULT']
                )

            if response['FaceRecords']:
                face_id = response['FaceRecords'][0]['Face']['FaceId']
                print(f"✓ Imagen indexada: {nombre_persona}")
                print(f"  Face ID: {face_id}")
                print(f"  Archivo: {ruta_imagen}")
                return face_id
            else:
                print(f"⚠ No se detectaron rostros en: {ruta_imagen}")
                return None

        except Exception as e:
            print(f"✗ Error al indexar {ruta_imagen}: {e}")
            return None

    def indexar_directorio(self, directorio_imagenes):
        """
        Indexa todas las imágenes de un directorio.
        El nombre del archivo (sin extensión) se usa como nombre de la persona.

        Args:
            directorio_imagenes: Ruta al directorio con imágenes
        """
        directorio = Path(directorio_imagenes)
        if not directorio.exists():
            print(f"✗ El directorio {directorio_imagenes} no existe")
            return

        extensiones_validas = {'.jpg', '.jpeg', '.png'}
        imagenes = [f for f in directorio.iterdir()
                   if f.is_file() and f.suffix.lower() in extensiones_validas]

        if not imagenes:
            print(f"⚠ No se encontraron imágenes en {directorio_imagenes}")
            return

        print(f"\n📁 Indexando {len(imagenes)} imágenes desde {directorio_imagenes}\n")

        indexadas = 0
        for imagen in imagenes:
            nombre_persona = imagen.stem  # Nombre del archivo sin extensión
            face_id = self.indexar_imagen(str(imagen), nombre_persona)
            if face_id:
                indexadas += 1
            print()

        print(f"\n✓ Proceso completado: {indexadas}/{len(imagenes)} imágenes indexadas correctamente")

    def listar_rostros(self):
        """Lista todos los rostros indexados en la colección."""
        try:
            response = self.rekognition.list_faces(
                CollectionId=self.collection_id,
                MaxResults=100
            )

            if response['Faces']:
                print(f"\n👥 Rostros en la colección '{self.collection_id}':\n")
                for i, face in enumerate(response['Faces'], 1):
                    print(f"{i}. {face['ExternalImageId']}")
                    print(f"   Face ID: {face['FaceId']}")
                print(f"\nTotal: {len(response['Faces'])} rostros")
            else:
                print(f"ℹ No hay rostros indexados en '{self.collection_id}'")

        except self.rekognition.exceptions.ResourceNotFoundException:
            print(f"✗ La colección '{self.collection_id}' no existe")
        except Exception as e:
            print(f"✗ Error al listar rostros: {e}")

    def eliminar_coleccion(self):
        """Elimina la colección completa."""
        try:
            respuesta = input(f"⚠ ¿Estás seguro de eliminar la colección '{self.collection_id}'? (s/n): ")
            if respuesta.lower() == 's':
                self.rekognition.delete_collection(CollectionId=self.collection_id)
                print(f"✓ Colección '{self.collection_id}' eliminada")
        except Exception as e:
            print(f"✗ Error al eliminar colección: {e}")


def main():
    print("=" * 60)
    print("   INDEXADOR DE PERSONAS - AMAZON REKOGNITION")
    print("=" * 60)

    indexer = RekognitionIndexer()

    if len(sys.argv) < 2:
        print("\nUso:")
        print(f"  python {sys.argv[0]} crear              - Crear colección")
        print(f"  python {sys.argv[0]} indexar <dir>      - Indexar imágenes de un directorio")
        print(f"  python {sys.argv[0]} listar             - Listar rostros indexados")
        print(f"  python {sys.argv[0]} eliminar           - Eliminar colección")
        print(f"  python {sys.argv[0]} colecciones        - Listar todas las colecciones")
        print("\nEjemplo:")
        print(f"  python {sys.argv[0]} indexar ./imagenes_personas")
        return

    comando = sys.argv[1].lower()

    if comando == 'crear':
        indexer.crear_coleccion()

    elif comando == 'indexar':
        if len(sys.argv) < 3:
            print("✗ Debes especificar el directorio con las imágenes")
            print(f"   Uso: python {sys.argv[0]} indexar <directorio>")
            return

        # Crear colección si no existe
        indexer.crear_coleccion()
        # Indexar imágenes
        indexer.indexar_directorio(sys.argv[2])

    elif comando == 'listar':
        indexer.listar_rostros()

    elif comando == 'eliminar':
        indexer.eliminar_coleccion()

    elif comando == 'colecciones':
        colecciones = indexer.listar_colecciones()
        print(f"\n📚 Colecciones disponibles: {len(colecciones)}")
        for col in colecciones:
            print(f"  - {col}")

    else:
        print(f"✗ Comando desconocido: {comando}")


if __name__ == '__main__':
    main()
