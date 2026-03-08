
from flask import Flask, render_template, request, redirect, session, flash
import sqlite3, os
import numpy as np

try:
    import PyPDF2
except:
    PyPDF2=None

from sklearn.linear_model import LogisticRegression

app = Flask(__name__)
app.secret_key="healthai"

UPLOAD_FOLDER="uploads"
app.config["UPLOAD_FOLDER"]=UPLOAD_FOLDER

# simple ML model
X=np.array([[90,120],[150,210],[180,250],[100,130]])
y=np.array([0,1,1,0])
model=LogisticRegression().fit(X,y)

def db():
    conn=sqlite3.connect("health.db")
    conn.row_factory=sqlite3.Row
    return conn

def init():
    con=db()
    con.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE)")
    con.execute("CREATE TABLE IF NOT EXISTS appointments(id INTEGER PRIMARY KEY,email TEXT,doctor TEXT,date TEXT)")
    con.commit()
    con.close()

init()

def analyze_pdf(path):
    if not PyPDF2:
        return ["PDF analysis unavailable"]
    text=""
    reader=PyPDF2.PdfReader(path)
    for p in reader.pages:
        try:
            text+=p.extract_text()
        except:
            pass
    text=text.lower()
    result=[]
    if "glucose" in text: result.append("Glucose mentioned")
    if "cholesterol" in text: result.append("Cholesterol detected")
    if "hemoglobin" in text: result.append("Hemoglobin value present")
    if not result: result.append("No major indicators found")
    return result

@app.route("/",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form["email"]
        con=db()
        user=con.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        if not user:
            con.execute("INSERT INTO users(email) VALUES(?)",(email,))
            con.commit()
        con.close()
        session["user"]=email
        return redirect("/dashboard")
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")
    return render_template("dashboard.html",email=session["user"])

@app.route("/predict",methods=["GET","POST"])
def predict():
    result=None
    if request.method=="POST":
        glucose=float(request.form["glucose"])
        bp=float(request.form["bp"])
        pred=model.predict([[glucose,bp]])[0]
        result="Disease Risk Detected" if pred==1 else "No Major Risk"
    return render_template("predict.html",result=result)

@app.route("/bloodtest",methods=["GET","POST"])
def bloodtest():
    result=None
    if request.method=="POST":
        glucose=float(request.form["glucose"])
        cholesterol=float(request.form["cholesterol"])
        hemoglobin=float(request.form["hemoglobin"])
        result=[]
        if glucose>140: result.append("High glucose - diabetes risk")
        if cholesterol>200: result.append("High cholesterol")
        if hemoglobin<12: result.append("Low hemoglobin")
        if not result: result.append("Values look normal")
    return render_template("bloodtest.html",result=result)

@app.route("/upload",methods=["GET","POST"])
def upload():
    analysis=None
    if request.method=="POST":
        file=request.files["report"]
        path=os.path.join(app.config["UPLOAD_FOLDER"],file.filename)
        file.save(path)
        analysis=analyze_pdf(path)
    return render_template("upload.html",analysis=analysis)

@app.route("/appointment",methods=["GET","POST"])
def appointment():
    if request.method=="POST":
        doctor=request.form["doctor"]
        date=request.form["date"]
        con=db()
        con.execute("INSERT INTO appointments(email,doctor,date) VALUES(?,?,?)",(session["user"],doctor,date))
        con.commit()
        con.close()
        flash("Appointment booked")
    return render_template("appointment.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__=="__main__":
    port=int(os.environ.get("PORT",10000))
    app.run(host="0.0.0.0",port=port)
