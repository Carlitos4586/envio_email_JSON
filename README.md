# 📧 Sistema de Envío de Correos Electrónicos Optimizado

Sistema Python avanzado para reenviar correos electrónicos basándose en archivos JSON descargados de un cliente de email. **Optimizado para extraer solo el primer mensaje** de hilos de conversación y asegurar que los **adjuntos PDF lleguen correctamente**.

## 🚀 Características Principales

- ✅ **Extracción inteligente del primer mensaje** (elimina hilos de conversación)
- ✅ **Adjuntos PDF correctos** (no archivos .bin, detección automática de MIME types)
- ✅ **Reducción de contenido**: 60%-98% menos texto por correo
- ✅ **Configuración parametrizable** (SMTP y destinatarios en JSON)
- ✅ **Filtros por lotes** (lote_1, lote_2, lote_3)
- ✅ **Logging detallado** y modo simulación
- ✅ **Validación automática** de archivos y estructura

## 📁 Estructura del Proyecto

```
envio_email_JSON/
├── main.py                 # Script principal
├── setup.py               # Configuración inicial
├── README.md              # Este archivo
├── requirements.txt       # Dependencias (solo Python estándar)
├── src/                   # Código fuente
│   ├── __init__.py
│   ├── email_models.py    # Modelos de datos
│   ├── email_parser.py    # Parser de correos JSON/TXT
│   ├── email_sender.py    # Envío SMTP
│   ├── config.py          # Gestión de configuración
│   └── logger_setup.py    # Sistema de logging
├── data/                  # AQUÍ VAN TUS CARPETAS DE CORREOS
│   ├── 01_enero/
│   │   ├── lote_1_postumas/
│   │   │   └── 20250821_214024_Fw_SOLICITUD.../
│   │   │       ├── info_correo.json
│   │   │       ├── cuerpo_correo.txt
│   │   │       └── archivo.pdf
│   │   └── lote_2_tarjetas_cedulas/
│   ├── 02_febrero/
│   └── ...
├── config/                        # Configuraciones
│   ├── email_config.template.json # 🛡️ Template seguro (USAR ESTE)
│   └── email_config.json          # ⚠️ Configuración real (NO SUBIR A GIT)
└── logs/                  # Archivos de log
    └── email_sender.log
```

## 🛡️ IMPORTANTE - Seguridad y Privacidad

**⚠️ ANTES DE USAR GIT/GITHUB:**

### 📁 Archivos que NUNCA debes subir:
- `config/email_config.json` - ¡Contiene contraseñas!
- `data/` - ¡Contiene información personal!
- `logs/` - ¡Puede contener datos sensibles!

### ✅ Para usar con Git:
1. **Usa el template**: Copia `email_config.template.json` a `email_config.json`
2. **Configura tus datos** solo en `email_config.json`
3. **Nunca hagas commit** de archivos sensibles
4. **El `.gitignore` ya está configurado** para protegerte

## 🚀 Instalación y Configuración

### 0. Configuración de Seguridad (PRIMERO)

```bash
# 1. Copiar template de configuración
cp config/email_config.template.json config/email_config.json

# 2. Editar con tus datos reales (SOLO en email_config.json)
# Usar tu editor preferido para modificar config/email_config.json
```

### 1. Configuración Inicial

```bash
# Ejecutar configuración automática
python setup.py
```

### 2. Mover tus correos (si es necesario)

Si tienes carpetas de correos en la raíz del proyecto, muévelas automáticamente:

```bash
python setup.py --move-emails
```

O manualmente:

```bash
# Mueve tus carpetas de correos a la carpeta data/
mv 01_enero 02_febrero 03_marzo data/
```

### 3. Configurar SMTP

```bash
# Crear archivo de configuración
python main.py create-config

# Editar config/email_config.json con tus datos SMTP
```

### 4. Probar Configuración

```bash
python main.py test-config --to tu_email@gmail.com
```

## 📧 Uso del Sistema

### Listar Correos Disponibles

```bash
# Listar todos los correos
python main.py list

# Con estadísticas detalladas
python main.py list --stats

# Filtrar por lote
python main.py list --lote lote_1 --stats

# Filtrar por fecha (últimos 30 días)
python main.py list --days-back 30
```

### Enviar Correos

#### Modo Simulación (Recomendado primero)

```bash
python main.py send --to destinatario@email.com --dry-run
```

#### Envío Real

```bash
# Enviar todos los correos
python main.py send --to destinatario@email.com

# Con nombre del destinatario
python main.py send --to destinatario@email.com --to-name "Juan Pérez"

# Filtrado por lote
python main.py send --to destinatario@email.com --lote lote_1

# Filtrado por fecha (últimos 30 días)
python main.py send --to destinatario@email.com --days-back 30

# Con delay personalizado entre envíos (segundos)
python main.py send --to destinatario@email.com --delay 2.5
```

## ⚙️ Configuración SMTP

El archivo `config/email_config.json` contiene la configuración. Ejemplos para proveedores comunes:

### Gmail

```json
{
  "smtp": {
    "server": "smtp.gmail.com",
    "port": 587,
    "username": "tu_email@gmail.com",
    "password": "tu_app_password",
    "use_tls": true,
    "use_ssl": false
  },
  "email": {
    "from_email": "tu_email@gmail.com",
    "from_name": "Tu Nombre"
  }
}
```

### Outlook/Hotmail

```json
{
  "smtp": {
    "server": "smtp.office365.com",
    "port": 587,
    "username": "tu_email@outlook.com",
    "password": "tu_password",
    "use_tls": true,
    "use_ssl": false
  },
  "email": {
    "from_email": "tu_email@outlook.com",
    "from_name": "Tu Nombre"
  }
}
```

## 🔧 Características

- ✅ **Búsqueda automática** de correos en la carpeta `data/`
- ✅ **Soporte completo para adjuntos** PDF
- ✅ **Filtrado avanzado** por lote, fecha, remitente
- ✅ **Configuración SMTP flexible** (Gmail, Outlook, servidores personalizados)
- ✅ **Logging detallado** en `logs/email_sender.log`
- ✅ **Modo simulación** para pruebas seguras
- ✅ **Validación automática** de archivos antes de envío
- ✅ **Progreso visual** durante envío masivo
- ✅ **Manejo de errores robusto**
- ✅ **Estructura de carpetas organizada**

## 📊 Estadísticas y Filtros

El sistema puede mostrar estadísticas detalladas:

- Total de correos encontrados
- Distribución por lote (lote_1, lote_2, lote_3)
- Rango de fechas
- Total de adjuntos
- Correos por remitente

## 🛡️ Seguridad

### Para Gmail

1. Habilita la verificación en 2 pasos
2. Genera una "Contraseña de aplicación"
3. Usa la contraseña de aplicación en lugar de tu contraseña normal

### Para Outlook

1. Puedes usar tu contraseña normal
2. O habilita la verificación en 2 pasos y usa contraseña de aplicación

## 🐛 Solución de Problemas

### Error: "Carpeta 'data' no existe"

```bash
mkdir data
# Luego mueve tus carpetas de correos a data/
```

### Error: "No se encontraron correos"

Verifica que tus carpetas tienen la estructura correcta:

```
data/01_enero/lote_1_postumas/20250821_214024_Fw_SOLICITUD.../
├── info_correo.json
├── cuerpo_correo.txt
└── archivo.pdf
```

### Error de conexión SMTP

1. Verifica servidor y puerto en `config/email_config.json`
2. Para Gmail: usa contraseña de aplicación
3. Verifica configuración TLS/SSL

### Correos con problemas

El sistema identifica y reporta correos con:

- Adjuntos faltantes
- Contenido de cuerpo vacío
- Asuntos vacíos

## 📝 Logs

Los logs se guardan en `logs/email_sender.log` con información detallada:

- Correos procesados exitosamente
- Errores de envío
- Estadísticas de proceso
- Información de conexión SMTP

## 🔄 Flujo de Trabajo Recomendado

1. **Configuración inicial**: `python setup.py`
2. **Configurar SMTP**: Editar `config/email_config.json`
3. **Probar conexión**: `python main.py test-config --to tu_email@gmail.com`
4. **Explorar datos**: `python main.py list --stats`
5. **Simular envío**: `python main.py send --to destinatario@email.com --dry-run`
6. **Envío real**: `python main.py send --to destinatario@email.com`

## ⚡ Rendimiento

- El sistema procesa automáticamente todos los directorios y subdirectorios en `data/`
- Soporte para miles de correos
- Delay configurable entre envíos para evitar límites de spam
- Validación previa para evitar envíos fallidos

## 📞 Soporte

Si encuentras problemas:

1. Verifica la estructura de carpetas
2. Revisa los logs en `logs/email_sender.log`
3. Usa el modo simulación (`--dry-run`) para pruebas
4. Verifica la configuración SMTP

## 🐙 Subir a GitHub

### Preparación para Git (Ya configurado)

```bash
# 1. Verificar que .gitignore existe y protege archivos sensibles
cat .gitignore

# 2. Verificar que email_config.json NO será subido
git status
# Debe mostrar "email_config.json" en rojo o no aparecer

# 3. Verificar que la carpeta data/ NO será subida
ls -la data/
# Debe estar en .gitignore
```

### Inicializar repositorio Git

```bash
# 1. Inicializar Git
git init

# 2. Añadir archivos seguros (sin información sensible)
git add .

# 3. Verificar qué se va a subir (IMPORTANTE)
git status
# NO debe aparecer:
# - config/email_config.json
# - data/
# - logs/

# 4. Primer commit
git commit -m "Initial commit: Sistema de envío de correos optimizado

- Extracción de primer mensaje únicamente
- Adjuntos PDF correctos (no .bin)
- Configuración parametrizable
- Template de seguridad incluido"

# 5. Crear repositorio en GitHub y conectar
git branch -M main
git remote add origin https://github.com/TU_USUARIO/envio_email_JSON.git
git push -u origin main
```

### Configuración para nuevos usuarios

Cuando alguien clone el repo, debe:

```bash
# 1. Clonar repositorio
git clone https://github.com/TU_USUARIO/envio_email_JSON.git
cd envio_email_JSON

# 2. Configurar credenciales (PASO CRÍTICO)
cp config/email_config.template.json config/email_config.json

# 3. Editar config/email_config.json con datos reales
# - username: tu_email@gmail.com
# - password: tu_app_password_de_16_caracteres
# - from_email: tu_email@gmail.com
# - to_email: destinatario@dominio.com

# 4. Crear carpeta data y agregar correos
mkdir data
# Luego mover carpetas de correos a data/

# 5. Probar configuración
python main.py test-config --to tu_email@gmail.com
```

### 🔒 Verificación de Seguridad

Antes de hacer `git push`, SIEMPRE verifica:

```bash
# Comando para verificar que NO hay datos sensibles
git diff --cached --name-only | xargs grep -l "password\|@gmail\|@hotmail\|@outlook" || echo "✅ No hay credenciales en el commit"

# Verificar archivos que se van a subir
git diff --cached --name-only
```

### 📝 Buenas Prácticas Git

```bash
# Commits descriptivos
git commit -m "feat: Mejora detección MIME types para PDFs"
git commit -m "fix: Corregir extracción de primer mensaje"
git commit -m "docs: Actualizar instrucciones de seguridad"

# Verificar antes de push
git log --oneline -5  # Ver últimos 5 commits
git diff HEAD~1       # Ver cambios del último commit
```

---

## 🎯 **Configuración Completa Lista**

✅ **Template seguro** creado  
✅ **`.gitignore` configurado** para proteger datos sensibles  
✅ **Instrucciones de Git** incluidas  
✅ **Sistema optimizado** con primer mensaje únicamente  
✅ **Adjuntos PDF** funcionando correctamente  

¡El sistema está listo para procesar y enviar tus correos de forma eficiente y segura! 🚀
