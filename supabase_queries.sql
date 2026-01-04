-- SQL Commands for Supabase Integration
-- Run these in your Supabase SQL Editor if you want to manually insert data
-- NOTE: The backend currently uses Redis for caching and does not automatically write to Supabase.

-- 1. Insert a new Search Session
-- Replace 'user_uuid_here' with actual user ID if auth is enabled
INSERT INTO search_sessions (user_id, query, location_lat, location_lng)
VALUES (NULL, 'milk', 28.4652, 77.0616)
RETURNING id;

-- 2. Insert Search Results (Replace '$1' with the session_id returned above)
-- Example for a scraped Blinkit product
INSERT INTO search_results (
    session_id, 
    platform, 
    product_name, 
    price, 
    mrp, 
    unit, 
    image_url, 
    is_available
) VALUES (
    $1, 
    'blinkit', 
    'Amul Taaza Toned Milk', 
    27.00, 
    27.00, 
    '500 ml', 
    'https://cdn.grofers.com/cdn-cgi/image/f=auto,fit=scale-down,q=70,metadata=none,w=270/da/cms-assets/cms/product/5734b087-3ad9-485f-bbe2-52079cd9e35d.png', 
    true
);

-- 3. Query Recent Results
SELECT * FROM search_results 
WHERE query = 'milk' 
ORDER BY created_at DESC 
LIMIT 10;
