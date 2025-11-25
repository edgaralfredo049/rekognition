#!/usr/bin/env python3
"""
Script de prueba para verificar la subida de imágenes
"""
import os
from pathlib import Path

# Verificar configuración
print("=== DIAGNÓSTICO DE CONFIGURACIÓN ===\n")

# Verificar carpetas
images_folder = 'imagenes_personas'
print(f"1. Carpeta de imágenes: {images_folder}")
print(f"   - Existe: {os.path.exists(images_folder)}")
print(f"   - Permisos: {oct(os.stat(images_folder).st_mode)[-3:] if os.path.exists(images_folder) else 'N/A'}")
print(f"   - Archivos: {len([f for f in os.listdir(images_folder) if f.endswith(('.jpg', '.jpeg', '.png'))]) if os.path.exists(images_folder) else 0}")

# Verificar variables de entorno
from dotenv import load_dotenv
load_dotenv()

print("\n2. Variables de entorno AWS:")
aws_key = os.getenv('AWS_ACCESS_KEY_ID')
aws_secret = os.getenv('AWS_SECRET_ACCESS_KEY')
aws_region = os.getenv('AWS_REGION')
collection_id = os.getenv('REKOGNITION_COLLECTION_ID')

print(f"   - AWS_ACCESS_KEY_ID: {'✓ Configurado' if aws_key else '✗ No configurado'}")
print(f"   - AWS_SECRET_ACCESS_KEY: {'✓ Configurado' if aws_secret else '✗ No configurado'}")
print(f"   - AWS_REGION: {aws_region or '✗ No configurado'}")
print(f"   - REKOGNITION_COLLECTION_ID: {collection_id or 'personas-collection (default)'}")

# Verificar conexión con AWS
print("\n3. Conexión con AWS Rekognition:")
try:
    import boto3
    rekognition = boto3.client(
        'rekognition',
        aws_access_key_id=aws_key,
        aws_secret_access_key=aws_secret,
        region_name=aws_region or 'us-east-1'
    )

    # Intentar listar colecciones
    response = rekognition.list_collections()
    print(f"   - Conexión: ✓ Exitosa")
    print(f"   - Colecciones disponibles: {response.get('CollectionIds', [])}")

except Exception as e:
    print(f"   - Conexión: ✗ Error - {str(e)}")

print("\n=== FIN DEL DIAGNÓSTICO ===")
