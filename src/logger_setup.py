#!/usr/bin/env python3
"""
Configuración del sistema de logging para el envío de correos.
"""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Any, Dict, Optional


def setup_logger(
    name: str = "email_sender",
    log_file: Optional[Path] = None,
    log_level: str = "INFO",
    max_log_size_mb: int = 10,
    backup_count: int = 5,
    console_output: bool = True,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    Configura y retorna un logger con las características especificadas.

    Args:
        name: Nombre del logger
        log_file: Archivo de log (opcional)
        log_level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        max_log_size_mb: Tamaño máximo del archivo de log en MB
        backup_count: Número de archivos de respaldo a mantener
        console_output: Si mostrar logs en consola
        format_string: Formato personalizado para los logs

    Returns:
        logging.Logger: Logger configurado
    """

    # Crear logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))

    # Limpiar handlers existentes para evitar duplicados
    logger.handlers.clear()

    # Formato por defecto
    if format_string is None:
        format_string = (
            "%(asctime)s - %(name)s - %(levelname)s - "
            "%(filename)s:%(lineno)d - %(message)s"
        )

    formatter = logging.Formatter(format_string)

    # Handler para archivo si se especifica
    if log_file:
        # Crear directorio si no existe
        log_file.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=max_log_size_mb * 1024 * 1024,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(getattr(logging, log_level.upper()))
        logger.addHandler(file_handler)

    # Handler para consola
    if console_output:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        logger.addHandler(console_handler)

    return logger


def setup_logger_from_config(config_data: Dict[str, Any]) -> logging.Logger:
    """
    Configura el logger usando datos de configuración.

    Args:
        config_data: Diccionario con configuración

    Returns:
        logging.Logger: Logger configurado
    """
    logging_config = config_data.get("logging", {})

    log_file = None
    if "log_file" in logging_config:
        log_file = Path(logging_config["log_file"])

    return setup_logger(
        name="email_sender",
        log_file=log_file,
        log_level=logging_config.get("level", "INFO"),
        max_log_size_mb=logging_config.get("max_log_size_mb", 10),
        backup_count=logging_config.get("backup_count", 5),
        console_output=True,
    )


class LoggerMixin:
    """Mixin para agregar funcionalidad de logging a las clases."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._logger = None

    @property
    def logger(self) -> logging.Logger:
        """Obtiene el logger para esta clase."""
        if self._logger is None:
            self._logger = logging.getLogger(self.__class__.__name__)
        return self._logger

    def log_info(self, message: str, *args, **kwargs):
        """Registra un mensaje de información."""
        self.logger.info(message, *args, **kwargs)

    def log_warning(self, message: str, *args, **kwargs):
        """Registra un mensaje de advertencia."""
        self.logger.warning(message, *args, **kwargs)

    def log_error(self, message: str, *args, **kwargs):
        """Registra un mensaje de error."""
        self.logger.error(message, *args, **kwargs)

    def log_debug(self, message: str, *args, **kwargs):
        """Registra un mensaje de debug."""
        self.logger.debug(message, *args, **kwargs)


def log_execution_time(func):
    """Decorador para medir y registrar el tiempo de ejecución de funciones."""
    import functools
    import time

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)

        start_time = time.time()
        logger.debug(f"Iniciando ejecución de {func.__name__}")

        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.debug(
                f"Función {func.__name__} completada en {execution_time:.2f} segundos"
            )
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                f"Error en {func.__name__} después de {execution_time:.2f} segundos: {e}"
            )
            raise

    return wrapper


class ProgressLogger:
    """Clase para registrar el progreso de operaciones largas."""

    def __init__(
        self, logger: logging.Logger, total: int, description: str = "Progreso"
    ):
        """
        Inicializa el logger de progreso.

        Args:
            logger: Logger a usar
            total: Total de elementos a procesar
            description: Descripción de la operación
        """
        self.logger = logger
        self.total = total
        self.current = 0
        self.description = description
        self.last_logged_percent = -1

    def update(self, increment: int = 1):
        """
        Actualiza el progreso.

        Args:
            increment: Incremento al progreso actual
        """
        self.current += increment
        percent = int((self.current / self.total) * 100)

        # Log cada 10% o en el último elemento
        if percent >= self.last_logged_percent + 10 or self.current >= self.total:
            self.logger.info(
                f"{self.description}: {self.current}/{self.total} " f"({percent}%)"
            )
            self.last_logged_percent = percent

    def complete(self):
        """Marca la operación como completa."""
        self.logger.info(f"{self.description} completado: {self.total}/{self.total}")


# Configurar el logger principal del módulo
module_logger = logging.getLogger(__name__)
if not module_logger.handlers:
    # Solo configurar si no tiene handlers (evitar duplicados)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    )
    module_logger.addHandler(console_handler)
    module_logger.setLevel(logging.INFO)
