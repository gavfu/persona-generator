"""
Base notification classes and interfaces.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class NotificationLevel(Enum):
    """Notification severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Notification:
    """Notification data structure."""
    title: str
    message: str
    level: NotificationLevel = NotificationLevel.INFO
    timestamp: datetime = None
    metadata: Optional[dict] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()
        if self.metadata is None:
            self.metadata = {}
    
    def to_markdown(self) -> str:
        """Convert notification to markdown format."""
        level_emoji = {
            NotificationLevel.INFO: "ℹ️",
            NotificationLevel.WARNING: "⚠️",
            NotificationLevel.ERROR: "❌",
            NotificationLevel.CRITICAL: "🚨",
        }
        
        emoji = level_emoji.get(self.level, "📢")
        
        md = f"## {emoji} {self.title}\n\n"
        md += f"**Level:** {self.level.value}\n\n"
        md += f"**Time:** {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        md += f"### Message\n\n{self.message}\n"
        
        if self.metadata:
            md += "\n### Details\n\n"
            for key, value in self.metadata.items():
                md += f"- **{key}:** {value}\n"
        
        return md
    
    def to_plain_text(self) -> str:
        """Convert notification to plain text format."""
        text = f"[{self.level.value.upper()}] {self.title}\n"
        text += f"Time: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}\n"
        text += f"\n{self.message}\n"
        
        if self.metadata:
            text += "\nDetails:\n"
            for key, value in self.metadata.items():
                text += f"  {key}: {value}\n"
        
        return text


class NotificationBackend(ABC):
    """Abstract base class for notification backends."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the backend name."""
        pass
    
    @abstractmethod
    def is_configured(self) -> bool:
        """Check if the backend is properly configured."""
        pass
    
    @abstractmethod
    async def send(self, notification: Notification) -> bool:
        """
        Send a notification.
        
        Args:
            notification: The notification to send.
            
        Returns:
            True if sent successfully, False otherwise.
        """
        pass


class NotificationManager:
    """
    Manager for multiple notification backends.
    Allows sending notifications to multiple channels simultaneously.
    """
    
    def __init__(self):
        self._backends: list[NotificationBackend] = []
    
    def register_backend(self, backend: NotificationBackend) -> "NotificationManager":
        """Register a notification backend."""
        if backend.is_configured():
            self._backends.append(backend)
            print(f"Registered notification backend: {backend.name}")
        else:
            print(f"Skipped unconfigured backend: {backend.name}")
        return self
    
    def get_backends(self) -> list[NotificationBackend]:
        """Get all registered backends."""
        return self._backends.copy()
    
    async def send(self, notification: Notification) -> dict[str, bool]:
        """
        Send notification to all registered backends.
        
        Returns:
            Dictionary mapping backend names to success status.
        """
        results = {}
        
        for backend in self._backends:
            try:
                success = await backend.send(notification)
                results[backend.name] = success
            except Exception as e:
                print(f"Error sending via {backend.name}: {e}")
                results[backend.name] = False
        
        return results
    
    async def send_error(
        self,
        title: str,
        message: str,
        metadata: Optional[dict] = None
    ) -> dict[str, bool]:
        """Convenience method to send error notification."""
        notification = Notification(
            title=title,
            message=message,
            level=NotificationLevel.ERROR,
            metadata=metadata
        )
        return await self.send(notification)
    
    async def send_warning(
        self,
        title: str,
        message: str,
        metadata: Optional[dict] = None
    ) -> dict[str, bool]:
        """Convenience method to send warning notification."""
        notification = Notification(
            title=title,
            message=message,
            level=NotificationLevel.WARNING,
            metadata=metadata
        )
        return await self.send(notification)
    
    async def send_info(
        self,
        title: str,
        message: str,
        metadata: Optional[dict] = None
    ) -> dict[str, bool]:
        """Convenience method to send info notification."""
        notification = Notification(
            title=title,
            message=message,
            level=NotificationLevel.INFO,
            metadata=metadata
        )
        return await self.send(notification)
