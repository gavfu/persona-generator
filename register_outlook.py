#!/usr/bin/env python3
"""
Main entry point for Outlook registration.
Usage: python register_outlook.py [--account-id ID] [--all] [--continue ID]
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
        elif outlook.registration_status == "blocked":
            print(f"\n⚠️ Registration blocked (needs human intervention): {outlook.registration_error}")
            print(f"\n💡 After completing CAPTCHA/verification manually, run:")
            print(f"   uv run ./register_outlook.py --continue {account_id}")
        else:
            print(f"\n❌ Registration failed: {outlook.registration_error}")
            
    finally:
        await registration.close_browser()


async def continue_registration(account_id: int, cdp_url: str):
    """Continue an interrupted registration after human intervention."""
    db = Database.get_instance()
    account = Account.get_by_id(account_id, db)
    
    if not account:
        print(f"Account with ID {account_id} not found")
        return
    
    print(f"Continuing registration for account: {account.account_name} (@{account.username})")
    
    notification_manager = setup_notifications()
    registration = OutlookRegistration(
        cdp_url=cdp_url,
        notification_manager=notification_manager
    )
    
    try:
        outlook = await registration.continue_registration(account)
        
        if outlook is None:
            return
        
        if outlook.registration_status == "success":
            print(f"\n✅ Successfully registered: {outlook.email}")
        elif outlook.registration_status == "blocked":
            print(f"\n⚠️ Still blocked (needs more human intervention): {outlook.registration_error}")
            print(f"\n💡 After completing the step manually, run again:")
            print(f"   uv run ./register_outlook.py --continue {account_id}")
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


def show_account_detail(account_id: int):
    """Show detailed outlook registration info for an account."""
    from src.models import Outlook
    db = Database.get_instance()
    account = Account.get_by_id(account_id, db)
    
    if not account:
        print(f"Account with ID {account_id} not found")
        return
    
    outlook = Outlook.get_by_account_id(account_id, db)
    
    print(f"\n{'='*60}")
    print(f"Account Details")
    print(f"{'='*60}")
    print(f"ID:           {account.id}")
    print(f"Name:         {account.account_name}")
    print(f"Username:     @{account.username}")
    print(f"Email:        {account.email_address}")
    print(f"Birthday:     {account.birthday}")
    print(f"Location:     {account.location or '(not set)'}")
    print(f"Bio:          {account.bio or '(not set)'}")
    
    print(f"\n{'='*60}")
    print(f"Outlook Registration")
    print(f"{'='*60}")
    
    if outlook:
        print(f"Status:       {outlook.registration_status}")
        print(f"Email:        {outlook.email}")
        print(f"Password:     {outlook.password}")
        print(f"First Name:   {outlook.first_name}")
        print(f"Last Name:    {outlook.last_name}")
        print(f"Birthday:     {outlook.birthday}")
        print(f"Country:      {outlook.country}")
        if outlook.registration_error:
            print(f"Error:        {outlook.registration_error}")
        if outlook.registered_at:
            print(f"Registered:   {outlook.registered_at}")
        print(f"Created:      {outlook.created_at}")
        print(f"Updated:      {outlook.updated_at}")
    else:
        print("Not registered")


def reset_account_outlook(account_id: int, force: bool = False):
    """Reset outlook registration status for an account."""
    from src.models import Outlook
    db = Database.get_instance()
    account = Account.get_by_id(account_id, db)
    
    if not account:
        print(f"Account with ID {account_id} not found")
        return
    
    outlook = Outlook.get_by_account_id(account_id, db)
    
    if not outlook:
        print(f"Account @{account.username} has no Outlook registration to reset")
        return
    
    print(f"\nAccount: {account.account_name} (@{account.username})")
    print(f"Current Outlook: {outlook.email}")
    print(f"Current Status: {outlook.registration_status}")
    
    if not force:
        confirm = input("\n⚠️  Are you sure you want to delete this Outlook registration? [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled")
            return
    
    # Delete the outlook record
    db.execute("DELETE FROM outlook WHERE id = ?", (outlook.id,))
    print(f"\n✅ Outlook registration for @{account.username} has been reset")


def main():
    parser = argparse.ArgumentParser(description="Register Outlook email accounts")
    parser.add_argument(
        "--account-id",
        type=int,
        help="Register specific account by ID (starts new registration)"
    )
    parser.add_argument(
        "--continue",
        type=int,
        dest="continue_id",
        metavar="ID",
        help="Continue interrupted registration for account ID (after human intervention)"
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
    parser.add_argument(
        "--show",
        type=int,
        metavar="ID",
        help="Show detailed outlook registration info for account ID"
    )
    parser.add_argument(
        "--reset",
        type=int,
        metavar="ID",
        help="Reset outlook registration status for account ID (delete outlook record)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Skip confirmation prompt (use with --reset)"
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
    
    if args.show:
        show_account_detail(args.show)
        return
    
    if args.reset:
        reset_account_outlook(args.reset, args.force)
        return
    
    if args.continue_id:
        asyncio.run(continue_registration(args.continue_id, args.cdp_url))
    elif args.account_id:
        asyncio.run(register_single_account(args.account_id, args.cdp_url))
    elif args.all:
        asyncio.run(register_all_accounts(args.cdp_url))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
