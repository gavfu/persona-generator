#!/usr/bin/env python3
"""
Main entry point for Outlook registration.
Usage: python register_outlook.py [--account-id ID] [--all]
"""

import argparse
import asyncio
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

from src.models import Account, Database
from src.registration import OutlookRegistration
from src.notifications import (
    NotificationManager,
    EmailNotificationBackend,
    DingTalkNotificationBackend,
)

load_dotenv()


def setup_notifications() -> NotificationManager:
    """Set up notification manager with configured backends."""
    manager = NotificationManager()
    manager.register_backend(EmailNotificationBackend())
    manager.register_backend(DingTalkNotificationBackend())
    return manager


async def register_single_account(account_id: int, cdp_url: str):
    """Register Outlook for a single account."""
    db = Database.get_instance()
    account = Account.get_by_id(account_id, db)
    
    if not account:
        print(f"Account with ID {account_id} not found")
        return
    
    print(f"Registering Outlook for account: {account.account_name} (@{account.username})")
    
    notification_manager = setup_notifications()
    registration = OutlookRegistration(
        cdp_url=cdp_url,
        notification_manager=notification_manager
    )
    
    try:
        outlook = await registration.register_account(account)
        
        if outlook.registration_status == "success":
            print(f"\n✅ Successfully registered: {outlook.email}")
        else:
            print(f"\n❌ Registration failed: {outlook.registration_error}")
            
    finally:
        await registration.close_browser()


async def register_all_accounts(cdp_url: str):
    """Register Outlook for all pending accounts."""
    notification_manager = setup_notifications()
    registration = OutlookRegistration(
        cdp_url=cdp_url,
        notification_manager=notification_manager
    )
    
    try:
        results = await registration.register_all_pending()
        
        success_count = sum(1 for r in results if r.registration_status == "success")
        failed_count = len(results) - success_count
        
        print(f"\n{'='*60}")
        print(f"Registration Summary")
        print(f"{'='*60}")
        print(f"Total: {len(results)}")
        print(f"Success: {success_count}")
        print(f"Failed: {failed_count}")
        
        # Send summary notification
        if results:
            await notification_manager.send_info(
                title="Outlook Registration Batch Complete",
                message=f"Completed registration batch.\n\nSuccess: {success_count}\nFailed: {failed_count}",
                metadata={
                    "Total Accounts": len(results),
                    "Successful": success_count,
                    "Failed": failed_count,
                }
            )
            
    finally:
        await registration.close_browser()


def main():
    parser = argparse.ArgumentParser(description="Register Outlook email accounts")
    parser.add_argument(
        "--account-id",
        type=int,
        help="Register specific account by ID"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Register all pending accounts"
    )
    parser.add_argument(
        "--cdp-url",
        type=str,
        default=os.getenv("BITBROWSER_CDP_URL", "ws://127.0.0.1:9222/devtools/browser"),
        help="CDP URL for browser connection"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all accounts and their Outlook registration status"
    )
    
    args = parser.parse_args()
    
    if args.list:
        from src.models import Outlook
        db = Database.get_instance()
        accounts = Account.get_all(db)
        
        print(f"\n{'='*80}")
        print(f"{'ID':<5} {'Username':<20} {'Name':<25} {'Outlook Status':<15}")
        print(f"{'='*80}")
        
        for account in accounts:
            outlook = Outlook.get_by_account_id(account.id, db)
            status = outlook.registration_status if outlook else "not registered"
            print(f"{account.id:<5} @{account.username:<19} {account.account_name[:24]:<25} {status:<15}")
        
        return
    
    if args.account_id:
        asyncio.run(register_single_account(args.account_id, args.cdp_url))
    elif args.all:
        asyncio.run(register_all_accounts(args.cdp_url))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
