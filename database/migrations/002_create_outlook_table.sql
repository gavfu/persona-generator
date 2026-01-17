-- Migration: 002_create_outlook_table
-- Description: Create the outlook table for storing registered Outlook email info
-- Created: 2026-01-17

CREATE TABLE IF NOT EXISTS outlook (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL,                   -- Foreign key to account table
    email TEXT NOT NULL UNIQUE,                    -- Registered Outlook email address
    password TEXT NOT NULL,                        -- Account password (should be encrypted in production)
    first_name TEXT,                               -- First name used during registration
    last_name TEXT,                                -- Last name used during registration
    birthday DATE,                                 -- Birthday used during registration
    country TEXT,                                  -- Country selected during registration
    recovery_email TEXT,                           -- Recovery email if set
    recovery_phone TEXT,                           -- Recovery phone if set
    registration_status TEXT DEFAULT 'pending',   -- pending, success, failed, blocked
    registration_error TEXT,                       -- Error message if registration failed
    registered_at TIMESTAMP,                       -- When registration was completed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (account_id) REFERENCES account(id) ON DELETE CASCADE
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_outlook_account_id ON outlook(account_id);
CREATE INDEX IF NOT EXISTS idx_outlook_email ON outlook(email);
CREATE INDEX IF NOT EXISTS idx_outlook_status ON outlook(registration_status);
