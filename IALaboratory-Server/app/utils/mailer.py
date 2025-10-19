# app/utils/mailer.py
from __future__ import annotations

from typing import Iterable, Optional

from flask import current_app
from flask_mail import Message

from app.extensions import mail


def send_mail(
    subject: str,
    recipients: Iterable[str],
    body_text: str,
    body_html: Optional[str] = None,
    sender: Optional[str] = None,
) -> None:
    """
    Envoi un email via Flask-Mail.
    Configure dans config.py :
        MAIL_SERVER, MAIL_PORT, MAIL_USE_TLS/SSL, MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER
    """
    msg = Message(
        subject=subject,
        recipients=list(recipients),
        sender=sender or current_app.config.get("MAIL_DEFAULT_SENDER"),
        body=body_text,
        html=body_html,
    )
    try:
        mail.send(msg)
    except Exception:
        current_app.logger.exception("Erreur d'envoi email")


def send_password_reset(to_email: str, reset_link: str, code: str = None) -> None:
    subject = "Réinitialisation de votre mot de passe - IA Laboratory"
    
    if code:
        text = f"""Bonjour,

Vous avez demandé la réinitialisation de votre mot de passe pour votre compte IA Laboratory.

Code de vérification : {code}

Ce code est valide pendant 1 heure.

Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.

Cordialement,
L'équipe IA Laboratory"""
        
        html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #4F46E5;">Réinitialisation de votre mot de passe</h2>
            <p>Bonjour,</p>
            <p>Vous avez demandé la réinitialisation de votre mot de passe pour votre compte <strong>IA Laboratory</strong>.</p>
            
            <div style="background-color: #F3F4F6; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0;">
                <h3 style="color: #1F2937; margin: 0;">Code de vérification</h3>
                <p style="font-size: 32px; font-weight: bold; color: #4F46E5; margin: 10px 0; letter-spacing: 5px;">{code}</p>
            </div>
            
            <p style="color: #6B7280; font-size: 14px;">Ce code est valide pendant <strong>1 heure</strong>.</p>
            
            <p style="color: #EF4444; font-size: 14px;">Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.</p>
            
            <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 30px 0;">
            <p style="color: #6B7280; font-size: 12px;">
                Cordialement,<br>
                L'équipe IA Laboratory
            </p>
        </div>
        """
    else:
        text = f"Bonjour,\n\nCliquez sur ce lien pour réinitialiser votre mot de passe : {reset_link}\n\nSi vous n'êtes pas à l'origine de cette demande, ignorez cet email."
        html = f"""
        <p>Bonjour,</p>
        <p>Cliquez sur ce lien pour réinitialiser votre mot de passe :</p>
        <p><a href="{reset_link}" target="_blank">{reset_link}</a></p>
        <p>Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.</p>
        """
    
    send_mail(subject, [to_email], text, html)


def send_generic_notification(to_email: str, title: str, message: str) -> None:
    subject = f"[Notification] {title}"
    text = f"{message}"
    html = f"<p>{message}</p>"
    send_mail(subject, [to_email], text, html)
