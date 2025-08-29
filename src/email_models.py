#!/usr/bin/env python3
"""
Modelos de datos para el sistema de envío de correos electrónicos.
"""

import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class EmailData:
    """Clase que representa los datos de un correo electrónico."""

    # Datos del JSON
    id: str
    asunto: str
    remitente: str
    fecha_recepcion: datetime
    lote: str
    fecha_procesamiento: datetime
    carpeta: str
    carpeta_origen: str
    carpeta_id: str
    adjuntos: List[str]

    # Datos adicionales
    cuerpo_html: Optional[str] = None
    carpeta_local: Optional[Path] = None

    @classmethod
    def from_json_file(cls, json_path: Path) -> "EmailData":
        """
        Crea una instancia de EmailData desde un archivo JSON.

        Args:
            json_path: Ruta al archivo info_correo.json

        Returns:
            EmailData: Instancia con los datos del correo

        Raises:
            FileNotFoundError: Si el archivo no existe
            json.JSONDecodeError: Si el JSON es inválido
            ValueError: Si faltan campos requeridos
        """
        if not json_path.exists():
            raise FileNotFoundError(f"Archivo JSON no encontrado: {json_path}")

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"Error al parsear JSON {json_path}: {e}")

        # Validar campos requeridos
        required_fields = [
            "id",
            "asunto",
            "remitente",
            "fecha_recepcion",
            "lote",
            "fecha_procesamiento",
            "carpeta",
            "carpeta_origen",
            "carpeta_id",
            # "adjuntos" es opcional
        ]

        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise ValueError(f"Campos faltantes en JSON {json_path}: {missing_fields}")

        # Parsear fechas
        try:
            fecha_recepcion = datetime.fromisoformat(
                data["fecha_recepcion"].replace("Z", "+00:00")
            )
            fecha_procesamiento = datetime.fromisoformat(data["fecha_procesamiento"])
        except ValueError as e:
            raise ValueError(f"Error al parsear fechas en {json_path}: {e}")

        return cls(
            id=data["id"],
            asunto=data["asunto"].strip(),
            remitente=data["remitente"],
            fecha_recepcion=fecha_recepcion,
            lote=data["lote"],
            fecha_procesamiento=fecha_procesamiento,
            carpeta=data["carpeta"],
            carpeta_origen=data["carpeta_origen"],
            carpeta_id=data["carpeta_id"],
            adjuntos=data.get(
                "adjuntos", []
            ),  # Campo opcional, lista vacía por defecto
            carpeta_local=json_path.parent,
        )

    def load_body_content(self) -> str:
        """
        Carga el contenido del cuerpo del correo desde cuerpo_correo.txt
        Extrae solo el primer mensaje del hilo, removiendo respuestas anteriores.

        Returns:
            str: Contenido HTML del primer mensaje únicamente

        Raises:
            FileNotFoundError: Si el archivo de cuerpo no existe
        """
        if not self.carpeta_local:
            raise ValueError("carpeta_local no está definida")

        body_file = self.carpeta_local / "cuerpo_correo.txt"
        if not body_file.exists():
            raise FileNotFoundError(f"Archivo de cuerpo no encontrado: {body_file}")

        try:
            with open(body_file, "r", encoding="utf-8") as f:
                content = f.read()

            # Extraer solo el contenido HTML (después de la línea de separación)
            if "--------------------------------------------------" in content:
                parts = content.split(
                    "--------------------------------------------------", 1
                )
                if len(parts) > 1:
                    html_content = parts[1].strip()
                else:
                    html_content = content.strip()
            else:
                html_content = content.strip()

            # Extraer solo el primer mensaje del hilo
            self.cuerpo_html = self._extract_first_message(html_content)
            return self.cuerpo_html

        except UnicodeDecodeError:
            # Intentar con diferentes codificaciones
            for encoding in ["latin-1", "cp1252", "iso-8859-1"]:
                try:
                    with open(body_file, "r", encoding=encoding) as f:
                        content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise UnicodeDecodeError(
                    f"No se pudo decodificar el archivo: {body_file}"
                )

            # Procesar el contenido igual que antes
            if "--------------------------------------------------" in content:
                parts = content.split(
                    "--------------------------------------------------", 1
                )
                if len(parts) > 1:
                    html_content = parts[1].strip()
                else:
                    html_content = content.strip()
            else:
                html_content = content.strip()

            # Extraer solo el primer mensaje del hilo
            self.cuerpo_html = self._extract_first_message(html_content)
            return self.cuerpo_html

    def _extract_first_message(self, html_content: str) -> str:
        """
        Extrae solo el primer mensaje de un hilo de correo HTML.
        Corta en separadores comunes de respuestas/reenvíos.

        Args:
            html_content: Contenido HTML completo del correo

        Returns:
            str: Solo el primer mensaje del hilo
        """
        # Lista de separadores comunes ordenados por prioridad
        separadores = [
            # Separadores HTML de Outlook
            '<div id="divRplyFwdMsg"',
            '<div id="x_divRplyFwdMsg"',
            '<div id="ms-rtestate-read"',
            # Separadores de línea horizontal
            '<hr tabindex="-1"',
            '<hr style="',
            '<hr class="',
            # Patrones de headers en diferentes idiomas
            "<b>From:</b>",
            "<b>De:</b>",
            "<b>Enviado:</b>",
            "<b>Sent:</b>",
            "<b>To:</b>",
            "<b>Para:</b>",
            "<b>Subject:</b>",
            "<b>Asunto:</b>",
            # Headers sin bold
            "From:",
            "De:",
            "Enviado el:",
            "Sent:",
            "Para:",
            "To:",
            "Subject:",
            "Asunto:",
            # Separadores de texto plano
            "-----Original Message-----",
            "-----Mensaje original-----",
            "________________________________",
            # Patrones específicos de firma/separación
            "Obtener Outlook para",
            "Get Outlook for",
        ]

        # Buscar el primer separador que aparezca
        cut_position = len(html_content)  # Por defecto, todo el contenido
        found_separator = None

        for separador in separadores:
            pos = html_content.find(separador)
            if pos != -1 and pos < cut_position:
                cut_position = pos
                found_separator = separador

        # Cortar el contenido en la posición encontrada
        if cut_position < len(html_content):
            first_message = html_content[:cut_position].strip()

            # Log del corte realizado (para debugging)
            original_length = len(html_content)
            new_length = len(first_message)
            reduction = ((original_length - new_length) / original_length) * 100

            # Solo loggear si hay una reducción significativa
            if reduction > 10:  # Más del 10% de reducción
                print(
                    f"📄 Hilo cortado: {original_length} -> {new_length} chars "
                    f"({reduction:.1f}% reducido) usando '{found_separator}'"
                )
        else:
            # No se encontró ningún separador, usar todo el contenido
            first_message = html_content.strip()

        # Asegurar que tenemos un HTML válido mínimo
        if first_message and not first_message.strip().startswith("<"):
            # Si no parece HTML, envolverlo
            first_message = f"<div>{first_message}</div>"

        return first_message or "<div>Contenido no disponible</div>"

    def get_attachment_paths(self) -> List[Path]:
        """
        Obtiene las rutas completas de todos los adjuntos.

        Returns:
            List[Path]: Lista de rutas a los archivos adjuntos
        """
        if not self.carpeta_local:
            return []

        attachment_paths = []
        for attachment_name in self.adjuntos:
            attachment_path = self.carpeta_local / attachment_name
            if attachment_path.exists():
                attachment_paths.append(attachment_path)

        return attachment_paths

    def validate_attachments(self) -> List[str]:
        """
        Valida que todos los adjuntos existan.

        Returns:
            List[str]: Lista de adjuntos faltantes
        """
        missing_attachments = []
        if not self.carpeta_local:
            return self.adjuntos.copy()

        for attachment_name in self.adjuntos:
            attachment_path = self.carpeta_local / attachment_name
            if not attachment_path.exists():
                missing_attachments.append(attachment_name)

        return missing_attachments

    def __str__(self) -> str:
        """Representación string del objeto."""
        return f"EmailData(asunto='{self.asunto}', remitente='{self.remitente}', adjuntos={len(self.adjuntos)})"

    def __repr__(self) -> str:
        """Representación detallada del objeto."""
        return (
            f"EmailData(id='{self.id}', asunto='{self.asunto}', "
            f"remitente='{self.remitente}', fecha_recepcion='{self.fecha_recepcion}', "
            f"lote='{self.lote}', adjuntos={self.adjuntos})"
        )


@dataclass
class EmailConfig:
    """Configuración para el envío de correos."""

    # Configuración SMTP
    smtp_server: str
    smtp_port: int
    username: str
    password: str

    # Configuración del correo
    from_email: str

    # Configuraciones con valores por defecto
    use_tls: bool = True
    use_ssl: bool = False
    from_name: Optional[str] = None
    timeout: int = 30
    max_attachment_size_mb: int = 25

    def __post_init__(self):
        """Validaciones post-inicialización."""
        if self.use_tls and self.use_ssl:
            raise ValueError("No se pueden usar TLS y SSL simultáneamente")

        if self.smtp_port not in [25, 465, 587, 993, 995]:
            print(f"Advertencia: Puerto SMTP inusual: {self.smtp_port}")

        if not self.from_email or "@" not in self.from_email:
            raise ValueError("from_email debe ser una dirección de email válida")
