"""Create the database tables (and demo users if DEMO_DATA=true). Safe to re-run."""
from app import create_app

if __name__ == "__main__":
    create_app()
    print("Database ready: instance/portal.db")
