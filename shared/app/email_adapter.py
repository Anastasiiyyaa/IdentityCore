"""Email Adapter ACL (Anti-Corruption Layer) for Yandex SMTP."""
from abc import ABC, abstractmethod
from email.message import EmailMessage
import aiosmtplib
from shared.app.config import get_settings
from shared.app.exceptions import ValidationError


settings = get_settings()


class EmailAdapter(ABC):
    """Abstract base class for email adapters."""

    @abstractmethod
    async def send_verification_code(self, email: str, code: str) -> None:
        """Send verification code to email."""
        pass

    @abstractmethod
    async def send_password_reset(self, email: str, reset_link: str) -> None:
        """Send password reset link to email."""
        pass

    @abstractmethod
    async def send_password_changed_notification(self, email: str) -> None:
        """Send password changed notification to email."""
        pass


class YandexSMTPEmailAdapter(EmailAdapter):
    """Yandex SMTP implementation of EmailAdapter."""

    def __init__(self):
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.username = settings.smtp_user
        self.password = settings.smtp_password
        self.use_ssl = settings.smtp_use_ssl

    async def _send_email(self, to_email: str, subject: str, body: str) -> None:
        """Send email via Yandex SMTP."""
        message = EmailMessage()
        message["From"] = self.username
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(body, subtype="html")

        try:
            await aiosmtplib.send(
                message,
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                use_tls=self.use_ssl,
            )
        except aiosmtplib.SMTPException as e:
            raise ValidationError(f"Failed to send email: {str(e)}")

    async def send_verification_code(self, email: str, code: str) -> None:
        """Send verification code to email."""
        subject = "Email Verification - IdentityCore"
        body = f"""
        <html>
            <body>
                <h2>Email Verification</h2>
                <p>Your verification code is: <strong>{code}</strong></p>
                <p>This code will expire in 15 minutes.</p>
                <p>If you didn't request this, please ignore this email.</p>
            </body>
        </html>
        """
        await self._send_email(email, subject, body)

    async def send_password_reset(self, email: str, reset_link: str) -> None:
        """Send password reset link to email."""
        subject = "Password Reset - IdentityCore"
        body = f"""
        <html>
            <body>
                <h2>Password Reset Request</h2>
                <p>Click the link below to reset your password:</p>
                <p><a href="{reset_link}">{reset_link}</a></p>
                <p>This link will expire in 1 hour.</p>
                <p>If you didn't request this, please ignore this email.</p>
            </body>
        </html>
        """
        await self._send_email(email, subject, body)

    async def send_password_changed_notification(self, email: str) -> None:
        """Send password changed notification to email."""
        subject = "Password Changed - IdentityCore"
        body = """
        <html>
            <body>
                <h2>Password Changed Successfully</h2>
                <p>Your password has been changed.</p>
                <p>If you didn't make this change, please contact support immediately.</p>
            </body>
        </html>
        """
        await self._send_email(email, subject, body)


# Factory function for dependency injection
def get_email_adapter() -> EmailAdapter:
    """Get email adapter instance."""
    return YandexSMTPEmailAdapter()