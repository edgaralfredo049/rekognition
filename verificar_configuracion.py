#!/usr/bin/env python3
"""
Script para verificar que la configuración de AWS está correcta.
"""

import os
from dotenv import load_dotenv
import sys

def print_header(texto):
    print("\n" + "=" * 70)
    print(f"   {texto}")
    print("=" * 70 + "\n")

def verificar_env_file():
    """Verifica que el archivo .env existe."""
    if not os.path.exists('.env'):
        print("❌ El archivo .env no existe")
        print("\n1. Copia el archivo de ejemplo:")
        print("   cp .env.example .env")
        print("\n2. Edita .env con tus credenciales")
        return False

    print("✅ Archivo .env encontrado")
    return True

def verificar_variables():
    """Verifica que las variables están configuradas."""
    load_dotenv()

    variables = {
        'AWS_ACCESS_KEY_ID': os.getenv('AWS_ACCESS_KEY_ID'),
        'AWS_SECRET_ACCESS_KEY': os.getenv('AWS_SECRET_ACCESS_KEY'),
        'AWS_REGION': os.getenv('AWS_REGION'),
        'AWS_S3_BUCKET': os.getenv('AWS_S3_BUCKET'),
    }

    print("\n📋 Variables de entorno:")
    todas_configuradas = True

    for nombre, valor in variables.items():
        if not valor or valor.startswith('tu_') or 'EXAMPLE' in valor:
            print(f"   ❌ {nombre}: No configurada")
            todas_configuradas = False
        else:
            # Ocultar parte de las credenciales por seguridad
            if 'KEY' in nombre:
                valor_mostrar = valor[:8] + '...' + valor[-4:] if len(valor) > 12 else '***'
            else:
                valor_mostrar = valor
            print(f"   ✅ {nombre}: {valor_mostrar}")

    return todas_configuradas

def verificar_dependencias():
    """Verifica que boto3 está instalado."""
    try:
        import boto3
        print("✅ boto3 instalado correctamente")
        return True
    except ImportError:
        print("❌ boto3 no está instalado")
        print("\nInstala las dependencias:")
        print("   pip install -r requirements.txt")
        return False

def verificar_conexion_aws():
    """Verifica la conexión a AWS."""
    try:
        import boto3
        from botocore.exceptions import ClientError, NoCredentialsError

        load_dotenv()

        # Probar conexión con STS (servicio básico de AWS)
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()

        print("\n✅ Conexión a AWS exitosa")
        print(f"   Account ID: {identity['Account']}")
        print(f"   User ARN: {identity['Arn']}")
        return True

    except NoCredentialsError:
        print("\n❌ Credenciales no encontradas o inválidas")
        return False
    except ClientError as e:
        print(f"\n❌ Error al conectar con AWS: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

def verificar_s3():
    """Verifica el acceso al bucket de S3."""
    try:
        import boto3
        from botocore.exceptions import ClientError

        load_dotenv()
        bucket_name = os.getenv('AWS_S3_BUCKET')

        if not bucket_name or bucket_name.startswith('tu-'):
            print("\n⚠️  AWS_S3_BUCKET no está configurado correctamente")
            return False

        s3 = boto3.client('s3')

        # Intentar listar objetos del bucket
        s3.head_bucket(Bucket=bucket_name)

        print(f"\n✅ Bucket S3 accesible: {bucket_name}")
        return True

    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '404':
            print(f"\n❌ Bucket '{bucket_name}' no existe")
            print(f"\nCrea el bucket con:")
            print(f"   aws s3 mb s3://{bucket_name}")
        elif error_code == '403':
            print(f"\n❌ Sin permisos para acceder al bucket '{bucket_name}'")
        else:
            print(f"\n❌ Error al acceder a S3: {e}")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

def verificar_rekognition():
    """Verifica el acceso a Rekognition."""
    try:
        import boto3
        from botocore.exceptions import ClientError

        load_dotenv()

        rekognition = boto3.client('rekognition')

        # Intentar listar colecciones (operación básica)
        response = rekognition.list_collections()

        print(f"\n✅ Amazon Rekognition accesible")
        if response['CollectionIds']:
            print(f"   Colecciones existentes: {len(response['CollectionIds'])}")
        else:
            print("   No hay colecciones creadas aún")

        return True

    except ClientError as e:
        print(f"\n❌ Error al acceder a Rekognition: {e}")
        print("\nVerifica que tu usuario IAM tiene el permiso:")
        print("   AmazonRekognitionFullAccess")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

def mostrar_resumen(resultados):
    """Muestra un resumen de la verificación."""
    print_header("RESUMEN")

    todos_ok = all(resultados.values())

    if todos_ok:
        print("🎉 ¡TODO CONFIGURADO CORRECTAMENTE!")
        print("\nPuedes empezar a usar el sistema:")
        print("   python inicio_rapido.py")
    else:
        print("⚠️  Hay problemas con la configuración\n")
        print("Pasos pendientes:")
        if not resultados['env_file']:
            print("   1. Crear archivo .env")
        if not resultados['variables']:
            print("   2. Configurar credenciales en .env")
        if not resultados['dependencias']:
            print("   3. Instalar dependencias: pip install -r requirements.txt")
        if not resultados['aws']:
            print("   4. Verificar credenciales de AWS")
        if not resultados['s3']:
            print("   5. Crear/configurar bucket de S3")
        if not resultados['rekognition']:
            print("   6. Verificar permisos de Rekognition")

def main():
    print_header("VERIFICACIÓN DE CONFIGURACIÓN AWS")

    resultados = {
        'env_file': False,
        'variables': False,
        'dependencias': False,
        'aws': False,
        's3': False,
        'rekognition': False
    }

    # 1. Verificar archivo .env
    print("1. Verificando archivo .env...")
    resultados['env_file'] = verificar_env_file()

    if not resultados['env_file']:
        mostrar_resumen(resultados)
        return

    # 2. Verificar variables
    print("\n2. Verificando variables de entorno...")
    resultados['variables'] = verificar_variables()

    # 3. Verificar dependencias
    print("\n3. Verificando dependencias...")
    resultados['dependencias'] = verificar_dependencias()

    if not resultados['dependencias']:
        mostrar_resumen(resultados)
        return

    # 4. Verificar conexión AWS
    print("\n4. Verificando conexión a AWS...")
    resultados['aws'] = verificar_conexion_aws()

    if not resultados['aws']:
        mostrar_resumen(resultados)
        return

    # 5. Verificar S3
    print("\n5. Verificando acceso a S3...")
    resultados['s3'] = verificar_s3()

    # 6. Verificar Rekognition
    print("\n6. Verificando acceso a Rekognition...")
    resultados['rekognition'] = verificar_rekognition()

    # Resumen final
    mostrar_resumen(resultados)

if __name__ == '__main__':
    main()
