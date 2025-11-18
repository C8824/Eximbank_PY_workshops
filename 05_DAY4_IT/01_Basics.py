# %% 
import pyodbc
import pandas as pd
import getpass
import json
import logging
import os 
from dotenv import load_dotenv

load_dotenv()

# Configure logging

# File logging
logging.basicConfig(filename='file.log', level=logging.DEBUG,format='%(asctime)s %(message)s', filemode='w') #levels are debug,info,warning,error,critical (in this case info and more severe will be shown in console)

# %%
# Local logging
# logging.basicConfig( level=logging.DEBUG,format='%(asctime)s %(message)s') #levels are debug,info,warning,error,critical (in this case info and more severe will be shown in console)


test_case = "Username and Password Without Input"
#test_case = "Username and Password With Input"
#test_case = "Single Sign On"
#test_case = "Params from JSON"
#test_case = "Params from .env"

match test_case:
    case "Username and Password Without Input":
        SERVER = 'XWPF5EQHD4\\EXIMWORKSHOP'
        DATABASE = 'EXIM_DB'
        USERNAME = 'EXIM_USER'
        PASSWORD = 'EXIMpwd123'
        connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};UID={USERNAME};PWD={PASSWORD};TrustServerCertificate=yes;'

    
    
    case "Username and Password With Input":
        SERVER = 'XWPF5EQHD4\\EXIMWORKSHOP'
        DATABASE = 'EXIM_DB'
        USERNAME = input("Enter username: ")
        PASSWORD = getpass.getpass("Enter password: ")
        connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};UID={USERNAME};PWD={PASSWORD};TrustServerCertificate=yes;"'


    case "Single Sign On":
        SERVER = 'XWPF5EQHD4\\EXIMWORKSHOP'
        DATABASE = 'EXIM_DB'
        connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;TrustServerCertificate=yes;'

    case "Params from JSON":  
        try:
            with open('params.json') as json_file:
                params = json.load(json_file)
                SERVER = params['SERVER']
                DATABASE = params['DATABASE']
                USERNAME = params['USERNAME']
                PASSWORD = params['PASSWORD']
                connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};' \
                   f'SERVER={SERVER};DATABASE={DATABASE};UID={USERNAME};PWD={PASSWORD};Encrypt=no;TrustServerCertificate=yes'
        except Exception as e:
            logging.error(f"Error loading JSON file: {e}")
            exit()

    case "Params from .env":
        try:                
            SERVER = os.getenv("SERVER")
            DATABASE = os.getenv("DATABASE")
            USERNAME = os.getenv("DB_USER")
            PASSWORD = os.getenv("PASSWORD")
            connectionString = f'DRIVER={{ODBC Driver 18 for SQL Server}};' \
            f'SERVER={SERVER};DATABASE={DATABASE};UID={USERNAME};PWD={PASSWORD};Encrypt=no;TrustServerCertificate=yes'
        except Exception as e:
            logging.error(f"Error loading JSON file: {e}")
            exit()
        

        

    
           
# %%       
# Connect to the database
try:
    conn = pyodbc.connect(connectionString, timeout=5)  # Set a connection timeout - error in case the connection is not established in 5 seconds
    logging.info("Database connection established successfully.")
except pyodbc.Error as e:
    logging.error(f"Error connecting to the database: {e}")
    exit()

# %%
# Use a context manager to ensure the connection is closed properly
with conn:
    try:
        df = pd.read_sql_query('SELECT * FROM Customers', conn)
        print(df)
    except Exception as e:
        logging.error(f"Error executing query: {e}")

# Connection will be automatically closed when exiting the with block

# %%

# Connection strings for different Databases

# Oracle with Username and Password
connectionString = 'DRIVER={Oracle in OraClient11g_home1};DBQ=localhost:1521/MyDatabase;UID=myUsername;PWD=myPassword;'

# SQLite with a database file
connectionString = 'DRIVER={SQLite3 ODBC Driver};DATABASE=C:\\path\\to\\mydatabase.db;'

# MongoDB with Username and Password
connectionString = 'mongodb://myUsername:myPassword@localhost:27017/MyDatabase'

