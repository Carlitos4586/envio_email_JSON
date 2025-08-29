#!/usr/bin/env python3
"""
Script principal para enviar correos electrónicos desde archivos JSON.
Automatically uses the project folder structure.
"""

import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

# Agregar src al path para importaciones
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from config import ConfigManager
from email_models import EmailConfig, EmailData
from email_parser import EmailParser
from email_sender import EmailSender, EmailSendingError
from logger_setup import ProgressLogger, setup_logger_from_config


class EmailSystemManager:
    """Gestor principal del sistema de envío de correos."""

    def __init__(self):
        """Inicializa el gestor con la estructura de carpetas del proyecto."""
        self.project_root = PROJECT_ROOT
        self.data_dir = self.project_root / "data"
        self.config_dir = self.project_root / "config"
        self.logs_dir = self.project_root / "logs"

        # Crear directorios si no existen
        self.config_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)

        # Configuración por defecto
        self.config_file = self.config_dir / "email_config.json"

        # Logger básico inicial
        self.logger = setup_logger_from_config(
            {
                "logging": {
                    "level": "INFO",
                    "log_file": str(self.logs_dir / "email_sender.log"),
                }
            }
        )

    def validate_structure(self) -> bool:
        """Valida que la estructura del proyecto sea correcta."""
        if not self.data_dir.exists():
            print("❌ Error: Carpeta 'data' no existe.")
            print(
                "Coloca tus carpetas de correos (01_enero, 02_febrero, etc.) en la carpeta 'data'"
            )
            return False

        # Verificar que hay carpetas de correos en data
        email_dirs = list(self.data_dir.iterdir())
        if not email_dirs:
            print("❌ Error: No hay carpetas de correos en 'data'.")
            print("Mueve tus carpetas de correos a la carpeta 'data'")
            return False

        print(f"✅ Estructura válida. Carpetas encontradas en data: {len(email_dirs)}")
        return True

    def create_config_command(self, overwrite: bool = False):
        """Crear archivo de configuración."""
        config_manager = ConfigManager(self.config_file)

        if config_manager.save_default_config(overwrite=overwrite):
            print(f"✅ Configuración creada en: {self.config_file}")
            print(
                "\n📝 IMPORTANTE: Edita el archivo con tus datos SMTP antes de usar el script."
            )

            # Mostrar configuraciones comunes
            common_configs = config_manager.get_common_smtp_configs()
            print("\n📋 Configuraciones SMTP comunes:")
            for provider, config in common_configs.items():
                print(f"\n{provider.upper()}:")
                print(f"  Servidor: {config['server']}")
                print(f"  Puerto: {config['port']}")
                print(f"  TLS: {config['use_tls']}")
                print(f"  SSL: {config['use_ssl']}")
                print(f"  Nota: {config['note']}")
        else:
            print("❌ No se pudo crear la configuración")
            print("Usa --overwrite para sobrescribir archivo existente")

    def test_config_command(self, test_email: str):
        """Probar configuración."""
        if not self.config_file.exists():
            print(f"❌ Error: Archivo de configuración no existe: {self.config_file}")
            print("Ejecuta: python main.py create-config")
            return

        config_manager = ConfigManager(self.config_file)

        try:
            config_data = config_manager.load_config()
            email_config = config_manager.create_email_config(config_data)

            # Validar configuración
            errors = config_manager.validate_config(email_config)
            if errors:
                print("❌ Errores en la configuración:")
                for error in errors:
                    print(f"  - {error}")
                return

            # Probar conexión
            sender = EmailSender(email_config, self.logger)
            print("🔄 Probando conexión SMTP...")

            if sender.test_connection():
                print("✅ Conexión SMTP exitosa")

                # Enviar correo de prueba
                print(f"📧 Enviando correo de prueba a {test_email}...")
                if sender.send_test_email(test_email):
                    print("✅ Correo de prueba enviado exitosamente")
                else:
                    print("❌ Error enviando correo de prueba")
            else:
                print("❌ Error en conexión SMTP")

        except Exception as e:
            print(f"❌ Error: {e}")

    def list_emails_command(
        self,
        lote: Optional[str] = None,
        days_back: Optional[int] = None,
        show_stats: bool = False,
    ):
        """Listar correos encontrados en la carpeta data."""
        if not self.validate_structure():
            return

        parser = EmailParser(self.data_dir, self.logger)
        emails = parser.parse_all_emails()

        if not emails:
            print("❌ No se encontraron correos en la carpeta 'data'")
            return

        # Aplicar filtros
        filtered_emails = self.apply_filters(parser, emails, lote, days_back)

        print(f"📧 Correos encontrados: {len(filtered_emails)}")

        if show_stats:
            stats = parser.get_statistics(filtered_emails)
            print(f"\n📊 Estadísticas:")
            print(f"  Total: {stats['total']}")
            print(f"  Fecha más antigua: {stats['fecha_mas_antigua']}")
            print(f"  Fecha más reciente: {stats['fecha_mas_reciente']}")
            print(f"  Total adjuntos: {stats['total_adjuntos']}")
            print(f"\n  Por lote:")
            for lote_name, count in stats["por_lote"].items():
                print(f"    {lote_name}: {count}")

        # Mostrar lista
        for i, email in enumerate(
            filtered_emails[:10], 1
        ):  # Mostrar solo los primeros 10
            print(f"\n{i}. {email.asunto}")
            print(f"   Remitente: {email.remitente}")
            print(f"   Fecha: {email.fecha_recepcion}")
            print(f"   Lote: {email.lote}")
            print(f"   Adjuntos: {len(email.adjuntos)}")

        if len(filtered_emails) > 10:
            print(f"\n... y {len(filtered_emails) - 10} más")

    def send_emails_command(
        self,
        to_email: Optional[str] = None,
        to_name: Optional[str] = None,
        lote: Optional[str] = None,
        days_back: Optional[int] = None,
        dry_run: bool = False,
        delay: float = 1.0,
    ):
        """Enviar correos."""
        if not self.validate_structure():
            return

        if not self.config_file.exists():
            print(f"❌ Error: Archivo de configuración no existe: {self.config_file}")
            print("Ejecuta: python main.py create-config")
            return

        # Cargar configuración
        config_manager = ConfigManager(self.config_file)
        config_data = config_manager.load_config()
        email_config = config_manager.create_email_config(config_data)

        # Usar destinatario por defecto del JSON si no se especificó
        if not to_email:
            to_email = config_data.get("email", {}).get("to_email")
            if not to_email:
                print("❌ Error: Destinatario no especificado.")
                print("Opciones:")
                print("1. Usar --to email@ejemplo.com")
                print("2. Configurar 'to_email' en config/email_config.json")
                return

        # Usar nombre por defecto del JSON si no se especificó
        if not to_name:
            to_name = config_data.get("email", {}).get("to_name")

        # Parsear correos
        parser = EmailParser(self.data_dir, self.logger)
        emails = parser.parse_all_emails()

        if not emails:
            print("❌ No se encontraron correos en la carpeta 'data'")
            return

        # Aplicar filtros
        filtered_emails = self.apply_filters(parser, emails, lote, days_back)

        # Validar correos
        validation = parser.validate_emails_for_sending(filtered_emails)
        ready_emails = validation["ready"]
        problem_emails = validation["with_issues"]

        print(f"📧 Correos a enviar: {len(ready_emails)}")
        if problem_emails:
            print(f"⚠️ Correos con problemas: {len(problem_emails)}")

        if not ready_emails:
            print("❌ No hay correos listos para enviar")
            return

        if dry_run:
            print("🔄 MODO SIMULACIÓN - No se enviarán correos reales")
            for email in ready_emails:
                print(f"  📧 {email.asunto} -> {to_email}")
            return

        # Confirmar envío
        response = input(f"\n¿Enviar {len(ready_emails)} correos a {to_email}? (s/N): ")
        if response.lower() not in ["s", "sí", "si", "yes", "y"]:
            print("❌ Envío cancelado")
            return

        # Enviar correos
        sender = EmailSender(email_config, self.logger)

        print(f"🚀 Iniciando envío de {len(ready_emails)} correos...")
        progress = ProgressLogger(self.logger, len(ready_emails), "Enviando correos")

        results = sender.send_multiple_emails(
            ready_emails, to_email, to_name, delay_between_sends=delay
        )

        print(f"\n✅ Envío completado:")
        print(f"  Exitosos: {len(results['successful'])}")
        print(f"  Fallidos: {len(results['failed'])}")

        if results["failed"]:
            print(f"\n❌ Correos fallidos:")
            for email in results["failed"]:
                print(f"  - {email.asunto}")

    def apply_filters(
        self,
        parser: EmailParser,
        emails: List[EmailData],
        lote: Optional[str],
        days_back: Optional[int],
    ) -> List[EmailData]:
        """Aplica filtros basándose en los argumentos."""
        fecha_desde = None
        if days_back:
            fecha_desde = datetime.now() - timedelta(days=days_back)

        return parser.filter_emails(emails, lote=lote, fecha_desde=fecha_desde)


def main():
    """Función principal del script."""
    system = EmailSystemManager()

    parser = argparse.ArgumentParser(
        description="Sistema de envío de correos electrónicos desde archivos JSON",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

1. Crear configuración inicial:
   python main.py create-config

2. Probar configuración:
   python main.py test-config --to tu_email@gmail.com

3. Listar correos encontrados:
   python main.py list --stats

4. Enviar correos usando destinatario del JSON:
   python main.py send

5. Enviar a destinatario específico:
   python main.py send --to destinatario@email.com

6. Enviar correos filtrados:
   python main.py send --lote lote_1 --days-back 30

7. Modo simulación:
   python main.py send --dry-run

NOTA: Los correos deben estar en la carpeta 'data/' del proyecto.
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Comandos disponibles")

    # Comando: create-config
    create_config_parser = subparsers.add_parser(
        "create-config", help="Crear archivo de configuración"
    )
    create_config_parser.add_argument(
        "--overwrite", action="store_true", help="Sobrescribir si existe"
    )

    # Comando: test-config
    test_config_parser = subparsers.add_parser(
        "test-config", help="Probar configuración"
    )
    test_config_parser.add_argument("--to", required=True, help="Email de prueba")

    # Comando: list
    list_parser = subparsers.add_parser("list", help="Listar correos encontrados")
    list_parser.add_argument("--lote", help="Filtrar por lote")
    list_parser.add_argument("--days-back", type=int, help="Días hacia atrás")
    list_parser.add_argument(
        "--stats", action="store_true", help="Mostrar estadísticas"
    )

    # Comando: send
    send_parser = subparsers.add_parser("send", help="Enviar correos")
    send_parser.add_argument(
        "--to",
        help="Email destinatario (opcional, se lee del JSON si no se especifica)",
    )
    send_parser.add_argument(
        "--to-name",
        help="Nombre del destinatario (opcional, se lee del JSON si no se especifica)",
    )
    send_parser.add_argument("--lote", help="Filtrar por lote")
    send_parser.add_argument("--days-back", type=int, help="Días hacia atrás")
    send_parser.add_argument("--dry-run", action="store_true", help="Simular envío")
    send_parser.add_argument(
        "--delay", type=float, default=1.0, help="Delay entre envíos (seg)"
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    try:
        if args.command == "create-config":
            system.create_config_command(overwrite=args.overwrite)
        elif args.command == "test-config":
            system.test_config_command(args.to)
        elif args.command == "list":
            system.list_emails_command(args.lote, args.days_back, args.stats)
        elif args.command == "send":
            system.send_emails_command(
                args.to,
                args.to_name,
                args.lote,
                args.days_back,
                args.dry_run,
                args.delay,
            )
    except KeyboardInterrupt:
        print("\n❌ Operación cancelada por el usuario")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error ejecutando comando: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
