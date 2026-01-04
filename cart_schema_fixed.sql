-- Cart Persistence Schema for Future Backend Implementation
-- Run this in your database (e.g., PostgreSQL, SQLite, MySQL)

-- First, create the users table if it doesn't exist
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 1. Create Carts Table
-- Stores the active cart session for a user.
CREATE TABLE IF NOT EXISTS carts (
    id SERIAL PRIMARY KEY, -- Use INTEGER PRIMARY KEY AUTOINCREMENT for SQLite
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, -- Link to logged-in user if applicable
    session_token VARCHAR(255), -- For guest checkout / non-logged in users
    status VARCHAR(20) DEFAULT 'active', -- 'active', 'abandoned', 'completed'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Create Cart Items Table
-- Stores individual items from different platforms.
CREATE TABLE IF NOT EXISTS cart_items (
    id SERIAL PRIMARY KEY, -- Use INTEGER PRIMARY KEY AUTOINCREMENT for SQLite
    cart_id INTEGER REFERENCES carts(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL, -- 'blinkit', 'zepto', etc.
    product_id VARCHAR(255) NOT NULL, -- External ID from the platform
    variant_id VARCHAR(255), -- e.g., '500 ml'
    name VARCHAR(255) NOT NULL,
    image_url TEXT,
    price DECIMAL(10, 2) NOT NULL,
    quantity INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(cart_id, platform, product_id, variant_id) -- Prevent duplicate rows for same item
);

-- Index for faster lookups
CREATE INDEX IF NOT EXISTS idx_cart_user ON carts(user_id);
CREATE INDEX IF NOT EXISTS idx_cart_session ON carts(session_token);
CREATE INDEX IF NOT EXISTS idx_cart_items_cart ON cart_items(cart_id);

-- Example Query: Fetch complete cart for a user
-- SELECT * FROM cart_items
-- JOIN carts ON carts.id = cart_items.cart_id
-- WHERE carts.user_id = ? AND carts.status = 'active';