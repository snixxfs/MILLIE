import os
from db import Base, engine

def init_database():
    print("Initializing Database...")
    # Ensure the database data directory exists
    os.makedirs("./data", exist_ok=True)
    
    # Create all tables if they do not exist
    Base.metadata.create_all(bind=engine)
    print("Database tables initialized successfully.")

if __name__ == "__main__":
    init_database()
