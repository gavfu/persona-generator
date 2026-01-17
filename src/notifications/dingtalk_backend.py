"""
DingTalk notification backend.
"""

import os
import json
import hashlib
import hmac
import base64
import time
import urllib.parse
from typing import Optional

import httpx

from .base import NotificationBackend, Notification


class DingTalkNotificationBackend(NotificationBackend):
    """DingTalk robot webhook notification backend."""
    
    def __init__(
        self,
        webhook_url: Optional[str] = None,
        secret: Optional[str] = None,
    ):
        """
        Initialize DingTalk backend.
        
        Can be configured via constructor arguments or environment variables:
        - DINGTALK_WEBHOOK_URL: The webhook URL for the DingTalk robot
        - DINGTALK_SECRET: Optional secret for signed requests
        """
        self.webhook_url = webhook_url or os.getenv("DINGTALK_WEBHOOK_URL", "")
        self.secret = secret or os.getenv("DINGTALK_SECRET", "")
    
    @property
    def name(self) -> str:
        return "dingtalk"
    
    def is_configured(self) -> bool:
        """Check if webhook URL is configured."""
        return bool(self.webhook_url)
    
    def _generate_sign(self) -> tuple[str, str]:
        """Generate timestamp and signature for signed requests."""
        timestamp = str(round(time.time() * 1000))
        
        if not self.secret:
            return timestamp, ""
        
        string_to_sign = f"{timestamp}\n{self.secret}"
        hmac_code = hmac.new(
            self.secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        
        return timestamp, sign
    
    def _get_signed_url(self) -> str:
        """Get webhook URL with signature if secret is configured."""
        if not self.secret:
            return self.webhook_url
        
        timestamp, sign = self._generate_sign()
        separator = "&" if "?" in self.webhook_url else "?"
        return f"{self.webhook_url}{separator}timestamp={timestamp}&sign={sign}"
    
    async def send(self, notification: Notification) -> bool:
        """Send DingTalk markdown notification."""
        if not self.is_configured():
            print("DingTalk backend not configured")
            return False
        
        try:
            # Prepare markdown message
            markdown_content = notification.to_markdown()
            
            payload = {
                "msgtype": "markdown",
                "markdown": {
                    "title": notification.title,
                    "text": markdown_content
                }
            }
            
            url = self._get_signed_url()
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                
                result = response.json()
                
                if result.get("errcode") == 0:
                    print("DingTalk notification sent successfully")
                    return True
                else:
                    print(f"DingTalk error: {result.get('errmsg', 'Unknown error')}")
                    return False
                    
        except Exception as e:
            print(f"Failed to send DingTalk notification: {e}")
            return False
    
    async def send_text(self, content: str, at_mobiles: Optional[list[str]] = None, at_all: bool = False) -> bool:
        """Send plain text message (alternative to markdown)."""
        if not self.is_configured():
            print("DingTalk backend not configured")
            return False
        
        try:
            payload = {
                "msgtype": "text",
                "text": {
                    "content": content
                },
                "at": {
                    "atMobiles": at_mobiles or [],
                    "isAtAll": at_all
                }
            }
            
            url = self._get_signed_url()
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                
                result = response.json()
                return result.get("errcode") == 0
                
        except Exception as e:
            print(f"Failed to send DingTalk text: {e}")
            return False
