#%% OBJECTS in PYTHON
42
type(42) # type() shows the type of the specified object
help(42) # help() shows a snippet 
dir(42) # dir() lists the the internal attributes and methods of the object
# Attribute == internal property (no brackets )
# Method == internal function (brackets)

#%% [markdown] 
## BASIC INTERNAL DATA TYPES
### Integers 
type(42)
## Floating-point
type(42.0)
## Strings
type("42")

#%% OPERATORS in ORDER
# **    Exponent (to the power of)
2**3

#%%
# %     Modulo (remainder)
8%3

#%%
# //    Integer division (i.e. floored to zero)
8//3

#%%
# /     Division
8/3

#%%
# *     Multiplication
2*3

#%%
# -     Subtraction
8-2

#%%
# +     Addition
2+3

#%%
# Order can be adjust via Paretheses
2+(8/3)

#%% VARIABLE NAMES
s = "Bank"
i = 42

#%%
# ALLOWED:
# bankName -> Most used in practice 
# bank_name -> Recomended by PEP 8: "formatting bible"
# BANKNAME -> Allowed only if GLOBAL == CONSTANT variable 

# ALLOWED BUT NOT RECOMMENDED:
# BankName
# Bank_Name

# NOT ALLOWED:
#   1_s - cannot start with number
#   s 1 -> cannot include spaces or other special chars
#   def, True, False -> reserved keywords in Python

#%% STRING HANDLING
# + Concatenation
s + "T"
s + s
# * Replication
s * 3

# Increment
s+="T"
i+=1


#%% TYPICAL PROGRAM
# print()
print(s)
print(i)

# F-strings
print(f"{s}_T")

# len() - How to find number of elements in a python object
#NOTE: This is a SAS COUNTW() equivalent!
len(s) # Number of characters in a string

# INTENTIONAL ERROR 
# TypeError: object of type 'int' has no len()

len(i) # Integers have no length! 

#Only objects that consist of elements have a length! 

s + i # This is not allowed, only strings can be concatenated!
s + str(i) # We need to cast the integer to a string
i + int("2") # We can also cast it the other way around
i + int(s) # As long as the string has a numeric equivalent!


#%% BOOLEAN & COMPARISONS
help(False)
help(True)

#%%
print(True & True)
print(True & False)
print(True | False)
print(not True)

#%%
# Comparison 
string = "42"
integer = 42
float_ = 42.0
print(float_ == integer)
print(string == integer)
print(string == float_)

#%%
print(float_ != integer)
print(float_ < integer)
print(float_ <= integer)
print(float_ >= integer)
print(float_ > integer)

#%% PROGRAM FLOW
# BLOCKS & INDENTATION
# Python doesn't use any sort of ";" equivalent, only blocks/indentation
# Indentation == tabs! (Technically 4 spaces, but Python does it for you)
integer=33
# IF, ELSE, ELIF
if integer == 42:
    print("The answer to life, the universe, and everything")
elif integer == 24:
    print("Reverse of the answer to life, the universe, and everything")
else:
    print("Not the answer!")

#%% FOR loop is the simple way to repeat tasks
for i in range(0, 2):
    print(f"Running iteration {i+1}")
# NOTE: Python is zero-indexed!
# NOTE: Most Python "ranges" are exclusive in the upper bound
# NOTE: This means the difference equals the length 2-0 => 2

#%% 
for i in range(1, 3):
    print(f"Running iteration {i}")
# NOTE: This means the difference equals the length 3-1 => 2

#%% RANGE has a optional STEP argument
for i in range(1, 6, 'r'):
    print(f"Running iteration {i}")


#%% WHILE is a loop until some condition is met
i = 1
while i < 4:
    print(f"Running iteration {i}")
    i += 1

#%% BREAK - use to end loop once desired condition is met
i = 1
while i < 4:
    print(f"Running iteration {i}")
    if i == 2:
        print("Finished optimization!")
        break
    i += 1

#%% CONTINUE - use to include
for i in range(0, 4):
    if i % 2 == 0:
        print("Special iteration increase!")
        continue
    i += 1
    print(f"Running iteration {i}")
