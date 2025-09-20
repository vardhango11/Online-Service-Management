from flask import Flask,render_template,redirect,url_for,request,session,flash
from werkzeug.security import generate_password_hash,check_password_hash
from sqldb import db
from model import User, Professional, Service, Request, Group
from functools import wraps
from config import Develop_Config
import os
import datetime
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

app = Flask(__name__)
app.config.from_object(Develop_Config)
db.init_app(app)
with app.app_context():
    db.create_all()
    user = User.query.all()
    if not user:
        user = User(name='admin',username='admin',admin=True,ban=False,passh=generate_password_hash('admin'))
        db.session.add(user)
        db.session.commit()

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/login',methods=['POST'])
def login_post():
    username = request.form.get('username')
    password = request.form.get('pwd')
    rtype = request.form.get('type')
    user = User.query.filter_by(username=username).first()
    pro = Professional.query.filter_by(username=username).first()
    if rtype =='user':
        if not user :
            flash('User Account does not exist')
            return redirect(url_for('login'))
        
        if user.ban :
            flash('Your account is banned')
            return redirect(url_for('login'))

        if not check_password_hash(user.passh,password):
            flash('Wrong Password')
            return redirect(url_for('login'))
        if (user.admin):
            session['id'] = user.id
            session['role'] = 'admin'
            return redirect(url_for('dashboard_admin'))
        session['id'] = user.id
        session['role'] = 'user'
        return redirect(url_for('dashboard'))
    else:
        if not pro:
            flash('Account does not exist')
            return redirect(url_for('login'))
        
        if not pro.status:
            flash('Your Professional account is under verification. Please Login Later')
            return redirect(url_for('login'))

        if not check_password_hash(pro.passh,password):
            flash('Wrong Password')
            return redirect(url_for('login'))
        
        session['id'] = pro.id
        session['role'] = 'pro'
        return redirect(url_for('pro_dashboard'))

@app.route('/register_user')
def reg_user():
    return render_template('register_user.html')

@app.route('/register_proff')
def reg_proff():
    groups = Group.query.all()
    return render_template('register_proff.html',groups=groups)

@app.route('/register_user', methods=['POST'])
def reg_user_post():
    username = request.form.get('username')
    password = request.form.get('pwd')
    cpassword = request.form.get('cpwd')
    pincode = request.form.get('pincode')
    addr = request.form.get('addr')
    name = request.form.get('name')
    user = User.query.filter_by(username=username).first()
    user2 = Professional.query.filter_by(username=username).first()
    if cpassword != password:
        flash('Please Confirm Your Password Correctly')
        return redirect(url_for('reg_user'))
    if (user or user2):
        flash('Username already taken')
        return redirect(url_for('reg_user'))
    else:
        passh =  generate_password_hash(password)
        user = User(name = name,username = username,passh =passh,addr = addr,pincode=pincode,admin=False)
        db.session.add(user)
        db.session.commit()
        flash('Registration Successful')
        return redirect(url_for('login'))

@app.route('/register_proff', methods=['POST'])
def reg_proff_post():
    username = request.form.get('username')
    password = request.form.get('pwd')
    cpassword = request.form.get('cpwd')
    exp = request.form.get('exp')
    gid = request.form.get('gid')
    name = request.form.get('name')
    user = User.query.filter_by(username=username).first()
    user2 = Professional.query.filter_by(username=username).first()
    group = Group.query.get(gid)
    if not group:
        return redirect(url_for('reg_proff'))
    if cpassword != password:
        flash('Please Confirm Your Password Correctly')
        return redirect(url_for('reg_proff'))
    if (user or user2):
        flash('Username already taken')
        return redirect(url_for('reg_proff'))
    else:
        if 'file' not in request.files:
            flash('CV or Resume not uploaded')
            return redirect(url_for('reg_proff'))
        
        file = request.files['file']
        if file.filename == "":
            flash('Please upload a valid CV/Resume')
            return redirect(url_for('reg_proff'))
        
        filename = "cv" + f"_{username}" + ".pdf"
        path = "staic/uploads/" + filename
        file.save(path)
        passh =  generate_password_hash(password)
        path = "uploads/" + filename
        user2 = Professional(name = name,username = username,passh =passh,gid=gid,experience = exp,speciality=group.name,file = path)
        db.session.add(user2)
        db.session.commit()
        flash('Registration Succesful')
        return redirect(url_for('login'))

def login_req(f):
    @wraps(f)
    def function(*args, **kwargs):
        if 'id' not in session:
            flash('Unauthorised access denied')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return function

def admin_req(f):
    @wraps(f)
    def function(*args, **kwargs):
        if 'id' not in session:
            flash('Unauthorised access denied')
            return redirect(url_for('login'))
        else:
            user = User.query.filter_by(id = session['id']).first()
            if(user.admin):
                return f(*args, **kwargs)
            else:
                return redirect(url_for('login'))
    return function

@app.route('/dashboard')
@login_req
def dashboard():
    id = session.get('id')
    role = session['role']
    if role == 'user':
        user = User.query.get(id)
        services = Service.query.all()
        groups =Group.query.all()
        if not user:
            return redirect(url_for('login'))
        return render_template('dashboard.html',user=user,services = services,groups = groups)
    else:
        return redirect(url_for('login'))

@app.route('/pro_dashboard')
@login_req
def pro_dashboard():
    id = session.get('id')
    professional = Professional.query.get(id)
    if not professional:
        return redirect(url_for('login'))
    group = professional.cat.id
    service = Service.query.filter_by(gid=group).all()
    sids = [s.id for s in service]
    requests = Request.query.filter(Request.sid.in_(sids)).all()
    allreq = professional.requests
    groups =Group.query.all()
    return render_template('prof_dashboard.html',pro=professional,requests = requests,allreq = allreq)

@app.route('/accept/<int:rid>')
@login_req
def accept(rid):
    id = session.get('id')
    professional = Professional.query.get(id)
    if not professional:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    req = Request.query.get(rid)
    if not req:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    req.status = 0
    req.pid = id
    db.session.commit()
    return redirect(url_for('pro_dashboard'))

@app.route('/show_review/<int:id>')
@login_req
def show_review(id):
    req = Request.query.get(id)
    pid = session.get('id')
    pro = Professional.query.get(pid)
    if not req:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    if not pro:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    return render_template('show_review.html',req = req,pro=pro)

@app.route('/show_req/<int:id>')
@login_req
def show_req(id):
    pid = session.get('id')
    pro = Professional.query.get(pid)
    req = Request.query.get(id)
    if not req:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    user = User.query.get(req.cid)
    return render_template('show_req.html',req = req,user=user,pro=pro)


@app.route('/pro_profile')
@login_req
def pro_profile():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    return render_template('pro_profile.html',pro=pro)

@app.route('/pro_edit_profile')
@login_req
def pro_edit_profile():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    return render_template('pro_edit_profile.html', pro = pro)

@app.route('/pro_edit_profile', methods =['POST'])
@login_req
def pro_edit_profile_post():
    id = session.get('id')
    pro = Professional.query.get(id)
    name = request.form['name']
    exp = request.form['exp']
    if not pro:
        flash('Request not Found')
        return redirect(url_for('pro_dashboard'))
    pro.name = name
    pro.experience = exp
    if 'file' not in request.files:
            return redirect(url_for('pro_dashboard'))
        
    file = request.files['file']
    if file.filename == "":
        flash('Invalid File uploaded')
        return redirect(url_for('pro_dashboard'))
    
    filename = "cv" + f"_{pro.username}" + ".pdf"
    path = "uploads/" + filename
    pro.file = path
    path = "static/uploads/" + filename
    file.save(path)
    db.session.commit()
    flash('Profile edited succesfully')
    return redirect(url_for('pro_profile'))

@app.route('/pro_change_pass')
@login_req
def pro_change_pass():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        return redirect(url_for('pro_dashboard'))
    return render_template('pro_change_pass.html', pro = pro)

@app.route('/pro_change_pass', methods =['POST'])
@login_req
def pro_change_pass_post():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        return redirect(url_for('pro_dashboard'))
    passh = request.form['pass']
    npass = request.form['npass']
    cpass = request.form['cpass']
    if check_password_hash(pro.passh,passh):
        if npass == cpass:
            pro.passh = generate_password_hash(npass)
            db.session.commit()
            return redirect(url_for('pro_profile'))
    return redirect(url_for('pro_profile'))


@app.route('/pro_search/')
@login_req
def pro_search():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        return redirect(url_for('pro_dashboard'))
    return render_template('pro_search.html',pro=pro)

@app.route('/pro_search/', methods=['POST'])
@login_req
def pro_search_post():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        return redirect(url_for('pro_dashboard'))
    
    cat = int(request.form.get('search'))
    text = request.form.get('text')
    return redirect(url_for('pro_result',cat = cat,text=text))
    
@app.route('/pro_result/<int:cat>/<string:text>')
@login_req
def pro_result(cat,text):
    id = session.get('id')
    pro = Professional.query.get(id)
    users = None
    requests = None
    services = None
    if not (cat >=1 and cat <=5):
        flash('Request not Found')
        return redirect(url_for('pro_search'))
    if not pro:
        return redirect(url_for('pro_dashboard'))
    if cat == 1:
        pin = int(text)
        users = User.query.filter_by(pincode = pin).all()
        return render_template('pro_result.html',cat=cat,text=text,pro=pro,users=users,requests=requests)
    if cat == 2:
        requests = Request.query.filter(Request.bookdate.ilike(f'%{text}%')).all()
        return render_template('pro_result.html',cat=cat,text=text,pro=pro,users=users,requests=requests)
    if cat == 3:
        users = User.query.filter(User.username.ilike(f'%{text}%')).all()
        return render_template('pro_result.html',cat=cat,text=text,pro=pro,users=users,requests=requests)

@app.route('/pro_result/<int:cat>/<string:text>', methods=['POST'])
@login_req
def pro_result_post(cat,text):
    cat = int(request.form.get('search'))
    text = request.form.get('text')
    return redirect(url_for('pro_result',cat = cat,text=text))
    

@app.route('/pro_summary')
def pro_summary():
    id = session.get('id')
    pro = Professional.query.get(id)
    if not pro:
        return redirect(url_for('pro_dashboard'))
    
    d = {5:0,1:0,2:0,3:0,4:0}
    req = pro.requests
    if not req:
        flash('No requests detected')
        return redirect(url_for('pro_dashboard'))
    tot = 0
    pend = 0
    accept = 0
    compl = 0
    for r in req:
        tot += 1
        d[r.rating] += 1
        if r.status == 1:
            compl +=1
        elif r.status == 0:
            accept +=1
        else:
            pend +=1

    fields = ['Completed','Accepted','Pending']
    values = [compl,accept,pend]
    colors = ['green','blue','red']
    plt.bar(fields,values,color = colors)
    plt.xlabel('Fields')
    plt.ylabel('Values')
    path = 'static/images/summary.png'
    plt.savefig(path)
    plt.close()
    labels = ['1','2','3','4','5']
    slices = [d[1],d[2],d[3],d[4],d[5]]
    plt.pie(slices,labels=labels,autopct='%1.1f%%',startangle=90)
    plt.title('Rating Distribution')
    plt.axis('equal')
    path = 'static/images/summary1.png'
    plt.savefig(path)
    plt.close()
    return render_template('pro_summary.html',pro=pro)

@app.route('/book/<int:sid>')
@login_req
def book(sid):
    id = session.get('id')
    user = User.query.get(id)
    service = Service.query.get(sid)

    if not user :
        return redirect(url_for('login'))
    if not service:
        flash('Invalid Request')
        return redirect(url_for('dashboard'))
    
    datef = datetime.date.today()
    date = datef.strftime("%d-%m-%Y")
    req = Request(sid=service.id,cid=user.id,status=-1,bookdate=date)
    db.session.add(req)
    db.session.commit()

    return redirect(url_for('dashboard'))

@app.route('/cancel/<int:id>')
@login_req
def cancel(id):
    req = Request.query.get(id)
    cid = session.get('id')
    user = User.query.get(cid)
    if not req:
        flash('Invalid Request')
        return redirect(url_for('dashboard'))
    if not user :
        return redirect(url_for('login'))
    db.session.delete(req)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/complete/<int:id>')
@login_req
def complete(id):
    req = Request.query.get(id)
    cid = session.get('id')
    user = User.query.get(cid)
    if not req or not req.pro:
        flash('Invalid Request')
        return redirect(url_for('dashboard'))
    if req.status == 0:
        req.status = 1
        db.session.commit()
        return redirect(url_for('review',id = id))
    return redirect(url_for('dashboard',id = cid))

@app.route('/review/<int:id>')
@login_req
def review(id):
    req = Request.query.get(id)
    if not req:
        flash('Invalid Request')
        return redirect(url_for('dashboard'))
    return render_template('review.html', req = req)

@app.route('/review/<int:id>', methods=['POST'])
@login_req
def review_post(id):
    req = Request.query.get(id)
    cid = session.get('id')
    user = User.query.get(cid)
    if not user or not req:
        flash('Invalid Request')
        return redirect(url_for('dashboard'))
    rating = request.form['rating']
    review = request.form['review']
    if not rating:
        flash('Please rate the service')
        return redirect(url_for('review', id = id))
    req.rating = rating
    req.review = review
    db.session.commit()
    if user:
        return redirect(url_for('dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/profile_user')
@login_req
def profile():
    id = session.get('id')
    role = session.get('role')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('login'))
    if role == 'admin':
        return render_template('profile_admin.html',user=user)
    return render_template('profile.html', user = user)

@app.route('/edit_profile')
@login_req
def edit_profile():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard'))
    return render_template('edit_profile.html', user = user)

@app.route('/edit_profile', methods =['POST'])
@login_req
def edit_profile_post():
    id = session.get('id')
    user = User.query.get(id)
    name = request.form['name']
    addr = request.form['addr']
    pin = request.form['pin']
    if not user:
        return redirect(url_for('dashboard'))
    user.name = name
    user.addr = addr
    user.pincode = pin
    db.session.commit()
    return redirect(url_for('profile',id = user.id))

@app.route('/change_pass')
@login_req
def change_pass():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard'))
    return render_template('change_pass.html', user = user)

@app.route('/change_pass', methods =['POST'])
@login_req
def change_pass_post():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard'))
    passh = request.form['pass']
    npass = request.form['npass']
    cpass = request.form['cpass']
    if check_password_hash(user.passh,passh):
        if npass == cpass:
            user.passh = generate_password_hash(npass)
            db.session.commit()
            flash('Password changed succesfully')
            return redirect(url_for('profile'))
    flash('Error Detected. Password not changed')
    return redirect(url_for('profile'))

@app.route('/search/')
@login_req
def search():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard'))
    return render_template('search.html',user=user)

@app.route('/search/', methods =['POST'])
@login_req
def search_post():
    id = session.get('id')
    user = User.query.get(id)
   
    if not user:
        return redirect(url_for('dashboard'))
    
    cat = int(request.form.get('search'))
    text = request.form.get('text')
    return redirect(url_for('result',cat=cat,text=text))


@app.route('/result/<int:cat>/<string:text>')
@login_req
def result(cat,text):
    id = session.get('id')
    user = User.query.get(id)
    users = None
    groups = None
    services = None
    if not user:
        return redirect(url_for('dashboard'))
    
    if not (cat >=1 and cat <=5):
        flash('Request not Found')
        return redirect(url_for('search'))

    if cat == 1:
        groups = Group.query.filter(Group.name.ilike(f'%{text}%')).all()
        return render_template('result.html',cat=cat,text=text,user=user,users=users,groups=groups,services=services)
    if cat == 2:
        services = Service.query.filter(Service.about.ilike(f'%{text}%')).all()
        return render_template('result.html',cat=cat,text=text,user=user,users=users,groups=groups,services=services)
    
@app.route('/result/<int:cat>/<string:text>',methods = ['POST'])
@login_req
def result_post(cat,text):
    cat = int(request.form.get('search'))
    text = request.form.get('text')
    return redirect(url_for('result',cat=cat,text=text))

@app.route('/summary')
@login_req
def summary():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard'))
    req = user.requests
    if not req:
        flash('No requests detected')
        return redirect(url_for('dashboard'))
    tot = 0
    pend = 0
    accept = 0
    compl = 0
    for r in req:
        tot += 1
        if r.status == 1:
            compl +=1
        elif r.status == 0:
            accept +=1
        else:
            pend +=1
    fields = ['Completed','Accepted','Pending']
    values = [compl,accept,pend]
    colors = ['green','blue','red']
    
    plt.bar(fields,values,color = colors)
    plt.xlabel('Fields')
    plt.ylabel('Values')
    path = 'static/images/summary.png'
    plt.savefig(path)
    plt.close()
    return render_template('summary.html',user=user)

@app.route('/logout')
@login_req
def logout():
    id = session.get('id')
    session.clear()
    session.pop(id,None)
    flash('Logged Out Succesfully')
    return redirect(url_for('login'))

@app.route('/admin_dashboard')
@admin_req
def dashboard_admin():
    id = session.get('id')
    users = User.query.all()
    professionals = Professional.query.all()
    services = Service.query.all()
    group = Group.query.all()
    return render_template('admin_dashboard.html',professionals=professionals,users=users,groups=group)

@app.route('/add_serv/<int:id>')
@admin_req
def add_serv(id):
    groups = Group.query.all()
    group  = Group.query.get(id)
    if not group:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    return render_template('add_serv.html',groups = groups,cat=group)

@app.route('/add_serv/<int:id>', methods=['POST'])
@admin_req
def add_serv_post(id):
    name = request.form.get('name')
    price = request.form.get('price')
    about = request.form.get('about')
    gid = request.form.get('gid')
    service = Service(name=name, price=price, about=about,gid=gid)
    db.session.add(service)
    db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/add_group')
@admin_req
def add_group():
    return render_template('add_group.html')

@app.route('/add_group', methods= ['POST'])
@admin_req
def add_group_post():
    name = request.form.get('name')
    about = request.form.get('about')
    group = Group.query.filter_by(name = name).first()
    if group:
        flash('Group name already exists')
        return render_template('add_group.html')
    if not name:
        flash('Please fill name field')
        return render_template('add_group.html')
    
    newg = Group(name=name,about=about)
    db.session.add(newg)
    db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/del/<int:id>')
@admin_req
def delete(id):
    group = Group.query.get(id)
    if not group:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    services = Service.query.filter_by(gid = group.id)
    return render_template('del_serv.html', services=services)

@app.route('/del_serv/<int:id>')
@admin_req
def del_serv(id):
    service = Service.query.get(id)
    if not service:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    reqs = service.requests
    for req in reqs:
        db.session.delete(req)
    db.session.delete(service)
    db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/del_group/<int:id>')
@admin_req
def delete_group(id):
    group = Group.query.get(id)
    if not group:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    
    services = group.services
    for service in services:
        reqs = service.requests
        for req in reqs:
            db.session.delete(req)

    db.session.delete(group)
    db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/edit')
@admin_req
def edit():
    services = Service.query.all()
    return render_template('edit_serv.html', services=services)

@app.route('/edit_serv/<int:id>')
@admin_req
def edit_serv(id):
    service = Service.query.get(id)
    if not service:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    return render_template('edit.html',service=service)

@app.route('/edit_serv/<int:id>',methods=['POST'])
@admin_req
def edit_serv_post(id):
    service = Service.query.get(id)
    if not service:
        flash('Invalid Request')
        return redirect(url_for('dashboard_admin'))
    name = request.form.get('name')
    price = request.form.get('price')
    about = request.form.get('about')
    service.name = name
    service.price = price
    service.about = about
    
    db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/show/<int:id>')
@login_req
def show(id):
    service = Service.query.get(id)
    return render_template('show.html', service=service)

@app.route('/ban/<int:id>')
@admin_req
def ban(id):
    user = User.query.get(id)
    if not user.admin:
        user.ban = True
        db.session.commit()
    
    return redirect(url_for('dashboard_admin'))

@app.route('/unban/<int:id>')
@admin_req
def unban(id):
    user = User.query.get(id)
    if user:
        user.ban = False
        db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/approve/<int:id>')
@admin_req
def approve(id):
    pro = Professional.query.get(id)
    if pro:
        pro.status = True
        db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/unapprove/<int:id>')
@admin_req
def unapprove(id):
    pro = Professional.query.get(id)
    if pro:
        pro.status = False
        db.session.commit()
    return redirect(url_for('dashboard_admin'))

@app.route('/admin_search/')
@admin_req
def admin_search():
    id = session.get('id')
    user = User.query.get(id)
    if not user:
        return redirect(url_for('dashboard_admin'))
    return render_template('admin_search.html')

@app.route('/admin_search/',methods = ['POST'])
@admin_req
def admin_search_post():
    id = session.get('id')
    user = User.query.get(id)
    
    if not user:
        return redirect(url_for('dashboard_admin'))
    
    cat = request.form.get('search')
    text = request.form.get('text')
    return redirect(url_for('admin_result',cat=cat,text=text))
    
@app.route('/admin_result/<int:cat>/<string:text>')
@admin_req
def admin_result(cat,text):
    users = None
    pros = None
    groups = None
    services = None

    if not (cat >=1 and cat <=5):
        flash('Request not Found')
        return redirect(url_for('pro_search'))

    if cat == 1:
        groups = Group.query.filter(Group.name.ilike(f'%{text}%')).all()
        return render_template('admin_result.html',cat=cat,text=text,user=user,users=users,groups=groups,pros=pros,services=services)
    if cat == 2:
        services = Service.query.filter(Service.about.ilike(f'%{text}%')).all()
        return render_template('admin_result.html',cat=cat,text=text,user=user,users=users,groups=groups,pros=pros,services=services)
    if cat == 3:
        users = User.query.filter(User.username.ilike(f'%{text}%')).all()
        return render_template('admin_result.html',cat=cat,text=text,user=user,users=users,groups=groups,pros=pros,services=services)
    if cat == 4:
        pros = Professional.query.filter(Professional.username.ilike(f'%{text}%')).all()
        return render_template('admin_result.html',cat=cat,text=text,user=user,users=users,groups=groups,pros=pros,services=services)


@app.route('/admin_result/<int:cat>/<string:text>', methods=['POST'])
@admin_req
def admin_result_post(cat,text):
    cat = request.form.get('search')
    text = request.form.get('text')
    return redirect(url_for('admin_result',cat=cat,text=text))

@app.route('/admin_summary/')
@admin_req
def summary_admin():
    user = User.query.get(1)
    req = Request.query.all()

    if not req:
        flash('No Requests detected')
        return redirect(url_for('dashboard_admin'))
    
    d = {5:0,1:0,2:0,3:0,4:0}
    tot = 0
    pend = 0
    accept = 0
    compl = 0
    for r in req:
        tot += 1
        if r.status == 1:
            d[r.rating]+=1
            compl +=1
        elif r.status == 0:
            accept +=1
        else:
            pend +=1

    fields = ['Completed','Accepted','Pending']
    values = [compl,accept,pend]
    colors = ['green','blue','red']
    plt.bar(fields,values,color = colors)
    plt.xlabel('Fields')
    plt.ylabel('Values')
    path = 'static/images/summary.png'
    plt.savefig(path)
    plt.close()

    labels = ['1','2','3','4','5']
    slices = [d[1],d[2],d[3],d[4],d[5]]
    if sum(slices)==0:
        slices = [1]*5
        labels = ['No Ratings']*5

    plt.pie(slices,labels=labels,autopct='%1.1f%%',startangle=90)
    plt.axis('equal')
    path = 'static/images/summary1.png'
    plt.savefig(path)
    plt.close()
    return render_template('admin_summary.html')

if __name__=="__main__":
    app.run(debug=True)

