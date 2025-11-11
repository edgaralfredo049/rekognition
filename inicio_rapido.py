#!/usr/bin/env python3
"""
Script de inicio rápido para el sistema de reconocimiento facial.
Guía paso a paso para nuevos usuarios.
"""

import os
import sys
from pathlib import Path

def mostrar_banner():
    print("\n" + "=" * 70)
    print("   SISTEMA DE RECONOCIMIENTO FACIAL EN VIDEOS")
    print("   Powered by Amazon Rekognition")
    print("=" * 70 + "\n")

def verificar_env():
    """Verifica si el archivo .env está configurado."""
    env_file = Path('.env')

    if not env_file.exists():
        print("⚠️  CONFIGURACIÓN REQUERIDA")
        print("\n1. Copia el archivo de ejemplo:")
        print("   cp .env.example .env")
        print("\n2. Edita el archivo .env con tus credenciales de AWS:")
        print("   - AWS_ACCESS_KEY_ID")
        print("   - AWS_SECRET_ACCESS_KEY")
        print("   - AWS_S3_BUCKET")
        print("   - AWS_REGION")
        print("\n3. Vuelve a ejecutar este script")
        return False

    # Verificar que las variables estén configuradas
    from dotenv import load_dotenv
    load_dotenv()

    variables_requeridas = [
        'AWS_ACCESS_KEY_ID',
        'AWS_SECRET_ACCESS_KEY',
        'AWS_S3_BUCKET'
    ]

    variables_faltantes = []
    for var in variables_requeridas:
        valor = os.getenv(var)
        if not valor or valor.startswith('tu_'):
            variables_faltantes.append(var)

    if variables_faltantes:
        print("⚠️  CONFIGURACIÓN INCOMPLETA")
        print("\nLas siguientes variables necesitan configurarse en .env:")
        for var in variables_faltantes:
            print(f"   - {var}")
        return False

    return True

def verificar_directorio_imagenes():
    """Verifica si hay imágenes para indexar."""
    dir_imagenes = Path('imagenes_personas')

    if not dir_imagenes.exists():
        os.makedirs(dir_imagenes)
        print("📁 Creado directorio: imagenes_personas/")

    extensiones_validas = {'.jpg', '.jpeg', '.png'}
    imagenes = [f for f in dir_imagenes.iterdir()
               if f.is_file() and f.suffix.lower() in extensiones_validas]

    if not imagenes:
        print("\n⚠️  NO HAY IMÁGENES PARA INDEXAR")
        print("\n1. Coloca imágenes de personas en el directorio 'imagenes_personas/'")
        print("   Ejemplo:")
        print("   imagenes_personas/")
        print("   ├── juan_perez.jpg")
        print("   ├── maria_garcia.jpg")
        print("   └── carlos_lopez.jpg")
        print("\n2. El nombre del archivo será el identificador de la persona")
        print("\n3. Vuelve a ejecutar este script")
        return False, []

    return True, imagenes

def mostrar_menu_principal():
    """Muestra el menú principal."""
    print("\n" + "-" * 70)
    print("MENÚ PRINCIPAL")
    print("-" * 70)
    print("\n1. Configurar e indexar personas (primer uso)")
    print("2. Analizar un video")
    print("3. Listar personas indexadas")
    print("4. Agregar más personas")
    print("5. Eliminar colección y empezar de nuevo")
    print("6. Salir")
    print("\n" + "-" * 70)

    opcion = input("\nSelecciona una opción (1-6): ").strip()
    return opcion

def indexar_personas():
    """Flujo para indexar personas."""
    print("\n" + "=" * 70)
    print("INDEXAR PERSONAS")
    print("=" * 70)

    tiene_imagenes, imagenes = verificar_directorio_imagenes()
    if not tiene_imagenes:
        return

    print(f"\n✓ Encontradas {len(imagenes)} imágenes:")
    for img in imagenes[:10]:  # Mostrar máximo 10
        print(f"   - {img.name}")
    if len(imagenes) > 10:
        print(f"   ... y {len(imagenes) - 10} más")

    respuesta = input("\n¿Deseas indexar estas imágenes? (s/n): ").strip().lower()

    if respuesta == 's':
        print("\n📊 Iniciando indexación...\n")
        os.system("python indexar_personas.py indexar imagenes_personas")
    else:
        print("Operación cancelada")

def analizar_video_menu():
    """Flujo para analizar video."""
    print("\n" + "=" * 70)
    print("ANALIZAR VIDEO")
    print("=" * 70)

    ruta_video = input("\nRuta del video (ej: videos/mi_video.mp4): ").strip()

    if not Path(ruta_video).exists():
        print(f"\n✗ El archivo '{ruta_video}' no existe")
        return

    threshold = input("\nUmbral de similitud [80]: ").strip()
    threshold = threshold if threshold else "80"

    print("\n📊 Iniciando análisis...\n")
    os.system(f"python analizar_video.py {ruta_video} {threshold}")

def listar_personas():
    """Lista personas indexadas."""
    print("\n" + "=" * 70)
    print("PERSONAS INDEXADAS")
    print("=" * 70 + "\n")
    os.system("python indexar_personas.py listar")

def agregar_personas():
    """Agrega más personas a la colección."""
    print("\n" + "=" * 70)
    print("AGREGAR PERSONAS")
    print("=" * 70)

    directorio = input("\nDirectorio con nuevas imágenes [imagenes_personas]: ").strip()
    directorio = directorio if directorio else "imagenes_personas"

    if not Path(directorio).exists():
        print(f"\n✗ El directorio '{directorio}' no existe")
        return

    print("\n📊 Indexando nuevas personas...\n")
    os.system(f"python indexar_personas.py indexar {directorio}")

def eliminar_coleccion():
    """Elimina la colección completa."""
    print("\n" + "=" * 70)
    print("ELIMINAR COLECCIÓN")
    print("=" * 70)
    print("\n⚠️  ADVERTENCIA: Esto eliminará todas las personas indexadas")
    os.system("python indexar_personas.py eliminar")

def main():
    """Función principal."""
    mostrar_banner()

    # Verificar configuración
    if not verificar_env():
        sys.exit(1)

    print("✓ Configuración de AWS correcta\n")

    # Verificar dependencias
    try:
        import boto3
        from dotenv import load_dotenv
    except ImportError as e:
        print("✗ Error: Faltan dependencias")
        print("\nInstala las dependencias con:")
        print("   pip install -r requirements.txt")
        sys.exit(1)

    print("✓ Dependencias instaladas\n")

    # Menú interactivo
    while True:
        try:
            opcion = mostrar_menu_principal()

            if opcion == '1':
                indexar_personas()
            elif opcion == '2':
                analizar_video_menu()
            elif opcion == '3':
                listar_personas()
            elif opcion == '4':
                agregar_personas()
            elif opcion == '5':
                eliminar_coleccion()
            elif opcion == '6':
                print("\n👋 ¡Hasta luego!\n")
                break
            else:
                print("\n✗ Opción inválida. Selecciona 1-6")

            input("\nPresiona Enter para continuar...")

        except KeyboardInterrupt:
            print("\n\n👋 ¡Hasta luego!\n")
            break
        except Exception as e:
            print(f"\n✗ Error: {e}")
            input("\nPresiona Enter para continuar...")

if __name__ == '__main__':
    main()
