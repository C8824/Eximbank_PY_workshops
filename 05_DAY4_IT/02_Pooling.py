# %%
import pyodbc
import time
import json
import logging

# Local logging
logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s %(message)s')

# %%
# Database connection parameters
try:
    with open('params.json') as json_file:
        params = json.load(json_file)
        SERVER = params['SERVER']
        DATABASE = params['DATABASE']
        USERNAME = params['USERNAME']
        PASSWORD = params['PASSWORD']
except Exception as e:
    logging.error(f"Error loading JSON file: {e}")
    exit()

query = 'SELECT * FROM Customers'  # Replace with your actual query
iterations = 100  # Number of queries to execute

# Function: No pooling

def execute_queries_without_pooling(query, iterations):
    pyodbc.pooling = False 
    total_time = 0
    for _ in range(iterations):
        start_time = time.time()
        connection_string = (
            f'DRIVER={{ODBC Driver 18 for SQL Server}};'
            f'SERVER={SERVER};'
            f'DATABASE={DATABASE};'
            f'UID={USERNAME};'
            f'PWD={PASSWORD};'
            f'TrustServerCertificate=yes;'
        )
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        cursor.execute(query)
        cursor.fetchall()
        conn.close()
        total_time += time.time() - start_time
    return total_time


# Function: With pooling

def execute_queries_with_pooling(query, iterations):
    pyodbc.pooling = True 
    total_time = 0
    for _ in range(iterations):
        start_time = time.time()
        connection_string = (
            f'DRIVER={{ODBC Driver 18 for SQL Server}};'
            f'SERVER={SERVER};'
            f'DATABASE={DATABASE};'
            f'UID={USERNAME};'
            f'PWD={PASSWORD};'
            f'Pooling=True;Max Pool Size=100;'
            f'TrustServerCertificate=yes;'
        )
        with pyodbc.connect(connection_string) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            cursor.fetchall()
        total_time += time.time() - start_time
    return total_time

# -------------------------------
# Run benchmarks
# -------------------------------
time_without_pooling = execute_queries_without_pooling(query, iterations)
print(f"Total time without connection pooling: {time_without_pooling:.4f} seconds")

# %%
time_with_pooling = execute_queries_with_pooling(query, iterations)
print(f"Total time with connection pooling: {time_with_pooling:.4f} seconds")
