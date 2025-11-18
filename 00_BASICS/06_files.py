#%% [markdown]
# Files and filepaths
from pathlib import Path
import os
os.getcwd()
#%% BACKSLASHES work as excape characters, so need \ 
Path(r"/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops/")

#%% FORWARD slashes are used internally in windows
Path('/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops')

#%% CURRENT WORKING DIRECTORY
os.getcwd()

#%% HOME DIRECTORY
Path.home()

#%% ABSOLUTE PATHS
Path(r'/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops/06_files.py')

#%% RELATIVE PATHS
Path("06_files.py")

#%% OS.MAKEDIRS to create a new folder
os.makedirs('/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops/outputs/calibration')

#%% PATH contents
path = Path(r'/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops/')
print(path.anchor)
print(path.parent)
print(path.name)
print(path.stem)
print(path.suffix)
print(path.drive)

#%% PARENTS contain the entire history
print(path.parents[0])
print(path.parents[1])
print(path.parents[2])
print(path.parents[3])


#%% FOLDER CONTENTS
os.listdir()
os.listdir(path.parents[0])

#%% FILESIZE
os.path
os.path.getsize(path)
# %%
