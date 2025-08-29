#!/usr/bin/env python3
"""
Script de configuración inicial del sistema de envío de correos.
"""

import os
import shutil
from pathlib import Path


def setup_project():
    """Configura la estructura inicial del proyecto."""

    print("🚀 Configuración inicial del Sistema de Envío de Correos")
    print("=" * 60)

    project_root = Path(__file__).parent

    # Verificar estructura
    required_dirs = ["src", "data", "config", "logs"]
    missing_dirs = []

    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if not dir_path.exists():
            missing_dirs.append(dir_name)
            dir_path.mkdir(exist_ok=True)
            print(f"✅ Creada carpeta: {dir_name}")
        else:
            print(f"✅ Carpeta existe: {dir_name}")

    # Verificar archivos fuente
    src_dir = project_root / "src"
    required_files = [
        "email_models.py",
        "email_parser.py",
        "email_sender.py",
        "config.py",
        "logger_setup.py",
    ]

    missing_files = []
    for file_name in required_files:
        file_path = src_dir / file_name
        if not file_path.exists():
            missing_files.append(file_name)
            print(f"❌ Archivo faltante: src/{file_name}")
        else:
            print(f"✅ Archivo existe: src/{file_name}")

    if missing_files:
        print(f"\n❌ Error: Archivos faltantes en src/: {missing_files}")
        print("Asegúrate de tener todos los archivos .py en la carpeta src/")
        return False

    # Verificar datos
    data_dir = project_root / "data"
    email_folders = [d for d in data_dir.iterdir() if d.is_dir()]

    if not email_folders:
        print("\n⚠️ IMPORTANTE: La carpeta 'data' está vacía")
        print(
            "📁 Mueve tus carpetas de correos (01_enero, 02_febrero, etc.) a la carpeta 'data'"
        )
        print("\nEstructura esperada:")
        print("data/")
        print("├── 01_enero/")
        print("│   ├── lote_1_postumas/")
        print("│   │   └── 20250821_214024_Fw_SOLICITUD.../")
        print("│   │       ├── info_correo.json")
        print("│   │       ├── cuerpo_correo.txt")
        print("│   │       └── archivo.pdf")
        print("│   └── lote_2_tarjetas_cedulas/")
        print("└── 02_febrero/")
    else:
        print(f"\n✅ Carpetas de correos encontradas: {len(email_folders)}")
        for folder in email_folders[:5]:  # Mostrar solo las primeras 5
            print(f"   📁 {folder.name}")
        if len(email_folders) > 5:
            print(f"   ... y {len(email_folders) - 5} más")

    # Crear configuración por defecto si no existe
    config_file = project_root / "config" / "email_config.json"
    if not config_file.exists():
        print(f"\n🔧 Creando configuración por defecto...")

        # Usar el ConfigManager para crear la configuración
        import sys

        sys.path.insert(0, str(src_dir))

        from config import ConfigManager

        config_manager = ConfigManager(config_file)

        if config_manager.save_default_config():
            print(f"✅ Configuración creada: {config_file}")
        else:
            print(f"❌ Error creando configuración")
    else:
        print(f"✅ Configuración existe: {config_file}")

    print("\n" + "=" * 60)
    print("🎉 Configuración inicial completada!")

    if not email_folders:
        print("\n📋 PASOS SIGUIENTES:")
        print("1. Mueve tus carpetas de correos a la carpeta 'data'")
        print("2. Edita config/email_config.json con tus datos SMTP")
        print("3. Ejecuta: python main.py test-config --to tu_email@gmail.com")
        print("4. Ejecuta: python main.py list --stats")
    else:
        print("\n📋 PASOS SIGUIENTES:")
        print("1. Edita config/email_config.json con tus datos SMTP")
        print("2. Ejecuta: python main.py test-config --to tu_email@gmail.com")
        print("3. Ejecuta: python main.py list --stats")
        print("4. Ejecuta: python main.py send --to destinatario@email.com --dry-run")

    return True


def move_existing_emails():
    """Mueve carpetas de correos existentes a la carpeta data."""
    project_root = Path(__file__).parent
    data_dir = project_root / "data"

    # Buscar carpetas que parecen ser de correos
    potential_email_dirs = []
    for item in project_root.iterdir():
        if (
            item.is_dir()
            and item.name
            not in ["src", "data", "config", "logs", "scripts", ".git", "__pycache__"]
            and not item.name.startswith(".")
        ):
            potential_email_dirs.append(item)

    if not potential_email_dirs:
        print("No se encontraron carpetas de correos para mover")
        return

    print(f"\n📦 Carpetas encontradas para mover a 'data': {len(potential_email_dirs)}")
    for dir_path in potential_email_dirs:
        print(f"   📁 {dir_path.name}")

    response = input(f"\n¿Mover estas carpetas a 'data'? (s/N): ")
    if response.lower() in ["s", "sí", "si", "yes", "y"]:
        for dir_path in potential_email_dirs:
            destination = data_dir / dir_path.name
            try:
                shutil.move(str(dir_path), str(destination))
                print(f"✅ Movido: {dir_path.name} -> data/{dir_path.name}")
            except Exception as e:
                print(f"❌ Error moviendo {dir_path.name}: {e}")
        print("✅ Movimiento completado")
    else:
        print("❌ Movimiento cancelado")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Configuración inicial del proyecto")
    parser.add_argument(
        "--move-emails", action="store_true", help="Mover carpetas de correos a data/"
    )

    args = parser.parse_args()

    if args.move_emails:
        move_existing_emails()
    else:
        setup_project()
