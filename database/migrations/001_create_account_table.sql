-- Migration: 001_create_account_table
-- Description: Create the account table for storing persona data
-- Created: 2026-01-17

CREATE TABLE IF NOT EXISTS account (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_name TEXT NOT NULL,                    -- Display name, can include emoji/symbols
    username TEXT NOT NULL UNIQUE,                 -- @handle, unique, alphanumeric + underscore only
    email_address TEXT NOT NULL UNIQUE,            -- Base email for registration
    birthday DATE NOT NULL,                        -- Birthday for age verification
    bio TEXT,                                      -- User bio/description (nullable, many users don't set)
    avatar_prompt TEXT,                            -- Prompt for image generation or avatar_style + seed
    avatar_url TEXT,                               -- URL if avatar already generated
    header_picture_prompt TEXT,                    -- Prompt for header image generation
    header_picture_url TEXT,                       -- URL if header already generated
    location TEXT,                                 -- User-specified location
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_account_username ON account(username);
CREATE INDEX IF NOT EXISTS idx_account_email ON account(email_address);
