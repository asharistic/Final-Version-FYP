import psycopg
from psycopg import sql

def create_db():
    db_params = {
        "host": "localhost",
        "port": "5432",
        "user": "postgres",
        "password": "1234",
        "dbname": "postgres",
        "autocommit": True
    }
    
    target_db = "voting_system"
    
    try:
        # Connect to default 'postgres' database
        conn = psycopg.connect(**db_params)
        print("Connected to PostgreSQL.")
        
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (target_db,))
        exists = cur.fetchone()
        
        if not exists:
            print(f"Database '{target_db}' does not exist. Creating...")
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(target_db)))
            print(f"Database '{target_db}' created successfully.")
        else:
            print(f"Database '{target_db}' already exists.")
            
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    create_db()
