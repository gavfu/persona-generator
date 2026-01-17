"""
Outlook email registration using browser-use.
"""

import asyncio
import secrets
import string
from datetime import datetime
from typing import Optional

from browser_use import Agent, Browser, Tools, ActionResult, ChatBrowserUse
from dotenv import load_dotenv

from src.models import Account, Outlook, Database
from src.notifications import (
    NotificationManager,
    NotificationLevel,
    Notification,
    EmailNotificationBackend,
    DingTalkNotificationBackend,
)

load_dotenv()


def generate_password(length: int = 16) -> str:
    """Generate a secure random password."""
    # Ensure at least one of each required character type
    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    digits = string.digits
    special = "!@#$%^&*"
    
    password = [
        secrets.choice(lowercase),
        secrets.choice(uppercase),
        secrets.choice(digits),
        secrets.choice(special),
    ]
    
    # Fill the rest with random characters
    all_chars = lowercase + uppercase + digits + special
    password.extend(secrets.choice(all_chars) for _ in range(length - 4))
    
    # Shuffle the password
    password_list = list(password)
    secrets.SystemRandom().shuffle(password_list)
    
    return ''.join(password_list)


def generate_email_variants(base_username: str) -> list[str]:
    """Generate email variants if the base email is taken."""
    import random
    
    variants = [
        f"{base_username}",
        f"{base_username}{random.randint(1, 99)}",
        f"{base_username}_{random.randint(100, 999)}",
        f"{base_username}.{random.randint(1, 9)}",
    ]
    
    return variants


class OutlookRegistration:
    """Handles Outlook email registration automation."""
    
    SIGNUP_URL = "https://signup.live.com/signup?mkt=EN-US"
    
    def __init__(
        self,
        cdp_url: str,
        notification_manager: Optional[NotificationManager] = None,
        max_retries: int = 3,
        step_timeout: int = 180,
    ):
        """
        Initialize Outlook registration handler.
        
        Args:
            cdp_url: CDP URL for connecting to BitBrowser
            notification_manager: Optional notification manager for alerts
            max_retries: Maximum retries for failed registrations
            step_timeout: Timeout in seconds for each step
        """
        self.cdp_url = cdp_url
        self.notification_manager = notification_manager or self._create_default_notification_manager()
        self.max_retries = max_retries
        self.step_timeout = step_timeout
        self.db = Database.get_instance()
        self.browser: Optional[Browser] = None
    
    def _create_default_notification_manager(self) -> NotificationManager:
        """Create notification manager with default backends."""
        manager = NotificationManager()
        manager.register_backend(EmailNotificationBackend())
        manager.register_backend(DingTalkNotificationBackend())
        return manager
    
    async def connect_browser(self) -> Browser:
        """Connect to BitBrowser via CDP."""
        self.browser = Browser(cdp_url=self.cdp_url)
        await self.browser.start()
        return self.browser
    
    async def close_browser(self):
        """Close browser connection."""
        if self.browser:
            await self.browser.close()
            self.browser = None
    
    def _create_registration_task(self, account: Account, outlook: Outlook) -> str:
        """Create the task description for the agent."""
        
        birthday_str = outlook.birthday.strftime("%m/%d/%Y") if outlook.birthday else "01/15/1995"
        birth_month = outlook.birthday.strftime("%B") if outlook.birthday else "January"
        birth_day = outlook.birthday.day if outlook.birthday else 15
        birth_year = outlook.birthday.year if outlook.birthday else 1995
        
        task = f"""
You are registering a new Outlook email account. Follow these steps carefully:

1. Navigate to {self.SIGNUP_URL}

2. On the "Create account" page:
   - Look for the email input field
   - Enter the email username: {outlook.email.replace('@outlook.com', '')}
   - Click "Next" button

3. If the email is already taken:
   - Try adding numbers to the username (like {outlook.email.replace('@outlook.com', '')}1 or {outlook.email.replace('@outlook.com', '')}123)
   - Remember the final email you used
   - Click "Next" button

4. Create a password:
   - Enter the password: {outlook.password}
   - Click "Next" button

5. Enter your name:
   - First name: {outlook.first_name}
   - Last name: {outlook.last_name}
   - Click "Next" button

6. Enter birthday and region:
   - Country/Region: {outlook.country or 'United States'}
   - Birth month: {birth_month}
   - Birth day: {birth_day}
   - Birth year: {birth_year}
   - Click "Next" button

7. Handle CAPTCHA if presented:
   - If you see a CAPTCHA or puzzle, try to solve it
   - If you cannot solve it, report "CAPTCHA_REQUIRED" and stop

8. Handle phone/email verification if requested:
   - If asked to add phone number, look for "I want to use a different email address" or skip option
   - Try to skip or use alternative verification if possible
   - If verification is mandatory and cannot be bypassed, report "VERIFICATION_REQUIRED" and stop

9. Complete the registration:
   - Follow any additional prompts to complete setup
   - If you reach the Outlook inbox or welcome page, the registration is successful

10. Final verification:
    - Confirm the final email address that was registered
    - Report "SUCCESS" with the final email address

IMPORTANT:
- If stuck at any step for more than 30 seconds, report the issue
- If registration fails, report "FAILED" with the reason
- Always report the final email address used (it might be different from the original if taken)
- Be patient with page loads, Microsoft pages can be slow

Report format at the end:
- SUCCESS: [final_email_address] - if registration completed
- FAILED: [reason] - if registration failed
- CAPTCHA_REQUIRED - if CAPTCHA cannot be solved
- VERIFICATION_REQUIRED - if phone/email verification required
"""
        return task
    
    def _prepare_outlook_record(self, account: Account) -> Outlook:
        """Prepare Outlook record with generated data."""
        outlook = Outlook(
            account_id=account.id,
            email=account.generate_outlook_email(),
            password=generate_password(),
            first_name=account.get_first_name(),
            last_name=account.get_last_name() or account.get_first_name(),
            birthday=account.birthday,
            country="United States",
            registration_status="pending"
        )
        outlook.save(self.db)
        return outlook
    
    async def register_account(self, account: Account) -> Outlook:
        """
        Register Outlook email for an account.
        
        Args:
            account: Account to register email for
            
        Returns:
            Outlook record with registration result
        """
        # Prepare outlook record
        outlook = self._prepare_outlook_record(account)
        
        print(f"\n{'='*60}")
        print(f"Registering Outlook for: {account.account_name}")
        print(f"Email: {outlook.email}")
        print(f"{'='*60}\n")
        
        try:
            # Connect to browser if not connected
            if not self.browser:
                await self.connect_browser()
            
            # Create tools for the agent
            tools = Tools()
            
            # Add custom action to report status
            @tools.action(description='Report registration status and final result')
            async def report_status(status: str, final_email: str = "", error_message: str = "") -> ActionResult:
                """Report the registration status."""
                nonlocal outlook
                
                if status == "SUCCESS":
                    # Update email if it changed
                    if final_email and final_email != outlook.email:
                        outlook.email = final_email
                    outlook.mark_success(self.db)
                    return ActionResult(
                        extracted_content=f"Registration successful: {outlook.email}",
                        is_done=True
                    )
                elif status == "FAILED":
                    outlook.mark_failed(error_message or "Unknown error", self.db)
                    return ActionResult(
                        extracted_content=f"Registration failed: {error_message}",
                        is_done=True
                    )
                elif status in ["CAPTCHA_REQUIRED", "VERIFICATION_REQUIRED"]:
                    outlook.mark_blocked(status, self.db)
                    return ActionResult(
                        extracted_content=f"Registration blocked: {status}",
                        is_done=True
                    )
                else:
                    return ActionResult(
                        extracted_content=f"Unknown status: {status}",
                        error="Invalid status reported"
                    )
            
            # Create the agent
            llm = ChatBrowserUse()
            task = self._create_registration_task(account, outlook)
            
            agent = Agent(
                task=task,
                llm=llm,
                browser=self.browser,
                tools=tools,
                use_vision=True,
                max_actions_per_step=3,
                max_failures=self.max_retries,
                step_timeout=self.step_timeout,
            )
            
            # Run the agent
            history = await agent.run(max_steps=50)
            
            # Check results
            if history.is_done():
                final_result = history.final_result()
                print(f"\nAgent completed. Result: {final_result}")
                
                # Parse result if not already handled by report_status
                if outlook.registration_status == "pending":
                    if "SUCCESS" in str(final_result).upper():
                        outlook.mark_success(self.db)
                    else:
                        outlook.mark_failed(str(final_result), self.db)
            else:
                # Agent didn't complete
                errors = history.errors()
                error_msg = "; ".join([str(e) for e in errors if e]) or "Agent did not complete"
                outlook.mark_failed(error_msg, self.db)
            
            # Send notification if not successful
            if outlook.registration_status != "success":
                await self._send_failure_notification(account, outlook)
            
            return outlook
            
        except Exception as e:
            error_msg = f"Exception during registration: {str(e)}"
            print(f"\n❌ {error_msg}")
            outlook.mark_failed(error_msg, self.db)
            await self._send_failure_notification(account, outlook)
            return outlook
    
    async def _send_failure_notification(self, account: Account, outlook: Outlook):
        """Send notification about registration failure."""
        await self.notification_manager.send_error(
            title=f"Outlook Registration Failed: {account.username}",
            message=f"Failed to register Outlook email for account.\n\nError: {outlook.registration_error}",
            metadata={
                "Account ID": account.id,
                "Account Name": account.account_name,
                "Username": account.username,
                "Attempted Email": outlook.email,
                "Status": outlook.registration_status,
                "Error": outlook.registration_error,
            }
        )
    
    async def register_all_pending(self) -> list[Outlook]:
        """Register Outlook for all accounts without registered email."""
        accounts = Account.get_without_outlook(self.db)
        
        if not accounts:
            print("No accounts pending Outlook registration")
            return []
        
        print(f"Found {len(accounts)} accounts to register")
        
        results = []
        for account in accounts:
            try:
                outlook = await self.register_account(account)
                results.append(outlook)
                
                # Add delay between registrations to avoid rate limiting
                if outlook.registration_status == "success":
                    print(f"✓ Successfully registered: {outlook.email}")
                    await asyncio.sleep(5)
                else:
                    print(f"✗ Failed: {outlook.registration_error}")
                    # Longer delay after failure
                    await asyncio.sleep(10)
                    
            except Exception as e:
                print(f"Error registering {account.username}: {e}")
                await asyncio.sleep(10)
        
        return results


async def main():
    """Main entry point for Outlook registration."""
    import os
    
    # Get CDP URL from environment or use default
    cdp_url = os.getenv("BITBROWSER_CDP_URL", "ws://127.0.0.1:9222/devtools/browser")
    
    # Create registration handler
    registration = OutlookRegistration(cdp_url=cdp_url)
    
    try:
        # Register all pending accounts
        results = await registration.register_all_pending()
        
        # Summary
        success_count = sum(1 for r in results if r.registration_status == "success")
        failed_count = len(results) - success_count
        
        print(f"\n{'='*60}")
        print(f"Registration Summary")
        print(f"{'='*60}")
        print(f"Total: {len(results)}")
        print(f"Success: {success_count}")
        print(f"Failed: {failed_count}")
        
    finally:
        await registration.close_browser()


if __name__ == "__main__":
    asyncio.run(main())
