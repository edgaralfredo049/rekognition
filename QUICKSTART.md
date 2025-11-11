# Inicio Rápido

## 3 Pasos para Empezar

### 1️⃣ Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 2️⃣ Configurar AWS

```bash
# Copiar archivo de configuración
cp .env.example .env

# Editar con tus credenciales
# Necesitas: Access Key, Secret Key, S3 Bucket, Region
nano .env  # o usa tu editor favorito
```

### 3️⃣ Ejecutar el Asistente

```bash
python inicio_rapido.py
```

El asistente interactivo te guiará paso a paso.

---

## Uso Manual

### Indexar Personas

```bash
# 1. Coloca imágenes en imagenes_personas/
#    Ejemplo: imagenes_personas/juan_perez.jpg

# 2. Indexar
python indexar_personas.py indexar imagenes_personas
```

### Analizar Video

```bash
python analizar_video.py video.mp4
```

### Ver Resultados

Los resultados aparecen en:
- **Consola**: Resumen con timestamps
- **JSON**: `resultados_<video>.json` con detalles

---

## Ejemplo Completo

```bash
# 1. Instalar
pip install -r requirements.txt

# 2. Configurar .env
cp .env.example .env
# Editar .env con tus credenciales

# 3. Preparar imágenes
mkdir -p imagenes_personas
# Copiar juan.jpg, maria.jpg, etc.

# 4. Indexar
python indexar_personas.py indexar imagenes_personas

# 5. Analizar video
python analizar_video.py mi_video.mp4

# 6. Ver resultados
cat resultados_mi_video.json
```

---

## Comandos Útiles

```bash
# Listar personas indexadas
python indexar_personas.py listar

# Listar colecciones
python indexar_personas.py colecciones

# Eliminar todo y empezar de nuevo
python indexar_personas.py eliminar
```

---

## Ayuda

- **Documentación completa**: Ver `README.md`
- **Problemas comunes**: Sección "Solución de Problemas" en README.md
- **AWS Rekognition docs**: https://docs.aws.amazon.com/rekognition/

---

## Estructura de Carpetas

```
recognition/
├── imagenes_personas/    ← Coloca imágenes aquí
├── videos/              ← Coloca videos aquí (opcional)
├── resultados/          ← Resultados JSON se guardan aquí
├── indexar_personas.py  ← Gestión de personas
├── analizar_video.py    ← Análisis de videos
├── inicio_rapido.py     ← Asistente interactivo
└── .env                 ← Configuración AWS
```
