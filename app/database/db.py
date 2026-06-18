from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from sqlalchemy.ext.declarative import declarative_base
import os

# .env file load 
load_dotenv()

#read database url 
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env file")


#create engine
engine = create_engine(DATABASE_URL)


#creat session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)



#database dependency (used in api )
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



Base = declarative_base()
