#!/usr/bin/env python3
"""
Parser para procesar correos electrónicos desde archivos JSON y TXT.
"""

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Generator, List, Optional, Set

from email_models import EmailConfig, EmailData


class EmailParser:
    """Parser para procesar correos desde el sistema de archivos."""

    def __init__(self, base_directory: Path, logger: Optional[logging.Logger] = None):
        """
        Inicializa el parser de correos.

        Args:
            base_directory: Directorio base donde buscar los correos
            logger: Logger opcional para registrar actividades
        """
        self.base_directory = Path(base_directory)
        self.logger = logger or logging.getLogger(__name__)

        if not self.base_directory.exists():
            raise FileNotFoundError(f"Directorio base no existe: {base_directory}")

        if not self.base_directory.is_dir():
            raise NotADirectoryError(f"La ruta no es un directorio: {base_directory}")

    def find_email_directories(self) -> Generator[Path, None, None]:
        """
        Encuentra todos los directorios que contienen correos.

        Un directorio de correo debe contener al menos:
        - info_correo.json
        - cuerpo_correo.txt

        Yields:
            Path: Ruta a cada directorio de correo encontrado
        """
        self.logger.info(f"Buscando directorios de correo en: {self.base_directory}")

        count = 0
        for root, dirs, files in os.walk(self.base_directory):
            root_path = Path(root)

            # Verificar si este directorio contiene los archivos necesarios
            has_json = "info_correo.json" in files
            has_txt = "cuerpo_correo.txt" in files

            if has_json and has_txt:
                count += 1
                self.logger.debug(f"Directorio de correo encontrado: {root_path}")
                yield root_path

        self.logger.info(f"Total de directorios de correo encontrados: {count}")

    def parse_email_from_directory(self, email_dir: Path) -> Optional[EmailData]:
        """
        Parsea un correo desde un directorio específico.

        Args:
            email_dir: Directorio que contiene los archivos del correo

        Returns:
            EmailData: Datos del correo parseado, None si hay error
        """
        try:
            # Cargar datos del JSON
            json_file = email_dir / "info_correo.json"
            email_data = EmailData.from_json_file(json_file)

            # Cargar contenido del cuerpo
            email_data.load_body_content()

            # Validar adjuntos
            missing_attachments = email_data.validate_attachments()
            if missing_attachments:
                self.logger.warning(
                    f"Adjuntos faltantes en {email_dir}: {missing_attachments}"
                )

            self.logger.debug(f"Correo parseado exitosamente: {email_data}")
            return email_data

        except Exception as e:
            self.logger.error(f"Error al parsear correo en {email_dir}: {e}")
            return None

    def parse_all_emails(self) -> List[EmailData]:
        """
        Parsea todos los correos encontrados en el directorio base.

        Returns:
            List[EmailData]: Lista de todos los correos parseados exitosamente
        """
        self.logger.info("Iniciando parseo de todos los correos")

        emails = []
        error_count = 0

        for email_dir in self.find_email_directories():
            email_data = self.parse_email_from_directory(email_dir)
            if email_data:
                emails.append(email_data)
            else:
                error_count += 1

        self.logger.info(
            f"Parseo completado. Correos exitosos: {len(emails)}, "
            f"Errores: {error_count}"
        )

        return emails

    def filter_emails(
        self,
        emails: List[EmailData],
        lote: Optional[str] = None,
        fecha_desde: Optional[datetime] = None,
        fecha_hasta: Optional[datetime] = None,
        remitente: Optional[str] = None,
        asunto_contiene: Optional[str] = None,
    ) -> List[EmailData]:
        """
        Filtra correos basándose en criterios específicos.

        Args:
            emails: Lista de correos a filtrar
            lote: Filtrar por lote específico
            fecha_desde: Fecha mínima (inclusive)
            fecha_hasta: Fecha máxima (inclusive)
            remitente: Filtrar por remitente específico
            asunto_contiene: Filtrar asuntos que contengan este texto

        Returns:
            List[EmailData]: Lista de correos filtrados
        """
        filtered = emails.copy()
        original_count = len(filtered)

        if lote:
            filtered = [e for e in filtered if e.lote == lote]
            self.logger.debug(f"Filtro por lote '{lote}': {len(filtered)} correos")

        if fecha_desde:
            filtered = [e for e in filtered if e.fecha_recepcion >= fecha_desde]
            self.logger.debug(
                f"Filtro fecha desde {fecha_desde}: {len(filtered)} correos"
            )

        if fecha_hasta:
            filtered = [e for e in filtered if e.fecha_recepcion <= fecha_hasta]
            self.logger.debug(
                f"Filtro fecha hasta {fecha_hasta}: {len(filtered)} correos"
            )

        if remitente:
            filtered = [e for e in filtered if remitente.lower() in e.remitente.lower()]
            self.logger.debug(
                f"Filtro remitente '{remitente}': {len(filtered)} correos"
            )

        if asunto_contiene:
            filtered = [
                e for e in filtered if asunto_contiene.lower() in e.asunto.lower()
            ]
            self.logger.debug(
                f"Filtro asunto contiene '{asunto_contiene}': {len(filtered)} correos"
            )

        self.logger.info(
            f"Filtrado completado: {original_count} -> {len(filtered)} correos"
        )

        return filtered

    def get_statistics(self, emails: List[EmailData]) -> Dict[str, any]:
        """
        Genera estadísticas de los correos parseados.

        Args:
            emails: Lista de correos

        Returns:
            Dict: Diccionario con estadísticas
        """
        if not emails:
            return {
                "total": 0,
                "por_lote": {},
                "por_remitente": {},
                "fecha_mas_antigua": None,
                "fecha_mas_reciente": None,
                "total_adjuntos": 0,
            }

        # Estadísticas por lote
        por_lote = {}
        for email in emails:
            por_lote[email.lote] = por_lote.get(email.lote, 0) + 1

        # Estadísticas por remitente
        por_remitente = {}
        for email in emails:
            por_remitente[email.remitente] = por_remitente.get(email.remitente, 0) + 1

        # Fechas
        fechas = [email.fecha_recepcion for email in emails]
        fecha_mas_antigua = min(fechas)
        fecha_mas_reciente = max(fechas)

        # Total adjuntos
        total_adjuntos = sum(len(email.adjuntos) for email in emails)

        return {
            "total": len(emails),
            "por_lote": por_lote,
            "por_remitente": por_remitente,
            "fecha_mas_antigua": fecha_mas_antigua,
            "fecha_mas_reciente": fecha_mas_reciente,
            "total_adjuntos": total_adjuntos,
        }

    def validate_emails_for_sending(
        self, emails: List[EmailData]
    ) -> Dict[str, List[EmailData]]:
        """
        Valida correos para determinar cuáles están listos para envío.

        Args:
            emails: Lista de correos a validar

        Returns:
            Dict: Diccionario con 'ready' (listos) y 'with_issues' (con problemas)
        """
        ready = []
        with_issues = []

        for email in emails:
            issues = []

            # Verificar que tenga cuerpo
            if not email.cuerpo_html:
                issues.append("Sin contenido de cuerpo")

            # Verificar adjuntos
            missing_attachments = email.validate_attachments()
            if missing_attachments:
                issues.append(f"Adjuntos faltantes: {missing_attachments}")

            # Verificar asunto
            if not email.asunto or email.asunto.strip() == "":
                issues.append("Asunto vacío")

            if issues:
                self.logger.warning(f"Correo con problemas {email.id}: {issues}")
                with_issues.append(email)
            else:
                ready.append(email)

        self.logger.info(
            f"Validación completada: {len(ready)} listos, "
            f"{len(with_issues)} con problemas"
        )

        return {"ready": ready, "with_issues": with_issues}
