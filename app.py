import os
from datetime import date, datetime
from functools import wraps
from flask import Flask, jsonify, redirect, render_template, request, url_for, flash
from flask_login import LoginManager, UserMixin, current_user, login_user, logout_user, login_required
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect, generate_csrf
from sqlalchemy import func
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, instance_relative_config=True)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret-key"),
 SQLALCHEMY_DATABASE_URI="sqlite:///" + os.path.join(app.instance_path, "taskflow.db"),
 SQLALCHEMY_TRACK_MODIFICATIONS=False, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
os.makedirs(app.instance_path, exist_ok=True)
db=SQLAlchemy(app); login_manager=LoginManager(app); login_manager.login_view="login"; csrf=CSRFProtect(app)

class User(UserMixin,db.Model):
 id=db.Column(db.Integer,primary_key=True)
 username=db.Column(db.String(40),unique=True,nullable=False)
 email=db.Column(db.String(120),unique=True,nullable=False)
 password_hash=db.Column(db.String(255),nullable=False)
 created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
 tasks=db.relationship("Task",backref="owner",cascade="all, delete-orphan")
 def set_password(self,p): self.password_hash=generate_password_hash(p)
 def check_password(self,p): return check_password_hash(self.password_hash,p)

class Task(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 title=db.Column(db.String(120),nullable=False)
 description=db.Column(db.String(1000),default="",nullable=False)
 priority=db.Column(db.String(10),default="medium",nullable=False)
 status=db.Column(db.String(20),default="todo",nullable=False)
 due_date=db.Column(db.Date,nullable=True)
 created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
 user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)

@login_manager.user_loader
def load_user(uid): return db.session.get(User,int(uid))
@app.context_processor
def inject_csrf(): return {"csrf_token":generate_csrf}
@app.get("/")
def index(): return redirect(url_for("dashboard" if current_user.is_authenticated else "login"))

@app.route("/register",methods=["GET","POST"])
def register():
 if current_user.is_authenticated: return redirect(url_for("dashboard"))
 if request.method=="POST":
  username=request.form.get("username","").strip(); email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
  if not 3<=len(username)<=40: flash("Username must be between 3 and 40 characters.","error")
  elif "@" not in email or len(email)>120: flash("Enter a valid email address.","error")
  elif len(password)<8: flash("Password must be at least 8 characters.","error")
  elif User.query.filter(func.lower(User.username)==username.lower()).first(): flash("That username is already taken.","error")
  elif User.query.filter_by(email=email).first(): flash("An account with that email already exists.","error")
  else:
   user=User(username=username,email=email); user.set_password(password); db.session.add(user); db.session.commit(); login_user(user)
   flash("Your account is ready. Welcome to TaskFlow!","success"); return redirect(url_for("dashboard"))
 return render_template("register.html")

@app.route("/login",methods=["GET","POST"])
def login():
 if current_user.is_authenticated: return redirect(url_for("dashboard"))
 if request.method=="POST":
  identity=request.form.get("identity","").strip(); password=request.form.get("password","")
  user=User.query.filter((func.lower(User.username)==identity.lower())|(func.lower(User.email)==identity.lower())).first()
  if user and user.check_password(password): login_user(user); return redirect(url_for("dashboard"))
  flash("Incorrect username/email or password.","error")
 return render_template("login.html")

@app.post("/logout")
@login_required
def logout(): logout_user(); return redirect(url_for("login"))
@app.get("/dashboard")
@login_required
def dashboard(): return render_template("dashboard.html")

def api_auth(view):
 @wraps(view)
 @login_required
 def wrapped(*args,**kwargs): return view(*args,**kwargs)
 return wrapped

def serialize_task(t):
 return {"id":t.id,"title":t.title,"description":t.description,"priority":t.priority,"status":t.status,
 "due_date":t.due_date.isoformat() if t.due_date else None,
 "overdue":bool(t.due_date and t.due_date<date.today() and t.status!="done")}

@app.get("/api/tasks")
@api_auth
def get_tasks():
 rows=Task.query.filter_by(user_id=current_user.id).order_by(Task.created_at.desc()).all()
 return jsonify([serialize_task(t) for t in rows])

@app.post("/api/tasks")
@api_auth
def create_task():
 data=request.get_json(silent=True) or {}; title=str(data.get("title","")).strip(); description=str(data.get("description","")).strip(); priority=data.get("priority","medium")
 try: due=date.fromisoformat(data["due_date"]) if data.get("due_date") else None
 except (TypeError,ValueError): return jsonify(error="Enter a valid due date."),400
 if not title or len(title)>120: return jsonify(error="Task title is required (maximum 120 characters)."),400
 if len(description)>1000: return jsonify(error="Description must be 1,000 characters or fewer."),400
 if priority not in ("low","medium","high"): return jsonify(error="Choose a valid priority."),400
 task=Task(title=title,description=description,priority=priority,due_date=due,user_id=current_user.id)
 db.session.add(task); db.session.commit(); return jsonify(serialize_task(task)),201

@app.patch("/api/tasks/<int:task_id>")
@api_auth
def update_task(task_id):
 task=Task.query.filter_by(id=task_id,user_id=current_user.id).first_or_404(); data=request.get_json(silent=True) or {}
 if "title" in data:
  value=str(data["title"]).strip()
  if not value or len(value)>120: return jsonify(error="Task title must be between 1 and 120 characters."),400
  task.title=value
 if "description" in data:
  value=str(data["description"]).strip()
  if len(value)>1000: return jsonify(error="Description is too long."),400
  task.description=value
 if "priority" in data:
  if data["priority"] not in ("low","medium","high"): return jsonify(error="Choose a valid priority."),400
  task.priority=data["priority"]
 if "status" in data:
  if data["status"] not in ("todo","in_progress","done"): return jsonify(error="Choose a valid status."),400
  task.status=data["status"]
 if "due_date" in data:
  try: task.due_date=date.fromisoformat(data["due_date"]) if data["due_date"] else None
  except (TypeError,ValueError): return jsonify(error="Enter a valid due date."),400
 db.session.commit(); return jsonify(serialize_task(task))

@app.delete("/api/tasks/<int:task_id>")
@api_auth
def delete_task(task_id):
 task=Task.query.filter_by(id=task_id,user_id=current_user.id).first_or_404()
 db.session.delete(task); db.session.commit(); return jsonify(message="Task deleted.")

with app.app_context(): db.create_all()
if __name__=="__main__": app.run(debug=True)
