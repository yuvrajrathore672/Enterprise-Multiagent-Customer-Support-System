from dotenv import load_dotenv
load_dotenv()
import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)
with engine.connect() as connection:
    result = connection.execute(text("SELECT 1"))
    print("NEON connected successfully!")



