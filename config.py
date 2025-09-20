class Config:
    SECRET_KEY = 'a1234567'
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'

class Develop_Config(Config):
    DEBUG=True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
    SECRET_KEY = 'a1234567'
    UPLOAD_FOLDER = 'uploads'


