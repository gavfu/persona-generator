-- Seed: 001_test_accounts
-- Description: Insert test account data for development
-- Created: 2026-01-17

INSERT INTO account (account_name, username, email_address, birthday, bio, avatar_prompt, header_picture_prompt, location)
VALUES 
-- Test Account 1: Tech enthusiast persona
(
    'Alex Chen | Tech',
    'alex_chen_dev',
    'alex.chen.dev@outlook.com',
    '1995-03-15',
    'Software developer | Open source contributor',
    'Professional headshot of a young Asian male developer, casual tech startup style, natural lighting, friendly smile',
    'Abstract technology background with code elements and soft blue gradient',
    'San Francisco, CA'
),

-- Test Account 2: Crypto/Web3 persona with emoji
(
    'Somchai | Crypto 🚀',
    'somchai_crypto',
    'somchai.crypto@outlook.com',
    '1992-07-22',
    'DeFi explorer | WAGMI',
    'Stylized illustration of a Thai male, modern anime style, confident expression, tech-inspired background',
    NULL,  -- Many users don't set header picture
    'Bangkok, Thailand'
),

-- Test Account 3: Creative/Artist persona
(
    'Lena ✨',
    'lena_creates',
    'lena.creates@outlook.com',
    '1998-11-08',
    NULL,  -- Some users don't write bio
    'Digital art portrait of a young European woman with artistic flair, watercolor style, warm colors',
    'Aesthetic gradient with soft pink and purple tones, dreamy atmosphere',
    'Berlin, Germany'
),

-- Test Account 4: Minimal persona (simulating low-effort real user)
(
    'Mike Johnson',
    'mike_j_2024',
    'mike.johnson.2024@outlook.com',
    '1988-04-30',
    NULL,
    NULL,  -- Some users use default avatar
    NULL,
    'New York'
),

-- Test Account 5: Gaming persona
(
    'NightOwl Gaming 🎮',
    'nightowl_gamer',
    'nightowl.gaming@outlook.com',
    '2000-12-03',
    'Streamer | FPS games | Drop a follow!',
    'Gaming avatar with neon owl design, cyberpunk style, dark background with RGB lighting effects',
    'Gaming setup aesthetic, RGB lights, dark room with multiple monitors silhouette',
    'Tokyo, Japan'
);
