import sqlite3
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict
from ..utils.logger import log

class Cache:
    def __init__(self, db_path='backend/camoufox_scraper/cache.db'):
        try:
            self.conn = sqlite3.connect(db_path)
            self.create_tables()
            log.info(f"Cache initialized at {db_path}")
        except sqlite3.OperationalError as e:
            log.error(f"Error connecting to database at {db_path}: {e}")
            log.error("Please ensure the directory exists and has the correct permissions.")
            self.conn = None

    def create_tables(self):
        if not self.conn:
            return
        try:
            self.conn.execute('''
                CREATE TABLE IF NOT EXISTS search_cache (
                    query TEXT,
                    platform TEXT,
                    results TEXT,
                    timestamp DATETIME,
                    PRIMARY KEY (query, platform)
                )
            ''')
            self.conn.commit()
        except sqlite3.Error as e:
            log.error(f"Error creating cache table: {e}")

    def get(self, query: str, platform: str, max_age_minutes=30) -> Optional[List[Dict]]:
        """Get cached results if not expired"""
        if not self.conn:
            return None
            
        try:
            cursor = self.conn.execute(
                'SELECT results, timestamp FROM search_cache WHERE query = ? AND platform = ?',
                (query, platform)
            )
            row = cursor.fetchone()
            
            if row:
                results, timestamp = row
                cache_time = datetime.fromisoformat(timestamp)
                if datetime.now() - cache_time < timedelta(minutes=max_age_minutes):
                    log.info(f"Cache hit for '{query}' on '{platform}'")
                    return json.loads(results)
                else:
                    log.info(f"Cache expired for '{query}' on '{platform}'")
        except sqlite3.Error as e:
            log.error(f"Error getting cache for '{query}' on '{platform}': {e}")
        
        return None

    def set(self, query: str, platform: str, results: List[Dict]):
        """Cache search results"""
        if not self.conn:
            return

        try:
            self.conn.execute(
                'INSERT OR REPLACE INTO search_cache (query, platform, results, timestamp) VALUES (?, ?, ?, ?)',
                (query, platform, json.dumps(results), datetime.now().isoformat())
            )
            self.conn.commit()
            log.info(f"Cached {len(results)} results for '{query}' on '{platform}'")
        except sqlite3.Error as e:
            log.error(f"Error setting cache for '{query}' on '{platform}': {e}")

    def close(self):
        if self.conn:
            self.conn.close()
            log.info("Cache closed.")

