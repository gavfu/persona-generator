"""
Account model for persona data.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from .database import Database


@dataclass
class Account:
    """Account model representing a persona."""
    
    id: Optional[int] = None
    account_name: str = ""
    username: str = ""
    email_address: str = ""
    birthday: Optional[date] = None
    bio: Optional[str] = None
    avatar_prompt: Optional[str] = None
    avatar_url: Optional[str] = None
    header_picture_prompt: Optional[str] = None
    header_picture_url: Optional[str] = None
    location: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    @classmethod
    def from_row(cls, row) -> "Account":
        """Create Account from database row."""
        if row is None:
            return None
        
        return cls(
            id=row["id"],
            account_name=row["account_name"],
            username=row["username"],
            email_address=row["email_address"],
            birthday=date.fromisoformat(row["birthday"]) if row["birthday"] else None,
            bio=row["bio"],
            avatar_prompt=row["avatar_prompt"],
            avatar_url=row["avatar_url"],
            header_picture_prompt=row["header_picture_prompt"],
            header_picture_url=row["header_picture_url"],
            location=row["location"],
            created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
            updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
        )
    
    @classmethod
    def get_by_id(cls, account_id: int, db: Optional[Database] = None) -> Optional["Account"]:
        """Get account by ID."""
        db = db or Database.get_instance()
        row = db.fetchone("SELECT * FROM account WHERE id = ?", (account_id,))
        return cls.from_row(row)
    
    @classmethod
    def get_by_username(cls, username: str, db: Optional[Database] = None) -> Optional["Account"]:
        """Get account by username."""
        db = db or Database.get_instance()
        row = db.fetchone("SELECT * FROM account WHERE username = ?", (username,))
        return cls.from_row(row)
    
    @classmethod
    def get_all(cls, db: Optional[Database] = None) -> list["Account"]:
        """Get all accounts."""
        db = db or Database.get_instance()
        rows = db.fetchall("SELECT * FROM account ORDER BY id")
        return [cls.from_row(row) for row in rows]
    
    @classmethod
    def get_without_outlook(cls, db: Optional[Database] = None) -> list["Account"]:
        """Get accounts that don't have an Outlook email registered."""
        db = db or Database.get_instance()
        rows = db.fetchall("""
            SELECT a.* FROM account a
            LEFT JOIN outlook o ON a.id = o.account_id
            WHERE o.id IS NULL OR o.registration_status = 'failed'
            ORDER BY a.id
        """)
        return [cls.from_row(row) for row in rows]
    
    def save(self, db: Optional[Database] = None) -> "Account":
        """Save account to database."""
        db = db or Database.get_instance()
        
        if self.id is None:
            cursor = db.execute(
                """
                INSERT INTO account (
                    account_name, username, email_address, birthday,
                    bio, avatar_prompt, avatar_url, header_picture_prompt,
                    header_picture_url, location
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.account_name, self.username, self.email_address,
                    self.birthday.isoformat() if self.birthday else None,
                    self.bio, self.avatar_prompt, self.avatar_url,
                    self.header_picture_prompt, self.header_picture_url,
                    self.location
                )
            )
            self.id = cursor.lastrowid
        else:
            db.execute(
                """
                UPDATE account SET
                    account_name = ?, username = ?, email_address = ?,
                    birthday = ?, bio = ?, avatar_prompt = ?, avatar_url = ?,
                    header_picture_prompt = ?, header_picture_url = ?, location = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    self.account_name, self.username, self.email_address,
                    self.birthday.isoformat() if self.birthday else None,
                    self.bio, self.avatar_prompt, self.avatar_url,
                    self.header_picture_prompt, self.header_picture_url,
                    self.location, self.id
                )
            )
        
        return self
    
    def get_first_name(self) -> str:
        """Extract first name from account_name."""
        # Remove emoji and special characters, get first word
        name = ''.join(c for c in self.account_name if c.isalnum() or c.isspace())
        parts = name.strip().split()
        return parts[0] if parts else self.username
    
    def get_last_name(self) -> str:
        """Extract last name from account_name."""
        name = ''.join(c for c in self.account_name if c.isalnum() or c.isspace())
        parts = name.strip().split()
        return parts[1] if len(parts) > 1 else ""
    
    def generate_outlook_email(self) -> str:
        """Generate an Outlook email address based on username."""
        # Use username as base for Outlook email
        return f"{self.username}@outlook.com"
