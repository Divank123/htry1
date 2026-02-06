import sys
import os

# Add the parent directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from Backend.app import app

if __name__ == '__main__':
    app.run(debug=True, port=3000)