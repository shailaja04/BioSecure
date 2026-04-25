import mysql.connector
from mysql.connector import Error

def get_db_connection():
    """
    Establishes and returns a connection to the MySQL database.
    Make sure to update the user and password to match your local MySQL setup.
    """
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='BioSecureDB',
            user='root',          # Your MySQL username (usually 'root')
            password='Sailu@541'   # IMPORTANT: Change 'password' to your actual MySQL password! (If you don't have one, make it '')
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error while connecting to MySQL: {e}")
        return None

def close_db_connection(connection, cursor=None):
    """Safely closes the database connection and cursor."""
    if cursor is not None:
        cursor.close()
    if connection is not None and connection.is_connected():
        connection.close()