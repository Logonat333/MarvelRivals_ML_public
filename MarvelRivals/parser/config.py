import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMEDRIVER_PATH = os.getenv('CHROMEDRIVER_PATH', os.path.join(BASE_DIR, 'chromedriver', 'chromedriver'))
DATA_DIR = os.getenv('DATA_DIR', os.path.join(BASE_DIR, 'data'))

