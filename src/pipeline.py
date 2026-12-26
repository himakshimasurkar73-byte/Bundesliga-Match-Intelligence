import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv()

database_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME"),
)

engine = create_engine(database_url)

def get_engine():
    return engine

try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user;")
        )
        database, user = result.fetchone()

        print("Database connection successful!")
        print(f"Database: {database}")
        print(f"User: {user}")

except Exception as error:
    print("Database connection failed.")
    print(f"Error: {error}")

finally:
    engine.dispose()
