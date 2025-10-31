#!/usr/bin/env python3
"""
SurForecast Database Migration Tool
Applies SQL migrations to Supabase database
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import psycopg2
from psycopg2 import sql
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class MigrationRunner:
    def __init__(self):
        self.supabase_url = os.getenv('SUPABASE_URL')
        self.supabase_key = os.getenv('SUPABASE_KEY')
        self.database_url = os.getenv('DATABASE_URL')
        
        if not self.database_url:
            raise ValueError(
                "DATABASE_URL not found in environment variables. "
                "Please set it in .env file with format: "
                "postgresql://user:password@host:port/database"
            )
        
        self.migrations_dir = Path(__file__).parent.absolute()
        self.versions_dir = self.migrations_dir / 'versions'
    
    def connect(self):
        """Connect to Supabase database"""
        try:
            conn = psycopg2.connect(self.database_url)
            logger.info("✅ Connected to Supabase database")
            return conn
        except Exception as e:
            logger.error(f"❌ Failed to connect to database: {e}")
            raise
    
    def get_migration_files(self):
        """Get sorted list of migration files"""
        if not self.versions_dir.exists():
            logger.warning(f"⚠️  Versions directory not found: {self.versions_dir}")
            return []
        
        migration_files = sorted(self.versions_dir.glob('*.sql'))
        logger.info(f"Found {len(migration_files)} migration(s)")
        return migration_files
    
    def read_migration(self, file_path):
        """Read migration file content"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"❌ Failed to read migration file {file_path}: {e}")
            raise
    
    def execute_migration(self, conn, migration_name, migration_sql):
        """Execute a single migration"""
        try:
            cursor = conn.cursor()
            logger.info(f"⏳ Applying migration: {migration_name}")
            cursor.execute(migration_sql)
            conn.commit()
            logger.info(f"✅ Migration applied successfully: {migration_name}")
            cursor.close()
            return True
        except Exception as e:
            conn.rollback()
            logger.error(f"❌ Migration failed for {migration_name}: {e}")
            return False
    
    def run_all_migrations(self):
        """Run all pending migrations"""
        conn = self.connect()
        migration_files = self.get_migration_files()
        
        if not migration_files:
            logger.warning("⚠️  No migration files found")
            conn.close()
            return False
        
        logger.info(f"Running {len(migration_files)} migration(s)...")
        failed_migrations = []
        
        try:
            for migration_file in migration_files:
                migration_name = migration_file.name
                migration_sql = self.read_migration(migration_file)
                
                if not self.execute_migration(conn, migration_name, migration_sql):
                    failed_migrations.append(migration_name)
        finally:
            conn.close()
        
        if failed_migrations:
            logger.error(f"❌ {len(failed_migrations)} migration(s) failed:")
            for name in failed_migrations:
                logger.error(f"   - {name}")
            return False
        else:
            logger.info("✅ All migrations applied successfully!")
            return True


def main():
    """Main entry point"""
    try:
        runner = MigrationRunner()
        success = runner.run_all_migrations()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
