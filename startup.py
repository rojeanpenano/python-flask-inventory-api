import sys
import os

# Insert the path to the .python_packages folder so Azure Functions can find Flask and others
site_packages = os.path.join(os.getcwd(), '.python_packages', 'lib', 'site-packages')
if site_packages not in sys.path:
    sys.path.insert(0, site_packages)