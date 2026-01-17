"""
Outlook registration model.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from .database import Database


@dataclass
class Outlook:
    """Outlook registration model."""
    
    id: Optional[int] = None
    account_id: int = 0
    email: str = ""
    password: str = ""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    birthday: Optional[date] = None
    country: Optional[str] = None
    recovery_email: Optional[str] = None
    recovery_phone: Optional[str] = None
    registration_status: str = "pending"
    registration_error: Optional[str] = None
    registered_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    @classmethod
    def from_row(cls, row) -> Optional["Outlook"]:
        """Create Outlook from database row."""
        if row is None:
            return None
        
        return cls(
            id=row["id"],
            account_id=row["account_id"],
            email=row["email"],
            password=row["password"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            birthday=date.fromisoformat(row["birthday"]) if row["birthday"] else None,
            country=row["country"],
            recovery_email=row["recovery_email"],
            recovery_phone=row["recovery_phone"],
            registration_status=row["registration_status"],
            registration_error=row["registration_error"],
            registered_at=datetime.fromisoformat(row["registered_at"]) if row["registered_at"] else None,
            created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
            updated_at=datetime.fromisoformat(row["updated_at"]) if row["updated_at"] else None,
        )
    
    @classmethod
    def get_by_id(cls, outlook_id: int, db: Optional[Database] = None) -> Optional["Outlook"]:
        """Get outlook record by ID."""
        db = db or Database.get_instance()
        row = db.fetchone("SELECT * FROM outlook WHERE id = ?", (outlook_id,))
        return cls.from_row(row)
    
    @classmethod
    def get_by_account_id(cls, account_id: int, db: Optional[Database] = None) -> Optional["Outlook"]:
        """Get outlook record by account ID."""
        db = db or Database.get_instance()
        row = db.fetchone("SELECT * FROM outlook WHERE account_id = ?", (account_id,))
        return cls.from_row(row)
    
    @classmethod
    def get_by_email(cls, email: str, db: Optional[Database] = None) -> Optional["Outlook"]:
        """Get outlook record by email."""
        db = db or Database.get_instance()
        row = db.fetchone("SELECT * FROM outlook WHERE email = ?", (email,))
        return cls.from_row(row)
    
    @classmethod
    def get_all(cls, db: Optional[Database] = None) -> list["Outlook"]:
        """Get all outlook records."""
        db = db or Database.get_instance()
        rows = db.fetchall("SELECT * FROM outlook ORDER BY id")
        return [cls.from_row(row) for row in rows]
    
    @classmethod
    def get_pending(cls, db: Optional[Database] = None) -> list["Outlook"]:
        """Get all pending outlook registrations."""
        db = db or Database.get_instance()
        rows = db.fetchall(
            "SELECT * FROM outlook WHERE registration_status = 'pending' ORDER BY id"
        )
        return [cls.from_row(row) for row in rows]
    
    def save(self, db: Optional[Database] = None) -> "Outlook":
        """Save outlook record to database."""
        db = db or Database.get_instance()
        
        if self.id is None:
            cursor = db.execute(
                """
                INSERT INTO outlook (
                    account_id, email, password, first_name, last_name,
                    birthday, country, recovery_email, recovery_phone,
                    registration_status, registration_error, registered_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    self.account_id, self.email, self.password,
                    self.first_name, self.last_name,
                    self.birthday.isoformat() if self.birthday else None,
                    self.country, self.recovery_email, self.recovery_phone,
                    self.registration_status, self.registration_error,
                    self.registered_at.isoformat() if self.registered_at else None
                )
            )
            self.id = cursor.lastrowid
        else:
            db.execute(
                """
                UPDATE outlook SET
                    account_id = ?, email = ?, password = ?, first_name = ?,
                    last_name = ?, birthday = ?, country = ?, recovery_email = ?,
                    recovery_phone = ?, registration_status = ?, registration_error = ?,
                    registered_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    self.account_id, self.email, self.password,
                    self.first_name, self.last_name,
                    self.birthday.isoformat() if self.birthday else None,
                    self.country, self.recovery_email, self.recovery_phone,
                    self.registration_status, self.registration_error,
                    self.registered_at.isoformat() if self.registered_at else None,
                    self.id
                )
            )
        
        return self
    
    def mark_success(self, db: Optional[Database] = None) -> "Outlook":
        """Mark registration as successful."""
        self.registration_status = "success"
        self.registration_error = None
        self.registered_at = datetime.now()
        return self.save(db)
    
    def mark_failed(self, error: str, db: Optional[Database] = None) -> "Outlook":
        """Mark registration as failed."""
        self.registration_status = "failed"
        self.registration_error = error
        return self.save(db)
    
    def mark_blocked(self, error: str, db: Optional[Database] = None) -> "Outlook":
        """Mark registration as blocked (requires human intervention)."""
        self.registration_status = "blocked"
        self.registration_error = error
        return self.save(db)
