# Sistema de Reconocimiento Facial en Videos

Prototipo para detectar personas en videos usando Amazon Rekognition. El sistema indexa imágenes de personas conocidas y luego analiza videos para encontrar en qué momentos aparecen.

## Características

- Indexación de personas mediante imágenes de referencia
- Análisis automático de videos
- Detección de timestamps donde aparece cada persona
- Reporte en formato JSON
- Agrupación inteligente de detecciones cercanas en el tiempo

## Requisitos Previos

### 1. Cuenta de AWS
- Cuenta activa de AWS
- Credenciales de acceso (Access Key ID y Secret Access Key)
- Permisos para Amazon Rekognition y S3

### 2. Servicios AWS Necesarios
- **Amazon Rekognition**: Para reconocimiento facial
- **Amazon S3**: Para almacenar videos temporalmente durante el análisis

### 3. Python
- Python 3.7 o superior

## Instalación

### 1. Clonar o descargar el proyecto

```bash
cd recognition
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. Configurar credenciales de AWS

Copia el archivo de ejemplo y edita con tus credenciales:

```bash
cp .env.example .env
```

Edita el archivo `.env` con tus datos:

```
AWS_ACCESS_KEY_ID=tu_access_key_real
AWS_SECRET_ACCESS_KEY=tu_secret_key_real
AWS_REGION=us-east-1
AWS_S3_BUCKET=tu-bucket-nombre
REKOGNITION_COLLECTION_ID=personas-collection
```

### 4. Crear bucket de S3

Crea un bucket en S3 para almacenar los videos:

```bash
aws s3 mb s3://tu-bucket-nombre
```

## Uso

### Paso 1: Preparar Imágenes de Personas

Crea una carpeta con las imágenes de las personas que quieres reconocer:

```
imagenes_personas/
├── juan_perez.jpg
├── maria_garcia.jpg
└── carlos_lopez.jpg
```

**Importante**: El nombre del archivo (sin extensión) será el identificador de la persona.

### Paso 2: Indexar Personas

Indexa las imágenes en Amazon Rekognition:

```bash
# Crear colección
python indexar_personas.py crear

# Indexar todas las imágenes de un directorio
python indexar_personas.py indexar ./imagenes_personas

# Ver personas indexadas
python indexar_personas.py listar
```

### Paso 3: Analizar Video

Analiza un video para buscar las personas indexadas:

```bash
python analizar_video.py video.mp4
```

Con umbral de similitud personalizado (0-100, default: 80):

```bash
python analizar_video.py video.mp4 85
```

### Paso 4: Ver Resultados

Los resultados se muestran en consola y se guardan en un archivo JSON:

**Consola:**
```
====================================================
   RESULTADOS DEL ANÁLISIS
====================================================

👤 JUAN PEREZ
   Detectado en 2 segmento(s):

   1. 00:15 - 00:23
      Similitud: 98.5%
      Apariciones: 8

   2. 01:45 - 01:52
      Similitud: 95.2%
      Apariciones: 6

👤 MARIA GARCIA
   Detectado en 1 segmento(s):

   1. 00:45 - 01:10
      Similitud: 96.8%
      Apariciones: 15
```

**JSON (resultados_video.json):**
```json
{
  "juan_perez": [
    {
      "inicio": "00:15",
      "fin": "00:23",
      "apariciones": 8,
      "similitud_max": 98.5
    },
    {
      "inicio": "01:45",
      "fin": "01:52",
      "apariciones": 6,
      "similitud_max": 95.2
    }
  ],
  "maria_garcia": [
    {
      "inicio": "00:45",
      "fin": "01:10",
      "apariciones": 15,
      "similitud_max": 96.8
    }
  ]
}
```

## Comandos Adicionales

### Gestión de Colecciones

```bash
# Listar todas las colecciones disponibles
python indexar_personas.py colecciones

# Listar rostros en la colección actual
python indexar_personas.py listar

# Eliminar colección completa
python indexar_personas.py eliminar
```

## Estructura del Proyecto

```
recognition/
├── indexar_personas.py    # Script para indexar imágenes
├── analizar_video.py      # Script para analizar videos
├── requirements.txt       # Dependencias
├── .env                   # Configuración (no incluir en git)
├── .env.example          # Ejemplo de configuración
├── .gitignore            # Archivos a ignorar
└── README.md             # Esta documentación
```

## Cómo Funciona

1. **Indexación**: Las imágenes de personas se procesan con Rekognition y se almacenan en una "colección" (base de datos de rostros)

2. **Análisis**: El video se sube temporalmente a S3, Rekognition lo analiza frame por frame buscando rostros

3. **Matching**: Los rostros detectados se comparan con los de la colección

4. **Agrupación**: Las detecciones cercanas en el tiempo (menos de 5 segundos) se agrupan en un solo segmento

5. **Reporte**: Se genera un reporte con los timestamps donde aparece cada persona

## Parámetros Ajustables

### Umbral de Similitud (threshold)
- Rango: 0-100
- Default: 80
- Más alto = más estricto (menos falsos positivos, pero puede perder detecciones)
- Más bajo = más permisivo (más detecciones, pero más falsos positivos)

### Agrupación de Detecciones
En `analizar_video.py`, línea 143, puedes ajustar el parámetro `agrupar_segundos`:
```python
resultados_agrupados = self.procesar_resultados(resultados, agrupar_segundos=5)
```

## Costos de AWS

Amazon Rekognition cobra por:
- **Indexación de rostros**: ~$0.001 por imagen
- **Análisis de video**: ~$0.10 por minuto de video
- **S3**: Almacenamiento y transferencia (mínimo)

Para un prototipo con 10 personas y videos de 5 minutos: ~$0.50 por análisis.

## Limitaciones

- Videos deben estar en S3 para análisis con Rekognition
- Formatos soportados: MP4, MOV, AVI (H.264)
- Tamaño máximo de video: 10GB
- Duración máxima: Sin límite técnico, pero afecta costo
- Mejor detección con rostros frontales y buena iluminación

## Solución de Problemas

### "ResourceNotFoundException: Collection not found"
```bash
python indexar_personas.py crear
```

### "No se detectaron rostros en la imagen"
- Verifica que la imagen tenga un rostro visible y frontal
- Mejora la calidad/iluminación de la imagen
- Usa formato JPG o PNG

### "AccessDenied en S3"
- Verifica que el bucket exista
- Verifica permisos de tu usuario AWS para S3
- Confirma que el nombre del bucket esté correcto en `.env`

### Video no se analiza
- Verifica formato del video (MP4 recomendado)
- Confirma que el video esté subido correctamente a S3
- Revisa los logs de CloudWatch para errores de Rekognition

## Mejoras Futuras

- [ ] Procesamiento local sin S3 para videos cortos
- [ ] Interfaz web con Flask/FastAPI
- [ ] Exportar video con marcadores visuales
- [ ] Soporte para múltiples videos en batch
- [ ] Dashboard con estadísticas
- [ ] Detección de emociones y atributos
- [ ] Exportar a Excel/CSV además de JSON

## Licencia

MIT

## Soporte

Para reportar problemas o sugerencias, contacta al equipo de desarrollo.
# rekognition
