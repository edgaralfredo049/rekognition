# 🌐 Aplicación Web de Reconocimiento Facial

Interfaz web intuitiva para el sistema de reconocimiento facial en videos.

## 🚀 Inicio Rápido

### 1. Asegúrate de tener AWS configurado

```bash
# Verifica que todo esté configurado
python3 verificar_configuracion.py
```

### 2. Inicia el servidor web

```bash
python3 app.py
```

### 3. Abre tu navegador

```
http://localhost:5001
```

## 📱 Cómo Usar la Aplicación Web

### Paso 1: Subir Imagen de Persona

1. Click en el área de subida de imagen
2. Selecciona una foto de la persona (JPG, JPEG o PNG)
3. (Opcional) Escribe el nombre de la persona
4. Click en "Indexar Persona"
5. Espera la confirmación ✓

### Paso 2: Subir Video

1. Click en el área de subida de video
2. Selecciona el video (MP4, MOV o AVI - máx 500MB)
3. Click en "Subir Video"
4. El video se visualizará en el reproductor
5. Espera la confirmación ✓

### Paso 3: Analizar

1. Ajusta el umbral de similitud (80% recomendado)
2. Click en "Iniciar Análisis"
3. Espera mientras se procesa (puede tomar varios minutos)
4. Verás una barra de progreso animada

### Paso 4: Ver Resultados

Los resultados aparecerán automáticamente mostrando:
- Nombre de cada persona detectada
- Timestamps exactos donde aparece
- Porcentaje de similitud
- Número de frames detectados

## 🎨 Características

✅ **Interfaz Intuitiva**: Diseño moderno y fácil de usar
✅ **Drag & Drop**: Arrastra archivos para subirlos
✅ **Vista Previa**: Visualiza imágenes y videos antes de procesar
✅ **Tiempo Real**: Barra de progreso durante el análisis
✅ **Resultados Detallados**: Información completa de detecciones
✅ **Responsive**: Funciona en desktop y móvil

## 🛠️ API Endpoints

La aplicación expone los siguientes endpoints:

### POST `/api/upload-image`
Sube e indexa una imagen de persona

**Body (multipart/form-data)**:
```
image: archivo de imagen
person_name: (opcional) nombre de la persona
```

**Response**:
```json
{
  "success": true,
  "message": "Imagen indexada correctamente",
  "person_name": "Juan",
  "face_id": "uuid...",
  "filename": "juan.jpg"
}
```

### POST `/api/upload-video`
Sube un video para análisis

**Body (multipart/form-data)**:
```
video: archivo de video
```

**Response**:
```json
{
  "success": true,
  "message": "Video subido correctamente",
  "filename": "video.mp4",
  "filepath": "videos/video.mp4"
}
```

### POST `/api/analyze`
Inicia el análisis de un video

**Body (JSON)**:
```json
{
  "video_filename": "video.mp4",
  "threshold": 80
}
```

**Response**:
```json
{
  "success": true,
  "message": "Análisis iniciado",
  "job_id": "job-id-uuid..."
}
```

### GET `/api/status/<job_id>`
Verifica el estado del análisis

**Response (procesando)**:
```json
{
  "success": true,
  "status": "PROCESSING"
}
```

**Response (completado)**:
```json
{
  "success": true,
  "status": "COMPLETED",
  "results": {
    "Juan": [
      {
        "inicio": "00:15",
        "fin": "00:23",
        "apariciones": 8,
        "similitud_max": 98.5
      }
    ]
  }
}
```

## 📁 Estructura de Archivos

```
recognition/
├── app.py                    # Servidor Flask principal
├── templates/
│   └── index.html           # Interfaz HTML
├── static/
│   ├── css/
│   │   └── styles.css       # Estilos CSS
│   └── js/
│       └── app.js           # Lógica JavaScript
├── imagenes_personas/       # Imágenes subidas
├── videos/                  # Videos subidos
└── resultados/              # Resultados JSON
```

## 🔧 Configuración Avanzada

### Cambiar Puerto

Edita `app.py` línea 381:

```python
app.run(debug=True, host='0.0.0.0', port=5001)  # Cambia 5001
```

### Tamaño Máximo de Archivos

Edita `app.py` línea 20:

```python
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB
```

### Umbral de Similitud por Defecto

Edita `templates/index.html` línea 80:

```html
<input type="range" id="threshold" min="50" max="100" value="80">
```

## 🎯 Flujo de Trabajo

```
1. Usuario sube imagen
   ↓
2. Backend indexa rostro en Rekognition Collection
   ↓
3. Usuario sube video
   ↓
4. Backend guarda video localmente
   ↓
5. Usuario inicia análisis
   ↓
6. Backend sube video a S3
   ↓
7. Backend inicia análisis en Rekognition
   ↓
8. Frontend hace polling cada 5 seg
   ↓
9. Rekognition procesa video
   ↓
10. Backend obtiene resultados
    ↓
11. Backend procesa y agrupa resultados
    ↓
12. Frontend muestra resultados visuales
```

## 🐛 Solución de Problemas

### "Port 5000 is in use"
En macOS, el puerto 5000 lo usa AirPlay. Usa el puerto 5001 (ya configurado).

### "No se detectaron rostros"
- Verifica que la imagen tenga un rostro visible y frontal
- Usa buena iluminación
- Formato JPG o PNG

### "Video muy grande"
- Máximo 500MB por defecto
- Comprime el video o aumenta el límite en `app.py`

### "Análisis muy lento"
- Videos grandes toman más tiempo
- Rekognition procesa ~1 minuto de video por minuto real
- Video de 10 min ≈ 10 min de procesamiento

### Error de CORS
- El servidor ya incluye flask-cors
- Verifica que estés accediendo desde el mismo dominio

## 💡 Tips

1. **Mejor calidad de imagen** = mejor reconocimiento
2. **Umbral 80-90%** funciona bien para la mayoría de casos
3. **Videos cortos** son más rápidos de procesar
4. **Formato MP4** es el más compatible

## 🔒 Seguridad

⚠️ **IMPORTANTE**: Este es un servidor de desarrollo.

Para producción:
1. Usa un servidor WSGI como Gunicorn
2. Configura HTTPS
3. Agrega autenticación
4. Limita tamaño de archivos
5. Valida tipos de archivo
6. Implementa rate limiting

## 🌟 Próximas Mejoras

- [ ] Sistema de usuarios y autenticación
- [ ] Historial de análisis
- [ ] Exportar resultados a PDF/Excel
- [ ] Procesar múltiples videos en lote
- [ ] Notificaciones por email cuando termina análisis
- [ ] Video con marcadores visuales de detección
- [ ] Búsqueda por rango de tiempo
- [ ] Dashboard con estadísticas

## 📞 Soporte

Si encuentras problemas:
1. Revisa los logs del servidor en la terminal
2. Abre la consola del navegador (F12)
3. Verifica tu configuración de AWS

---

**Disfruta de la aplicación web!** 🎉
