from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash
from sqldb import db

class User(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(64), unique = True)
    name = db.Column(db.String(64), nullable = True)
    passh = db.Column(db.String(256), nullable = False)
    pincode = db.Column(db.Integer, nullable = True)
    addr = db.Column(db.String(200),nullable = True)
    admin = db.Column(db.Boolean,nullable = False, default = False)
    ban = db.Column(db.Boolean,default = False)
    requests = db.relationship('Request',backref = 'user',lazy = True,cascade = 'all, delete-orphan')
    


class Professional(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(64), unique = True)
    gid = db.Column(db.Integer,db.ForeignKey('group.id'),nullable=False)
    status = db.Column(db.Boolean,default=False)
    name = db.Column(db.String(64), nullable = True)
    passh = db.Column(db.String(256), nullable = False)
    experience = db.Column(db.Integer, nullable = False)
    speciality = db.Column(db.String(64), nullable = False)
    requests = db.relationship('Request',backref = 'pro',lazy = True,cascade = 'all, delete-orphan')
    file = db.Column(db.String(100),default = '')

    
class Request(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    sid = db.Column(db.Integer,db.ForeignKey('service.id'),nullable = False)
    cid = db.Column(db.Integer,db.ForeignKey('user.id'),nullable = False)
    pid = db.Column(db.Integer,db.ForeignKey('professional.id'),nullable = True)
    status = db.Column(db.Integer,default = -1) #-1 for pending | 0 for accepted | 1 for done
    bookdate = db.Column(db.String(20))
    service = db.relationship('Service',backref = 'requests',lazy = True)
    rating = db.Column(db.Integer,nullable = True )
    review = db.Column(db.String(100),default = '')
    

class Service(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    gid = db.Column(db.Integer,db.ForeignKey('group.id'))
    name = db.Column(db.String(20),nullable = False,unique = True)
    price = db.Column(db.Float,nullable = False)
    about = db.Column(db.String(100),default = '')
    
class Group(db.Model):
    id = db.Column(db.Integer, primary_key = True)
    name = db.Column(db.String(20),nullable = False,unique = True)
    about = db.Column(db.String(100),default = '')
    services =  db.relationship('Service',backref = 'group',lazy = True,cascade = 'all, delete-orphan')
    professionals = db.relationship('Professional',backref = 'cat',lazy = True,cascade = 'all, delete-orphan')



    