import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = 'your_secret_key'  # Replace with a random string
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'grievances.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

