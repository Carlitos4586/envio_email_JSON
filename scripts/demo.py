#!/usr/bin/env python3
"""
Script de demostración del sistema de envío de correos.
"""

import sys
from pathlib import Path

# Agregar src al path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from email_parser import EmailParser
from logger_setup import setup_logger


def demo_email_parsing():
    """Demonstración del parseo de correos."""

    print("🔍 DEMO: Análisis de Correos Electrónicos")
    print("=" * 50)

    data_dir = project_root / "data"

    if not data_dir.exists():
        print("❌ Error: Carpeta 'data' no existe")
        print("Ejecuta: python setup.py")
        return

    # Configurar logger
    logger = setup_logger("demo", console_output=True)

    # Crear parser
    parser = EmailParser(data_dir, logger)

    print(f"📁 Buscando correos en: {data_dir}")

    # Encontrar directorios de correos
    email_dirs = list(parser.find_email_directories())

    if not email_dirs:
        print("❌ No se encontraron correos")
        print(
            "Asegúrate de tener carpetas con archivos info_correo.json y cuerpo_correo.txt"
        )
        return

    print(f"✅ Directorios de correos encontrados: {len(email_dirs)}")

    # Parsear todos los correos
    emails = parser.parse_all_emails()

    if not emails:
        print("❌ No se pudieron parsear correos")
        return

    print(f"✅ Correos parseados exitosamente: {len(emails)}")

    # Mostrar estadísticas
    stats = parser.get_statistics(emails)

    print("\n📊 ESTADÍSTICAS:")
    print(f"  Total de correos: {stats['total']}")
    print(f"  Fecha más antigua: {stats['fecha_mas_antigua']}")
    print(f"  Fecha más reciente: {stats['fecha_mas_reciente']}")
    print(f"  Total de adjuntos: {stats['total_adjuntos']}")

    print("\n📋 POR LOTE:")
    for lote, count in stats["por_lote"].items():
        print(f"  {lote}: {count} correos")

    print("\n📧 EJEMPLOS DE CORREOS:")
    for i, email in enumerate(emails[:3], 1):  # Mostrar solo los primeros 3
        print(f"\n{i}. {email.asunto}")
        print(f"   📅 Fecha: {email.fecha_recepcion}")
        print(f"   👤 Remitente: {email.remitente}")
        print(f"   🏷️  Lote: {email.lote}")
        print(f"   📎 Adjuntos: {len(email.adjuntos)}")
        if email.adjuntos:
            for adj in email.adjuntos[:2]:  # Mostrar máximo 2 adjuntos
                print(f"      - {adj}")
            if len(email.adjuntos) > 2:
                print(f"      ... y {len(email.adjuntos) - 2} más")

    if len(emails) > 3:
        print(f"\n... y {len(emails) - 3} correos más")

    # Validación para envío
    validation = parser.validate_emails_for_sending(emails)
    ready_count = len(validation["ready"])
    issues_count = len(validation["with_issues"])

    print(f"\n🔍 VALIDACIÓN PARA ENVÍO:")
    print(f"  ✅ Listos para enviar: {ready_count}")
    print(f"  ⚠️  Con problemas: {issues_count}")

    if validation["with_issues"]:
        print("\n❌ CORREOS CON PROBLEMAS:")
        for email in validation["with_issues"][:3]:
            print(f"   - {email.asunto}")
            missing = email.validate_attachments()
            if missing:
                print(f"     Adjuntos faltantes: {missing}")

    print("\n" + "=" * 50)
    print("✅ Demo completado!")

    if ready_count > 0:
        print("\n📋 PRÓXIMOS PASOS:")
        print("1. python main.py create-config")
        print("2. Editar config/email_config.json")
        print("3. python main.py test-config --to tu_email@gmail.com")
        print("4. python main.py send --to destinatario@email.com --dry-run")


if __name__ == "__main__":
    try:
        demo_email_parsing()
    except KeyboardInterrupt:
        print("\n❌ Demo cancelado por el usuario")
    except Exception as e:
        print(f"❌ Error en demo: {e}")
        import traceback

        traceback.print_exc()
