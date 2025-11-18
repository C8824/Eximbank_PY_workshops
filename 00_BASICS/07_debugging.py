#%%
products = ["MORTGAGES", "CREDIT CARDS"]
#%% EXCEPTIONS
# INTENTIONAL ERROR 
'This is the client's account'


#%% RAISE
if "MORTGAGES" not in ["CREDIT CARDS"]:
    raise Exception("You are missing an important product!")

#%% EXCEPTIONS 
if "MORTGAGES" not in ["CREDIT CARDS"]:
    raise AssertionError("You are missing an important product!")


#%% TRY EXCEPT
try:
    string = 'This is the clients account' + 2
except:
    string = 'This is the clients account'

string

#%% ASSERTION
assert "MORTGAGE" in products, "You forgot about mortgages!"

#%% LOGGING
import logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s -  %(levelname)s -  %(message)s')
logging.debug('Start of program')



#%% [markdown] LEVELS
'''
## DEBUG - logging.debug()
#### The lowest level. Used for small details. Usually you care about these messages only when diagnosing problems.

## INFO
#### Used to record information on general events in your program or confirm that things are working at their point in the program.

## WARNING
#### Used to indicate a potential problem that doesn’t prevent the program from working but might do so in the future.

## ERROR
#### Used to record an error that caused the program to fail to do something.

## CRITICAL
#### The highest level. Used to indicate a fatal error that has caused or is about to cause the program to stop running entirely.
'''

#%% 
import logging
logging.basicConfig(filename="logs\mylog.txt", level=logging.DEBUG, format='%(asctime)s -  %(levelname)s -  %(message)s')
logging.debug('Start of program')
