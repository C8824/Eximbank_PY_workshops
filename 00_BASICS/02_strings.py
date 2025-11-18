#%% Strings and quotes
# INTENTIONAL ERROR 
# SyntaxError: unterminated string literal (detected at line 4)
#'This is the client's account' 

#%% Strings can be single or double quoted
"This is the client's account"

#%% ESCAPE characters can be also used
'This is the client\'s account'

#%% RAW string can be used if you want to escape characters
r"C:\Users\HA565JV\OneDrive - EY\Code\BTR\DAY_1\04_dictionaries.py"

#%% TRIPLE QUOTES to write multiline strings
'''This is the client\'s account
and here is another one
'''

#%% INDEXes and SLICEs work similar to lists
# (You can think of a string as a list of characters)
string = "MORTGAGES"
string[0]

#%%
string[1:3]

#%% IN AND NOT INT
print("MORT" in string)
print("MORT" not in string)

#%% LOWERcase and UPPERcase 
print("mtg".upper())
print("MTG".lower())

#%% Checking 
print("mtg".isupper())
print("mTg".isupper())

print("mtg".islower())
print("mTg".islower())

print("".isupper())

#%% 
print("mtg".isalpha())
print("mtg1".isalnum())

print("20".isdecimal())
print("2.0".isdecimal())

print("Mtg".istitle())

#%% STARTSWITH
print("mtg".startswith("mt"))
print("mtg".startswith("tg"))

#%% JOIN
print(",".join(["MTG, CC"]))

#%%
print("MTG,CC".split(","))

#%%
print("   MORTGAGES    ".strip())
print("   MORTGAGES    ".lstrip())
print("   MORTGAGES    ".rstrip())
