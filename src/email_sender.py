#!/usr/bin/env python3
"""
Módulo para el envío de correos electrónicos usando SMTP.
"""

import logging
import mimetypes
import os
import smtplib
from datetime import datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from pathlib import Path
from typing import Dict, List, Optional, Union

from email_models import EmailConfig, EmailData


class EmailSendingError(Exception):
    """Excepción personalizada para errores de envío de correos."""

    pass


class EmailSender:
    """Clase para enviar correos electrónicos usando SMTP."""

    def __init__(self, config: EmailConfig, logger: Optional[logging.Logger] = None):
        """
        Inicializa el sender con la configuración proporcionada.

        Args:
            config: Configuración de email y SMTP
            logger: Logger opcional para registrar actividades
        """
        self.config = config
        self.logger = logger or logging.getLogger(__name__)

        # Validar configuración
        self._validate_config()

    def _validate_config(self) -> None:
        """Valida que la configuración sea correcta."""
        if not self.config.smtp_server:
            raise ValueError("smtp_server es requerido")

        if not self.config.username:
            raise ValueError("username es requerido")

        if not self.config.password:
            raise ValueError("password es requerido")

        if not self.config.from_email or "@" not in self.config.from_email:
            raise ValueError("from_email debe ser una dirección válida")

    def test_connection(self) -> bool:
        """
        Prueba la conexión SMTP.

        Returns:
            bool: True si la conexión es exitosa

        Raises:
            EmailSendingError: Si no se puede conectar
        """
        try:
            self.logger.info("Probando conexión SMTP...")

            with self._create_smtp_connection() as server:
                self.logger.info("Conexión SMTP exitosa")
                return True

        except Exception as e:
            error_msg = f"Error en conexión SMTP: {e}"
            self.logger.error(error_msg)
            raise EmailSendingError(error_msg) from e

    def _create_smtp_connection(self) -> smtplib.SMTP:
        """
        Crea y configura una conexión SMTP.

        Returns:
            smtplib.SMTP: Conexión SMTP configurada
        """
        if self.config.use_ssl:
            server = smtplib.SMTP_SSL(
                self.config.smtp_server,
                self.config.smtp_port,
                timeout=self.config.timeout,
            )
        else:
            server = smtplib.SMTP(
                self.config.smtp_server,
                self.config.smtp_port,
                timeout=self.config.timeout,
            )

            if self.config.use_tls:
                server.starttls()

        server.login(self.config.username, self.config.password)
        return server

    def send_email(
        self,
        email_data: EmailData,
        to_email: str,
        to_name: Optional[str] = None,
        reply_to: Optional[str] = None,
    ) -> bool:
        """
        Envía un correo electrónico.

        Args:
            email_data: Datos del correo a enviar
            to_email: Dirección del destinatario
            to_name: Nombre del destinatario (opcional)
            reply_to: Dirección para responder (opcional)

        Returns:
            bool: True si el envío fue exitoso

        Raises:
            EmailSendingError: Si ocurre un error en el envío
        """
        try:
            self.logger.info(f"Enviando correo: {email_data.asunto} -> {to_email}")

            # Crear mensaje
            msg = self._create_message(email_data, to_email, to_name, reply_to)

            # Adjuntar archivos
            self._attach_files(msg, email_data)

            # Enviar
            with self._create_smtp_connection() as server:
                server.send_message(msg)

            self.logger.info(f"Correo enviado exitosamente a {to_email}")
            return True

        except Exception as e:
            error_msg = f"Error enviando correo a {to_email}: {e}"
            self.logger.error(error_msg)
            raise EmailSendingError(error_msg) from e

    def _create_message(
        self,
        email_data: EmailData,
        to_email: str,
        to_name: Optional[str],
        reply_to: Optional[str],
    ) -> MIMEMultipart:
        """
        Crea el mensaje de correo electrónico.

        Args:
            email_data: Datos del correo
            to_email: Email del destinatario
            to_name: Nombre del destinatario
            reply_to: Email para responder

        Returns:
            MIMEMultipart: Mensaje de correo configurado
        """
        msg = MIMEMultipart()

        # Configurar headers
        from_name = self.config.from_name or self.config.from_email
        msg["From"] = formataddr((from_name, self.config.from_email))

        if to_name:
            msg["To"] = formataddr((to_name, to_email))
        else:
            msg["To"] = to_email

        msg["Subject"] = email_data.asunto

        if reply_to:
            msg["Reply-To"] = reply_to

        # Headers adicionales
        msg["Date"] = datetime.now().strftime("%a, %d %b %Y %H:%M:%S %z")
        msg["Message-ID"] = f"<{datetime.now().timestamp()}@{self.config.smtp_server}>"

        # Agregar cuerpo HTML
        if email_data.cuerpo_html:
            body = MIMEText(email_data.cuerpo_html, "html", "utf-8")
            msg.attach(body)
        else:
            # Crear un cuerpo básico si no hay contenido
            default_body = (
                f"<html><body><p>Asunto: {email_data.asunto}</p></body></html>"
            )
            body = MIMEText(default_body, "html", "utf-8")
            msg.attach(body)

        return msg

    def _attach_files(self, msg: MIMEMultipart, email_data: EmailData) -> None:
        """
        Adjunta archivos al mensaje de correo.

        Args:
            msg: Mensaje de correo
            email_data: Datos del correo con información de adjuntos
        """
        attachment_paths = email_data.get_attachment_paths()

        for file_path in attachment_paths:
            try:
                # Verificar tamaño del archivo
                file_size_mb = file_path.stat().st_size / (1024 * 1024)
                if file_size_mb > self.config.max_attachment_size_mb:
                    self.logger.warning(
                        f"Archivo {file_path.name} ({file_size_mb:.1f}MB) excede "
                        f"el tamaño máximo ({self.config.max_attachment_size_mb}MB). "
                        f"Saltando."
                    )
                    continue

                # Determinar tipo MIME basándose en la extensión
                mime_type, _ = mimetypes.guess_type(file_path)
                if mime_type is None:
                    # Fallback para archivos desconocidos
                    main_type, sub_type = "application", "octet-stream"
                else:
                    main_type, sub_type = mime_type.split("/", 1)

                # Leer y adjuntar archivo
                with open(file_path, "rb") as attachment:
                    part = MIMEBase(main_type, sub_type)
                    part.set_payload(attachment.read())

                encoders.encode_base64(part)

                part.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{file_path.name}"',
                )

                msg.attach(part)

                self.logger.debug(f"Archivo adjuntado: {file_path.name}")

            except Exception as e:
                self.logger.error(f"Error adjuntando archivo {file_path}: {e}")
                # Continuar con otros adjuntos
                continue

    def send_multiple_emails(
        self,
        emails: List[EmailData],
        to_email: str,
        to_name: Optional[str] = None,
        reply_to: Optional[str] = None,
        delay_between_sends: float = 1.0,
    ) -> Dict[str, List[EmailData]]:
        """
        Envía múltiples correos electrónicos.

        Args:
            emails: Lista de correos a enviar
            to_email: Dirección del destinatario
            to_name: Nombre del destinatario
            reply_to: Dirección para responder
            delay_between_sends: Delay en segundos entre envíos

        Returns:
            Dict: Diccionario con 'successful' y 'failed'
        """
        import time

        successful = []
        failed = []

        self.logger.info(
            f"Iniciando envío masivo de {len(emails)} correos a {to_email}"
        )

        for i, email in enumerate(emails, 1):
            try:
                self.logger.info(f"Enviando correo {i}/{len(emails)}: {email.asunto}")

                success = self.send_email(email, to_email, to_name, reply_to)
                if success:
                    successful.append(email)
                else:
                    failed.append(email)

                # Delay entre envíos para evitar ser marcado como spam
                if i < len(emails) and delay_between_sends > 0:
                    time.sleep(delay_between_sends)

            except EmailSendingError as e:
                self.logger.error(f"Error enviando correo {i}: {e}")
                failed.append(email)
                continue

        self.logger.info(
            f"Envío masivo completado: {len(successful)} exitosos, "
            f"{len(failed)} fallidos"
        )

        return {"successful": successful, "failed": failed}

    def send_test_email(self, to_email: str, to_name: Optional[str] = None) -> bool:
        """
        Envía un correo de prueba.

        Args:
            to_email: Dirección del destinatario
            to_name: Nombre del destinatario

        Returns:
            bool: True si el envío fue exitoso
        """
        try:
            msg = MIMEMultipart()

            # Configurar headers
            from_name = self.config.from_name or self.config.from_email
            msg["From"] = formataddr((from_name, self.config.from_email))

            if to_name:
                msg["To"] = formataddr((to_name, to_email))
            else:
                msg["To"] = to_email

            msg["Subject"] = "Prueba de configuración - Sistema de envío de correos"

            # Cuerpo del correo de prueba
            test_body = """
            <html>
            <body>
                <h2>Prueba de Configuración</h2>
                <p>Este es un correo de prueba para verificar la configuración del sistema de envío de correos.</p>
                <p><strong>Detalles de la configuración:</strong></p>
                <ul>
                    <li>Servidor SMTP: {smtp_server}:{smtp_port}</li>
                    <li>Usuario: {username}</li>
                    <li>TLS: {use_tls}</li>
                    <li>SSL: {use_ssl}</li>
                </ul>
                <p>Si recibió este correo, la configuración está funcionando correctamente.</p>
                <p>Fecha y hora: {datetime}</p>
            </body>
            </html>
            """.format(
                smtp_server=self.config.smtp_server,
                smtp_port=self.config.smtp_port,
                username=self.config.username,
                use_tls=self.config.use_tls,
                use_ssl=self.config.use_ssl,
                datetime=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            )

            body = MIMEText(test_body, "html", "utf-8")
            msg.attach(body)

            # Enviar
            with self._create_smtp_connection() as server:
                server.send_message(msg)

            self.logger.info(f"Correo de prueba enviado exitosamente a {to_email}")
            return True

        except Exception as e:
            error_msg = f"Error enviando correo de prueba a {to_email}: {e}"
            self.logger.error(error_msg)
            raise EmailSendingError(error_msg) from e
