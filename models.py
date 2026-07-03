from sqlalchemy import Column,Integer,String,Float
from db import Base

class Product(Base):
    __tablename__ = "products"
    id=Column(Integer,primary_key=True,index=True) #id is PK so it is auto-incremented and no need to pass it manually while creating a new product
    name=Column(String)
    price=Column(Float)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True) 
    username = Column(String, unique=True)
    password = Column(String)