from __future__ import annotations

import smtplib
from dataclasses import dataclass
from email.mime.text import MIMEText

import httpx


@dataclass
class AlertConfig:
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    discord_webhook_url: str | None = None
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_to: str | None = None


class AlertDispatcher:
    def __init__(self, config: AlertConfig):
        self.config = config

    async def send_telegram(self, message: str) -> None:
        if not self.config.telegram_bot_token or not self.config.telegram_chat_id:
            return
        url = f"https://api.telegram.org/bot{self.config.telegram_bot_token}/sendMessage"
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(url, json={"chat_id": self.config.telegram_chat_id, "text": message})

    async def send_discord(self, message: str) -> None:
        if not self.config.discord_webhook_url:
            return
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(self.config.discord_webhook_url, json={"content": message})

    async def send_email(self, subject: str, message: str) -> None:
        if not all([self.config.smtp_host, self.config.smtp_username, self.config.smtp_password, self.config.smtp_to]):
            return
        mime = MIMEText(message)
        mime["Subject"] = subject
        mime["From"] = self.config.smtp_username
        mime["To"] = self.config.smtp_to

        with smtplib.SMTP(self.config.smtp_host, self.config.smtp_port) as smtp:
            smtp.starttls()
            smtp.login(self.config.smtp_username, self.config.smtp_password)
            smtp.sendmail(self.config.smtp_username, [self.config.smtp_to], mime.as_string())
