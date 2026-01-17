"""
Email notification backend.
"""

import os
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

from .base import NotificationBackend, Notification


class EmailNotificationBackend(NotificationBackend):
    """Email notification backend using SMTP."""
    
    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None,
        from_email: Optional[str] = None,
        to_emails: Optional[list[str]] = None,
        use_tls: bool = True,
    ):
        """
        Initialize email backend.
        
        Can be configured via constructor arguments or environment variables:
        - SMTP_HOST
        - SMTP_PORT
        - SMTP_USER
        - SMTP_PASSWORD
        - NOTIFICATION_FROM_EMAIL
        - NOTIFICATION_TO_EMAILS (comma-separated)
        """
        self.smtp_host = smtp_host or os.getenv("SMTP_HOST", "")
        self.smtp_port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
        self.smtp_user = smtp_user or os.getenv("SMTP_USER", "")
        self.smtp_password = smtp_password or os.getenv("SMTP_PASSWORD", "")
        self.from_email = from_email or os.getenv("NOTIFICATION_FROM_EMAIL", "")
        self.use_tls = use_tls
        
        # Parse to_emails from env if not provided
        if to_emails:
            self.to_emails = to_emails
        else:
            to_emails_str = os.getenv("NOTIFICATION_TO_EMAILS", "")
            self.to_emails = [e.strip() for e in to_emails_str.split(",") if e.strip()]
    
    @property
    def name(self) -> str:
        return "email"
    
    def is_configured(self) -> bool:
        """Check if all required settings are present."""
        return all([
            self.smtp_host,
            self.smtp_port,
            self.smtp_user,
            self.smtp_password,
            self.from_email,
            self.to_emails,
        ])
    
    async def send(self, notification: Notification) -> bool:
        """Send email notification."""
        if not self.is_configured():
            print("Email backend not configured")
            return False
        
        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"[{notification.level.value.upper()}] {notification.title}"
            msg["From"] = self.from_email
            msg["To"] = ", ".join(self.to_emails)
            
            # Add plain text and HTML versions
            text_part = MIMEText(notification.to_plain_text(), "plain")
            html_content = self._markdown_to_html(notification.to_markdown())
            html_part = MIMEText(html_content, "html")
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Send email
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls(context=context)
                server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.from_email, self.to_emails, msg.as_string())
            
            print(f"Email notification sent to {', '.join(self.to_emails)}")
            return True
            
        except Exception as e:
            print(f"Failed to send email notification: {e}")
            return False
    
    def _markdown_to_html(self, markdown: str) -> str:
        """Simple markdown to HTML conversion."""
        html = markdown
        
        # Headers
        html = html.replace("## ", "<h2>").replace("\n### ", "</h2>\n<h3>")
        
        # Bold
        import re
        html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
        
        # Line breaks
        html = html.replace("\n", "<br>\n")
        
        # Wrap in basic HTML
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px;">
        {html}
        </body>
        </html>
        """
