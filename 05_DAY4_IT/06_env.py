from dotenv import load_dotenv
import os

load_dotenv()

value = os.getenv('VALUE')

print(value)