import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'some-long-random-string-1234567890')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///bookstore.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
