"""
Notification module for persona-generator.
Supports extensible notification backends.
"""

from .base import NotificationBackend, NotificationManager, NotificationLevel, Notification
from .email_backend import EmailNotificationBackend
from .dingtalk_backend import DingTalkNotificationBackend

__all__ = [
    "NotificationBackend",
    "NotificationManager",
    "NotificationLevel",
    "Notification",
    "EmailNotificationBackend",
    "DingTalkNotificationBackend",
]
