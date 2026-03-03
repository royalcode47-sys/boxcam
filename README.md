# Sistema de Control de Asistencias - BOXCAM

Sistema de gestión de asistencias para empleados con sincronización en tiempo real mediante Firebase Firestore.

## Características

- Registro de entrada y salida.
- Gestión de tiempos de break.
- Panel de administración para visualización de estadísticas.
- Exportación de reportes a Excel y PDF.
- Sincronización en la nube con Firebase.

## Requisitos

- Python 3.12+
- Dependencias listadas en `requeriemientos .txt`

## Instalación

1. Clonar el repositorio.
2. Crear un entorno virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Linux
   ```
3. Instalar dependencias:
   ```bash
   pip install -r "requeriemientos .txt"
   ```
4. Configurar Firebase:
   - Colocar el archivo `serviceAccountKey.json` en la raíz del proyecto.

## Uso

Ejecutar el script principal:

```bash
python main.py
```
