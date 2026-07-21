import mysql.connector
import os

def conn():
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password= os.getenv("SQL_VAR"),
        database="chess_engine_db"
    )
    return conn

