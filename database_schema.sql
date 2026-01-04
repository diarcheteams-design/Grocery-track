-- Fresh Picks Pantry - Database Schema for Location-Based Inventory

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Locations table (for tracking user locations)
CREATE TABLE locations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    city VARCHAR(255),
    pincode VARCHAR(10),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Proxy providers table
CREATE TABLE proxy_providers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    provider_type VARCHAR(50) NOT NULL, -- 'residential', 'datacenter', 'mobile'
    base_url VARCHAR(255) NOT NULL,
    username VARCHAR(255),
    password VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Proxies table
CREATE TABLE proxies (
    id SERIAL PRIMARY KEY,
    provider_id INTEGER REFERENCES proxy_providers(id) ON DELETE SET NULL,
    ip_address INET NOT NULL,
    port INTEGER NOT NULL,
    country VARCHAR(100),
    region VARCHAR(100),
    city VARCHAR(255),
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_residential BOOLEAN DEFAULT FALSE,
    is_mobile BOOLEAN DEFAULT FALSE,
    speed_ms INTEGER, -- Speed test result
    last_checked TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_working BOOLEAN DEFAULT TRUE,
    used_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Stores table (dark stores for each platform)
CREATE TABLE stores (
    id SERIAL PRIMARY KEY,
    platform VARCHAR(50) NOT NULL, -- 'blinkit', 'zepto', 'bigbasket', 'instamart'
    store_id VARCHAR(255) NOT NULL, -- Platform's internal store ID
    name VARCHAR(255),
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    city VARCHAR(255),
    area VARCHAR(255),
    pincode VARCHAR(10),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Search sessions (temporary data storage while user views results)
CREATE TABLE search_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    query VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 8) NOT NULL,
    longitude DECIMAL(11, 8) NOT NULL,
    city VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE DEFAULT (NOW() + INTERVAL '30 minutes')
);

-- Search results (temporary, tied to session)
CREATE TABLE search_results (
    id SERIAL PRIMARY KEY,
    session_id UUID REFERENCES search_sessions(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL,
    product_name VARCHAR(500) NOT NULL,
    brand VARCHAR(255),
    category VARCHAR(255),
    price DECIMAL(10, 2) NOT NULL,
    mrp DECIMAL(10, 2),
    unit VARCHAR(50),
    image_url TEXT,
    is_available BOOLEAN DEFAULT TRUE,
    store_id INTEGER REFERENCES stores(id), -- Link to specific store
    proxy_used INTEGER REFERENCES proxies(id), -- Track which proxy was used
    scraped_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    INDEX idx_session_created (session_id, created_at),
    INDEX idx_product_name (product_name),
    INDEX idx_platform (platform),
    INDEX idx_store (store_id)
);

-- Session views (to track when user views results)
CREATE TABLE session_views (
    id SERIAL PRIMARY KEY,
    session_id UUID REFERENCES search_sessions(id) ON DELETE CASCADE,
    viewed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ip_address INET,
    user_agent TEXT
);

-- Proxy usage logs
CREATE TABLE proxy_logs (
    id SERIAL PRIMARY KEY,
    proxy_id INTEGER REFERENCES proxies(id) ON DELETE SET NULL,
    session_id UUID REFERENCES search_sessions(id) ON DELETE SET NULL,
    platform VARCHAR(50),
    query VARCHAR(255),
    response_time_ms INTEGER,
    success BOOLEAN DEFAULT TRUE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Platform-specific selectors (for scraping)
CREATE TABLE scraping_selectors (
    id SERIAL PRIMARY KEY,
    platform VARCHAR(50) NOT NULL,
    element_type VARCHAR(50) NOT NULL, -- 'product_card', 'name', 'price', 'availability'
    selector VARCHAR(500) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    priority INTEGER DEFAULT 1,
    last_updated TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- User preferences
CREATE TABLE user_preferences (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    preferred_platforms TEXT[], -- Array of preferred platforms
    min_price_change_alert DECIMAL(10, 2) DEFAULT 5.00, -- Minimum price change to alert
    notification_enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_locations_user ON locations(user_id);
CREATE INDEX idx_locations_lat_lon ON locations(latitude, longitude);
CREATE INDEX idx_proxies_location ON proxies(latitude, longitude, is_working);
CREATE INDEX idx_stores_platform_location ON stores(platform, latitude, longitude);
CREATE INDEX idx_search_results_session ON search_results(session_id);
CREATE INDEX idx_search_results_store ON search_results(store_id);
CREATE INDEX idx_search_sessions_expires ON search_sessions(expires_at);
CREATE INDEX idx_proxy_logs_created ON proxy_logs(created_at);

-- Function to cleanup expired sessions
CREATE OR REPLACE FUNCTION cleanup_expired_sessions()
RETURNS void AS $$
BEGIN
    DELETE FROM search_results WHERE session_id IN (
        SELECT id FROM search_sessions WHERE expires_at < NOW()
    );
    DELETE FROM session_views WHERE session_id IN (
        SELECT id FROM search_sessions WHERE expires_at < NOW()
    );
    DELETE FROM search_sessions WHERE expires_at < NOW();
END;
$$ LANGUAGE plpgsql;

-- Schedule cleanup job (if supported by your database)
-- This would typically be handled by a scheduled task in your application