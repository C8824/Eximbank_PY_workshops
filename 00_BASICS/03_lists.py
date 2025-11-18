#%% LISTS
# Container of multiple objects == elements
products = ["MORTGAGES", "CARDS", "OVERDRAFTS"]
products

#%%
#List length returns number of elements
len(products)

#%% LIST INDEX 
# REMEMBER: ZERO-index
products[0] # Getting a single element 

#%%[markdown]
#LIST SLICE - LIST of range from X:Y (exclusive of Y)
products[0:2]

#%% [markdown] 
#NEGINDEX - ELEMENT FROM THE BACK
products[-1]

#%% [markdown] 
#NEGINDEX + SLICE - Get list of elements 
products[-3:-1]

#%%
#FINDING an index via .index()
products.index("CARDS")

#%%
#Lists are MUTABLE => the contents can be changed/added/deleted
products[1] = "CREDIT CARDS"
products[1]

#%% 
#Lists can be concatenated same as strings
products_commercial = ["INVESTMENT LOANS"]
products + products_commercial

#%%
#Only lists can be concatenated!
# # INTENTIONAL ERROR 
# TypeError: can only concatenate list (not "str") to list
products + "INVESTMENT LOANS"

#%% 
#ADDing a list element to the last position
products.append("PERSONAL LOANS")
products

#%%
#ADDing a list element to any position 
#Equivalent as appending to len(list) position!
products.insert(3, "GREEN LOANS")
products

#%%
#EXTENDing a list with another iterable
#TODO: definition of iterables
products.extend(["INVESTMENT LOAN", "OPERATIONAL LOAN"])
products

#%% NEVER extend using a string, as it adds all elements of it
products.extend("PERSONAL LOANS")
products


#%%
#Or replicated same as strings
#Rarely used in practice...
products = ["MORTGAGES", "OVERDRAFTS"]
products * 3

#%%
#REMOVEing from lists via element
products.remove("PERSONAL LOANS")
products

#%%
#DELETEing from lists via index
del products[1]
products


#%%
#POPping means deleting AND immediately accessing a value
runoff_product = products.pop(0)
runoff_product

#%% FOR LOOPS with lists
for p in products:
    print(f"BT is offering {p}!")

#%% IN allows to check if object in list
"MORTGAGES" in products

#%% NOT IN 
"MORTGAGES" not in products

#%% ENUMERATE allows combining index and element
for index, element in enumerate(products):
    print(f"At index {index} are {element}")


#%% SORT -> Ascending by default
products.sort()
products

#%% SORT -> Descending as keyword
products.sort(reverse=True)
products

#%% REVERSE
products.reverse()

#%% COUNT elements in a list
products.count("MORTGAGES")


#%% ASSIGNing a list to a new variable does not create a new one
products_2 = products
products.append("GUARANTEE")
print(f"Products = {products}")
print(f"Products_2 = {products_2}")

#%% NESTing lists within lists
products = ["MORTGAGES", ["CREDIT CARDS", "DEBIT CARDS"]]
products

#%% COPY list properly
products_2 = products.copy()
products.append("GUARANTEE")
print(f"Products = {products}")
print(f"Products_2 = {products_2}")


tes=123
test=tes
tes=tes+1
print(test)