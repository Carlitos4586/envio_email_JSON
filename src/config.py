#!/usr/bin/env python3
"""
Sistema de configuración para el envío de correos electrónicos.
"""

import json
import logging
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from email_models import EmailConfig


class ConfigManager:
    """Gestor de configuración para el sistema de correos."""

    DEFAULT_CONFIG_FILE = "email_config.json"

    def __init__(self, config_file: Optional[Path] = None):
        """
        Inicializa el gestor de configuración.

        Args:
            config_file: Archivo de configuración opcional
        """
        self.config_file = config_file or Path(self.DEFAULT_CONFIG_FILE)
        self.logger = logging.getLogger(__name__)

    def create_default_config(self) -> Dict[str, Any]:
        """
        Crea un diccionario con la configuración por defecto.

        Returns:
            Dict: Configuración por defecto
        """
        return {
            "smtp": {
                "server": "smtp.gmail.com",
                "port": 587,
                "username": "tu_email@gmail.com",
                "password": "tu_password_o_app_password",
                "use_tls": True,
                "use_ssl": False,
                "timeout": 30,
            },
            "email": {
                "from_email": "tu_email@gmail.com",
                "from_name": "Tu Nombre",
                "max_attachment_size_mb": 25,
            },
            "sending": {"delay_between_sends": 1.0, "batch_size": 10},
            "filters": {"default_lote": None, "default_date_range_days": 30},
            "logging": {
                "level": "INFO",
                "log_file": "email_sender.log",
                "max_log_size_mb": 10,
                "backup_count": 5,
            },
        }

    def save_default_config(self, overwrite: bool = False) -> bool:
        """
        Guarda la configuración por defecto en un archivo.

        Args:
            overwrite: Si True, sobrescribe el archivo existente

        Returns:
            bool: True si se guardó exitosamente
        """
        if self.config_file.exists() and not overwrite:
            self.logger.warning(
                f"Archivo de configuración ya existe: {self.config_file}"
            )
            return False

        try:
            config_data = self.create_default_config()

            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=4, ensure_ascii=False)

            self.logger.info(
                f"Configuración por defecto guardada en: {self.config_file}"
            )
            return True

        except Exception as e:
            self.logger.error(f"Error guardando configuración: {e}")
            return False

    def load_config(self) -> Dict[str, Any]:
        """
        Carga la configuración desde el archivo.

        Returns:
            Dict: Configuración cargada

        Raises:
            FileNotFoundError: Si el archivo no existe
            json.JSONDecodeError: Si el JSON es inválido
        """
        if not self.config_file.exists():
            raise FileNotFoundError(
                f"Archivo de configuración no encontrado: {self.config_file}. "
                f"Usa 'create_config' para crear uno."
            )

        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                config_data = json.load(f)

            self.logger.info(f"Configuración cargada desde: {self.config_file}")
            return config_data

        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"Error al parsear configuración: {e}")

    def create_email_config(
        self, config_data: Optional[Dict[str, Any]] = None
    ) -> EmailConfig:
        """
        Crea una instancia de EmailConfig desde los datos de configuración.

        Args:
            config_data: Datos de configuración (opcional, se carga del archivo si no se proporciona)

        Returns:
            EmailConfig: Configuración de email
        """
        if config_data is None:
            config_data = self.load_config()

        smtp_config = config_data.get("smtp", {})
        email_config = config_data.get("email", {})

        # Validar configuraciones requeridas
        required_smtp = ["server", "port", "username", "password"]
        for field in required_smtp:
            if field not in smtp_config:
                raise ValueError(f"Campo SMTP requerido faltante: {field}")

        if "from_email" not in email_config:
            raise ValueError("Campo 'from_email' es requerido")

        return EmailConfig(
            smtp_server=smtp_config["server"],
            smtp_port=smtp_config["port"],
            username=smtp_config["username"],
            password=smtp_config["password"],
            use_tls=smtp_config.get("use_tls", True),
            use_ssl=smtp_config.get("use_ssl", False),
            from_email=email_config["from_email"],
            from_name=email_config.get("from_name"),
            timeout=smtp_config.get("timeout", 30),
            max_attachment_size_mb=email_config.get("max_attachment_size_mb", 25),
        )

    def load_from_environment(self) -> EmailConfig:
        """
        Carga la configuración desde variables de entorno.

        Variables esperadas:
        - EMAIL_SMTP_SERVER
        - EMAIL_SMTP_PORT
        - EMAIL_USERNAME
        - EMAIL_PASSWORD
        - EMAIL_FROM_EMAIL
        - EMAIL_FROM_NAME (opcional)
        - EMAIL_USE_TLS (opcional, default: True)
        - EMAIL_USE_SSL (opcional, default: False)

        Returns:
            EmailConfig: Configuración de email

        Raises:
            ValueError: Si faltan variables requeridas
        """
        required_vars = {
            "EMAIL_SMTP_SERVER": "smtp_server",
            "EMAIL_SMTP_PORT": "smtp_port",
            "EMAIL_USERNAME": "username",
            "EMAIL_PASSWORD": "password",
            "EMAIL_FROM_EMAIL": "from_email",
        }

        config_values = {}

        # Verificar variables requeridas
        for env_var, config_key in required_vars.items():
            value = os.getenv(env_var)
            if not value:
                raise ValueError(f"Variable de entorno requerida faltante: {env_var}")

            # Convertir puerto a int
            if config_key == "smtp_port":
                try:
                    value = int(value)
                except ValueError:
                    raise ValueError(f"Puerto SMTP inválido: {value}")

            config_values[config_key] = value

        # Variables opcionales
        config_values["from_name"] = os.getenv("EMAIL_FROM_NAME")
        config_values["use_tls"] = os.getenv("EMAIL_USE_TLS", "true").lower() == "true"
        config_values["use_ssl"] = os.getenv("EMAIL_USE_SSL", "false").lower() == "true"
        config_values["timeout"] = int(os.getenv("EMAIL_TIMEOUT", "30"))
        config_values["max_attachment_size_mb"] = int(
            os.getenv("EMAIL_MAX_ATTACHMENT_MB", "25")
        )

        return EmailConfig(**config_values)

    def validate_config(self, config: EmailConfig) -> List[str]:
        """
        Valida una configuración de email.

        Args:
            config: Configuración a validar

        Returns:
            List[str]: Lista de errores de validación (vacía si es válida)
        """
        errors = []

        # Validar servidor SMTP
        if not config.smtp_server:
            errors.append("Servidor SMTP no puede estar vacío")

        # Validar puerto
        if not isinstance(config.smtp_port, int) or config.smtp_port <= 0:
            errors.append("Puerto SMTP debe ser un número positivo")

        # Validar credenciales
        if not config.username:
            errors.append("Usuario no puede estar vacío")

        if not config.password:
            errors.append("Contraseña no puede estar vacía")

        # Validar email
        if not config.from_email or "@" not in config.from_email:
            errors.append("Dirección de email origen debe ser válida")

        # Validar configuraciones SSL/TLS
        if config.use_tls and config.use_ssl:
            errors.append("No se puede usar TLS y SSL simultáneamente")

        # Validar timeout
        if config.timeout <= 0:
            errors.append("Timeout debe ser mayor a 0")

        # Validar tamaño máximo de adjuntos
        if config.max_attachment_size_mb <= 0:
            errors.append("Tamaño máximo de adjuntos debe ser mayor a 0")

        return errors

    def get_common_smtp_configs(self) -> Dict[str, Dict[str, Any]]:
        """
        Retorna configuraciones comunes para diferentes proveedores de email.

        Returns:
            Dict: Configuraciones por proveedor
        """
        return {
            "gmail": {
                "server": "smtp.gmail.com",
                "port": 587,
                "use_tls": True,
                "use_ssl": False,
                "note": "Requiere App Password si 2FA está habilitado",
            },
            "outlook": {
                "server": "smtp.office365.com",
                "port": 587,
                "use_tls": True,
                "use_ssl": False,
                "note": "Funciona con cuentas de Outlook/Hotmail",
            },
            "yahoo": {
                "server": "smtp.mail.yahoo.com",
                "port": 587,
                "use_tls": True,
                "use_ssl": False,
                "note": "Requiere App Password",
            },
            "custom_tls": {
                "server": "tu-servidor-smtp.com",
                "port": 587,
                "use_tls": True,
                "use_ssl": False,
                "note": "Para servidores SMTP personalizados con TLS",
            },
            "custom_ssl": {
                "server": "tu-servidor-smtp.com",
                "port": 465,
                "use_tls": False,
                "use_ssl": True,
                "note": "Para servidores SMTP personalizados con SSL",
            },
        }
