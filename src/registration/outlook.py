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
        """Disconnect from browser (does not close the BitBrowser window)."""
        if self.browser:
            try:
                # For CDP connections, we just stop the session without closing the browser
                # The BitBrowser window remains open for manual inspection if needed
                await self.browser.stop()
            except Exception as e:
                print(f"Note: Browser cleanup: {e}")
            finally:
                self.browser = None
    
    def _create_registration_task(self, account: Account, outlook: Outlook) -> str:
        """Create the task description for the agent."""
        
        birthday_str = outlook.birthday.strftime("%m/%d/%Y") if outlook.birthday else "01/15/1995"
        birth_month = outlook.birthday.strftime("%B") if outlook.birthday else "January"
        birth_day = outlook.birthday.day if outlook.birthday else 15
        birth_year = outlook.birthday.year if outlook.birthday else 1995
        
        task = f"""
You are registering a new Outlook email account. Follow these steps carefully:

1. First, open a NEW browser tab, then navigate to {self.SIGNUP_URL} in that new tab.
   - Use the browser's new tab functionality to create a fresh tab
   - Do NOT reuse any existing tab
   - IMPORTANT: After opening the new tab, make sure to switch to it so it becomes the active tab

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
   - If you cannot solve it, use the report_status tool with status="CAPTCHA_REQUIRED" and stop immediately

8. Handle phone/email verification if requested:
   - If asked to add phone number, look for "I want to use a different email address" or skip option
   - Try to skip or use alternative verification if possible
   - If verification is mandatory and cannot be bypassed, use the report_status tool with status="VERIFICATION_REQUIRED" and stop

9. Handle passkey/security key prompts if presented:
   - If asked to add a passkey or security key, look for "Skip", "Not now", "Cancel" or X button to dismiss
   - If you see a "Passkeys and security keys" (May in other language) dialog, click "Cancel" or X to close it
   - Do NOT set up passkey - always skip this step

10. Complete the registration:
   - Follow any additional prompts to complete setup
   - If you see "A quick note about your Microsoft account" page, click "Next" or continue
   - If you reach the Outlook inbox or welcome page, the registration is successful

11. Final verification:
    - Confirm the final email address that was registered
    - Use the report_status tool with status="SUCCESS" and final_email="[the_registered_email]"

IMPORTANT:
- If Chrome shows any popup dialogs (like "Save password?"), dismiss them by clicking "Never", "No thanks", or the X button
- If asked to set up passkey or security key, always skip or cancel
- If stuck at any step for more than 30 seconds, report the issue
- If registration fails, use the report_status tool with status="FAILED" and error_message="[reason]"
- Always report the final email address used (it might be different from the original if taken)
- Be patient with page loads, Microsoft pages can be slow
- ALWAYS use the report_status tool to report the final outcome

Report status values:
- SUCCESS: Registration completed successfully
- FAILED: Registration failed for some reason
- CAPTCHA_REQUIRED: CAPTCHA cannot be solved, needs human help
- VERIFICATION_REQUIRED: Phone/email verification required, needs human help
"""
        return task
    
    def _create_continue_task(self, account: Account, outlook: Outlook) -> str:
        """Create task description for continuing an interrupted registration."""
        
        task = f"""
You are continuing an interrupted Outlook email registration. The human has completed CAPTCHA or verification manually.

Account being registered:
- Email: {outlook.email}
- First name: {outlook.first_name}
- Last name: {outlook.last_name}

Your task is to:

1. First, check the current page state in the ACTIVE browser tab (do NOT open a new tab)
   - Look at what page is currently displayed
   - The registration may have progressed after human intervention

2. If you see "A quick note about your Microsoft account" page:
   - Click "Next" or any continue button to proceed

3. If you see any other Microsoft setup pages:
   - Follow the prompts to complete the setup
   - Skip optional steps if possible (like adding phone number, recovery email)
   - If asked to set up passkey or security key, click "Skip", "Not now", "Cancel" or X to dismiss
   - If you see a "通行密钥和安全密钥" dialog, click "取消" or X to close it
   - Click "Next", "Continue", "Skip", or similar buttons

4. If you see the Outlook inbox or welcome page:
   - Registration is successful!
   - Use the report_status tool with status="SUCCESS" and final_email="{outlook.email}"

5. If you see the login page or registration start page:
   - The session may have expired
   - Use the report_status tool with status="FAILED" and error_message="Session expired, need to restart registration"

6. If you encounter another CAPTCHA or verification:
   - Use the report_status tool with status="CAPTCHA_REQUIRED" or "VERIFICATION_REQUIRED"

IMPORTANT:
- Do NOT open a new tab - work with the current active tab
- If Chrome shows any popup dialogs (like "Save password?"), dismiss them first
- Be patient with page loads
- ALWAYS use the report_status tool to report the final outcome
"""
        return task
    
    def _prepare_outlook_record(self, account: Account) -> Outlook:
        """Prepare Outlook record with generated data. Reuses existing failed/blocked records."""
        # Check if there's an existing outlook record for this account
        existing = Outlook.get_by_account_id(account.id, self.db)
        
        if existing:
            # If previous attempt failed or was blocked, reset and retry
            if existing.registration_status in ["failed", "blocked", "pending"]:
                print(f"Found existing record (status: {existing.registration_status}), retrying...")
                existing.registration_status = "pending"
                existing.registration_error = None
                existing.registered_at = None
                # Generate new password for retry
                existing.password = generate_password()
                existing.save(self.db)
                return existing
            elif existing.registration_status == "success":
                print(f"Account already has successful Outlook registration: {existing.email}")
                return existing
        
        # Create new outlook record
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
        # Prepare outlook record (may reuse existing failed/blocked record)
        outlook = self._prepare_outlook_record(account)
        
        # Skip if already successfully registered
        if outlook.registration_status == "success":
            print(f"Skipping {account.username}: already registered as {outlook.email}")
            return outlook
        
        print(f"\n{'='*60}")
        print(f"Registering Outlook for: {account.account_name}")
        print(f"Email: {outlook.email}")
        print(f"Password: {outlook.password}")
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
    
    async def continue_registration(self, account: Account) -> Outlook:
        """
        Continue an interrupted registration after human intervention.
        
        This is used when the agent stopped due to CAPTCHA or verification,
        and the human has completed that step manually.
        
        Args:
            account: Account to continue registration for
            
        Returns:
            Outlook record with registration result
        """
        # Get existing outlook record
        outlook = Outlook.get_by_account_id(account.id, self.db)
        
        if not outlook:
            print(f"No existing registration found for {account.username}")
            print("Use --account-id to start a new registration instead")
            return None
        
        if outlook.registration_status == "success":
            print(f"Registration already successful: {outlook.email}")
            return outlook
        
        if outlook.registration_status not in ["blocked", "pending"]:
            print(f"Cannot continue - status is '{outlook.registration_status}'")
            print("Use --account-id to start a new registration")
            return outlook
        
        print(f"\n{'='*60}")
        print(f"Continuing registration for: {account.account_name}")
        print(f"Email: {outlook.email}")
        print(f"Previous status: {outlook.registration_status}")
        print(f"{'='*60}\n")
        
        # Reset status to pending
        outlook.registration_status = "pending"
        outlook.registration_error = None
        outlook.save(self.db)
        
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
            
            # Create the agent with continue task
            llm = ChatBrowserUse()
            task = self._create_continue_task(account, outlook)
            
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
            history = await agent.run(max_steps=30)
            
            # Check results
            if history.is_done():
                final_result = history.final_result()
                print(f"\nAgent completed. Result: {final_result}")
                
                if outlook.registration_status == "pending":
                    if "SUCCESS" in str(final_result).upper():
                        outlook.mark_success(self.db)
                    else:
                        outlook.mark_failed(str(final_result), self.db)
            else:
                errors = history.errors()
                error_msg = "; ".join([str(e) for e in errors if e]) or "Agent did not complete"
                outlook.mark_failed(error_msg, self.db)
            
            if outlook.registration_status != "success":
                await self._send_failure_notification(account, outlook)
            
            return outlook
            
        except Exception as e:
            error_msg = f"Exception during continue: {str(e)}"
            print(f"\n❌ {error_msg}")
            outlook.mark_failed(error_msg, self.db)
            await self._send_failure_notification(account, outlook)
            return outlook
    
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
