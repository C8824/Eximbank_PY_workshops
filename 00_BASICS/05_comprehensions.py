#%% BASIC SYNTAX
products = ["MORTGAGES", "CREDIT CARDS", "OVERDRAFTS"]
[p for p in products]

#%% FILTERing using if
[p for p in products if p in ["MORTGAGES"]]
#%%
[p for p in products if "MO" in p]

#%% IF ELSE 
cards = ["CREDIT CARDS"]
["CARDS" if p in cards else p for p in products]

#%% IF ELSE IF ELSE
cards = ["CREDIT CARDS"]
["CARDS" if p in cards else "MTG" if p.startswith("M") else p for p in products] #if p in "M" in p]

#%% 
clients = ["MICRO", "PRIVATE"]
[f"{c} {p}" for p in products for c in clients]
