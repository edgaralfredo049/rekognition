# 🔐 Guía de Configuración de AWS

## Resumen Rápido

Necesitas 3 cosas:
1. **Credenciales de AWS** (Access Key + Secret Key)
2. **Bucket de S3** (para almacenar videos temporalmente)
3. **Permisos** (Rekognition + S3)

---

## Opción 1: Configuración Rápida (Recomendada)

### A. Si tienes AWS CLI instalado

```bash
# 1. Instalar AWS CLI
pip install awscli

# 2. Configurar credenciales
aws configure
# Te pedirá:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region: us-east-1
# - Default output format: json

# 3. Crear bucket
aws s3 mb s3://mi-recognition-bucket-2024

# 4. Actualizar .env
# Edita el archivo .env con el nombre del bucket
```

### B. Verificar que todo funciona

```bash
python verificar_configuracion.py
```

---

## Opción 2: Configuración Manual Paso a Paso

### Paso 1: Crear Usuario IAM con Permisos

1. **Ve a AWS Console**: https://console.aws.amazon.com
2. **IAM** → **Users** → **Create user**
   - Nombre: `rekognition-app-user`
   - Select: ✅ **Programmatic access**
   - Click: **Next: Permissions**

3. **Agregar permisos**:
   - Click: **Attach policies directly**
   - Buscar y seleccionar:
     - ✅ `AmazonRekognitionFullAccess`
     - ✅ `AmazonS3FullAccess`
   - Click: **Next** → **Create user**

4. **Guardar credenciales** (solo se muestran una vez):
   ```
   Access Key ID:     AKIAIOSFODNN7EXAMPLE
   Secret Access Key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
   ```
   💾 Guárdalas en un lugar seguro

### Paso 2: Crear Bucket de S3

1. **Ve a S3**: https://s3.console.aws.amazon.com
2. **Create bucket**
   - Bucket name: `mi-recognition-bucket-2024` (debe ser único globalmente)
   - Region: `us-east-1` (o la que prefieras)
   - Block Public Access: ✅ Dejar activado (recomendado)
   - Click: **Create bucket**

### Paso 3: Configurar el archivo .env

Abre el archivo `.env` en tu editor y reemplaza los valores:

```bash
# Tus credenciales reales
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY

# Tu región
AWS_REGION=us-east-1

# El nombre de tu bucket
AWS_S3_BUCKET=mi-recognition-bucket-2024

# Nombre de la colección (puedes dejarlo así)
REKOGNITION_COLLECTION_ID=personas-collection
```

### Paso 4: Verificar Configuración

```bash
python verificar_configuracion.py
```

Deberías ver:
```
🎉 ¡TODO CONFIGURADO CORRECTAMENTE!

Puedes empezar a usar el sistema:
   python inicio_rapido.py
```

---

## 🌍 Regiones AWS Disponibles

Puedes usar cualquier región, las más comunes:

| Región | Código |
|--------|--------|
| US East (Virginia) | `us-east-1` |
| US East (Ohio) | `us-east-2` |
| US West (Oregon) | `us-west-2` |
| South America (São Paulo) | `sa-east-1` |
| Europe (Ireland) | `eu-west-1` |

**Nota**: Usa la misma región para S3 y Rekognition.

---

## 💰 Costos Estimados

Amazon Rekognition cobra por uso:

| Servicio | Costo |
|----------|-------|
| Indexar rostro | ~$0.001 por imagen |
| Analizar video | ~$0.10 por minuto |
| S3 Storage | ~$0.023 per GB/mes |

**Ejemplo**: 10 personas + video de 5 minutos = ~$0.51

Más info: https://aws.amazon.com/rekognition/pricing/

---

## 🔒 Seguridad

### Buenas Prácticas

1. ✅ **Nunca** compartas tu Secret Access Key
2. ✅ **No** subas el archivo `.env` a Git (ya está en .gitignore)
3. ✅ Usa permisos mínimos necesarios
4. ✅ Rota las credenciales periódicamente

### Permisos Mínimos Recomendados

Si quieres ser más restrictivo, crea una política IAM personalizada:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "rekognition:CreateCollection",
        "rekognition:IndexFaces",
        "rekognition:SearchFacesByImage",
        "rekognition:StartFaceSearch",
        "rekognition:GetFaceSearch",
        "rekognition:ListCollections",
        "rekognition:ListFaces",
        "rekognition:DeleteCollection"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket"
      ],
      "Resource": [
        "arn:aws:s3:::tu-bucket-nombre",
        "arn:aws:s3:::tu-bucket-nombre/*"
      ]
    }
  ]
}
```

---

## ❓ Solución de Problemas

### Error: "NoCredentialsError"
**Problema**: Credenciales no configuradas
**Solución**:
1. Verifica que `.env` existe
2. Verifica que las credenciales son correctas
3. Ejecuta: `python verificar_configuracion.py`

### Error: "AccessDenied"
**Problema**: Sin permisos suficientes
**Solución**:
- Verifica que tu usuario IAM tiene los permisos necesarios
- En IAM → Users → tu usuario → Permissions

### Error: "Bucket does not exist"
**Problema**: El bucket no existe o el nombre está mal
**Solución**:
```bash
# Crear bucket
aws s3 mb s3://tu-bucket-nombre

# O verifica el nombre en .env
```

### Error: "Invalid region"
**Problema**: Región no válida o no soportada
**Solución**:
- Usa una región válida como `us-east-1`
- Verifica en: https://aws.amazon.com/about-aws/global-infrastructure/regions_az/

---

## 📞 Siguiente Paso

Una vez configurado todo:

```bash
# Verificar que todo está bien
python verificar_configuracion.py

# Si todo está ✅, empezar a usar el sistema
python inicio_rapido.py
```

---

## 🔗 Enlaces Útiles

- [AWS Console](https://console.aws.amazon.com)
- [AWS IAM](https://console.aws.amazon.com/iam)
- [AWS S3](https://console.aws.amazon.com/s3)
- [Rekognition Documentation](https://docs.aws.amazon.com/rekognition/)
- [AWS Free Tier](https://aws.amazon.com/free/)
