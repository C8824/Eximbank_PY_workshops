#%% [markdown]
# Dictionaries - Like lists, but with keys instead of indexes!
product_lookup = {"MTG": "MORTGAGES", "CC": "CREDIT CARDS", "OD": "OVERDRAFTS"}
product_lookup

#TODO: Adjust this based on the data?

#%% [markdown]
#Why do we use them? They allow us to access values via keys, simplyfing our life
product_lookup["MTG"]

#%%
#Accessing a non-existing key throws an error:
# product_lookup["MG"]

#%% GET to make sure you don't have to check
product_lookup.get("MG")

#%%
#Dictionaries are un-ordered => cannot slice them!
# INTENTIONAL ERROR 
product_lookup[0] # This would only work if we used integers as our keys!
product_lookup[0:2] # This is not possible


#%%  KEYS
product_lookup.keys()

#%% VALUES
product_lookup.values()

#%% ITEMS
product_lookup.items()

#%% SETDEFAULT as a fallback
product_lookup.setdefault("OTHER")
product_lookup.get("MG")

#%% NESTING - 
products_with_list = {"MTG": ["PRIVATE MORTGAGE", "MICRO MORTGAGES"],
}
products_with_list["MTG"]
# %%
