from flask import Flask, request, redirect, render_template, session
import sqlite3
from datetime import datetime
import re

app = Flask(__name__)
app.secret_key='kjhgfdsxcdfvghjklkjhgfddddc'

def connect():
    return sqlite3.connect('newsite.db')

db = connect()
cursor = db.cursor()


cursor.execute(''' CREATE TABLE IF NOT EXISTS user(
    id INTEGER PRIMARY KEY,
    name TEXT,
    password TEXT,
    email TEXT,
    data DateTime)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS news(
    id INTEGER PRIMARY KEY,
    title TEXT,
    content TEXT,
    user_id TEXT,
    is_public BOOLEAN,
    created_at DateTime,
    updated_at DateTime,
    FOREIGN KEY(user_id) REFERENCES user(id))''')



@app.route('/news')
def index():
    if 'user_id' not in session:
        return redirect('/login')
    
    db = connect()
    cursor = db.cursor()
    

    cursor.execute('''
        SELECT news.*, user.name as author_name 
        FROM news 
        LEFT JOIN user ON news.user_id = user.id 
        WHERE news.is_public = ?
        ORDER BY news.created_at DESC
    ''', (True,))
    
    news = cursor.fetchall()
    db.close()
    
    return render_template('index.html', news=news)

@app.route('/',methods=['GET','POST'])
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        db = connect()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM user WHERE email=? AND password=?',(email,password))
        user = cursor.fetchone()
        
        if not email or not password:
            db.close()
            return 'Все поля обязательны!'
        
        if user: 
            session['user_id']=user[0]
            session['name'] = user[2]
            return redirect('/profile')
        
        if not user:
            return redirect('/register')
        
    return render_template('loginin/login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        password = request.form.get('password', '')
        email = request.form.get('email', '').strip()
        

        if not name or not email or not password:
            return 'Все поля обязательны!'
        
        db = connect()
        cursor = db.cursor()
        
  
        cursor.execute('SELECT id FROM user WHERE email=?', (email,))
        if cursor.fetchone():
            db.close()
            return 'Пользователь с таким email уже существует!'
        

        if len(password) < 6:
            db.close()
            return 'Пароль должен содержать минимум 6 символов!'
        
        if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            db.close()
            return 'Пароль должен содержать буквы и цифры!'


        try:
            cursor.execute(
                'INSERT INTO user(name, password, email, data) VALUES(?, ?, ?, ?)',
                (name, password, email, datetime.now())
            )
            db.commit()
            db.close()
            return redirect('/login')
        except Exception as e:
            db.rollback()
            db.close()
            return f'Ошибка при регистрации: {str(e)}'
    
    return render_template('loginin/register.html')   

@app.route('/profile')
def profile():
    global user
    if 'user_id' not in session:
        return redirect('/login') 
    db = connect()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM user WHERE id=?',(session['user_id'],))
    user = cursor.fetchone()
    cursor.execute('SELECT * FROM news WHERE user_id=? AND is_public=?',(session['user_id'],True))
    new = cursor.fetchall()
    db.close()
    return render_template('profile.html',user = user, new = new)

@app.route('/pass',methods=['GET','POST'])
def passs():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password']
        ol_pass = request.form['ollpass']
        db = connect()
        cursor = db.cursor()
        
        if not email or not password:
            db.close()
            return 'email и пароль обязательны!'
        
        if password and len(password) > 6:
            for i in password:
                if i.isalpha() or i.isdigit():
                    if password == ol_pass:
                        cursor.execute('UPDATE user SET password=? WHERE email=?',(password,email))
                        db.commit()      
                        
        else:
            return'пароль не совпадает по критериям'   
             
        return redirect('/login')
    return render_template('loginin/pass.html') 


@app.route('/updateuser',methods=['GET','POST'])
def updateuser():
    if 'user_id' not in session:
        return redirect('/login')
    db = connect()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM user WHERE id=?',(session['user_id'],))
    lists = cursor.fetchone() 
    
    if request.method == 'POST':
        name = request.form['name'].strip()
        password = request.form['password']
        email = request.form['email'].strip()
        
        if not name or not email:
            db.close()
            return 'Имя и email обязательны!'
        
        if password and len(password) > 6:
            for i in password:
                if i.isalpha() or i.isdigit():
                    cursor.execute('UPDATE user SET name=?,password=?,email=? WHERE id=?',(name,password,email,session['user_id']))
                    db.commit()  
                                
        return redirect('/profile')
    return render_template('updateus.html',lists = lists)

@app.route('/logout')
def logout():
    session.clear()
    return redirect("/login")


@app.route('/add',methods=['GET','POST'])
def add_post():
    if 'user_id' not in session:
        return redirect('/login')
    if request.method=='POST':
       title = request.form['title']
       content = request.form['content']
       is_public = request.form['public']
       
       db = connect()
       cursor = db.cursor()
       cursor.execute('INSERT INTO news(title,content,user_id,is_public,created_at) VALUES(?,?,?,?,?)',(title,content,session['user_id'],is_public,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
       db.commit()
       db.close()
       return redirect('/profile')
    return render_template('add.html') 

#удаление поста
@app.route('/delete/<int:id>/<int:userid>')
def delete_post(id,userid):
    if 'user_id' not in session:
        return redirect('/login')
    db = connect()
    cursor = db.cursor()
    cursor.execute('DELETE FROM news WHERE id=? AND user_id=?',(id,userid))
    db.commit()
    db.close()
    return redirect('/profile')


#редактировать пост 
@app.route('/editpost/<int:id>/<int:userid>',methods=['GET','POST'])
def edit_post(id,userid):
    if 'user_id' not in session:
        return redirect('/login')
    db = connect()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM news WHERE id=? AND user_id=?',(id,userid))
    new = cursor.fetchone() 
    if request.method == 'POST':
       title = request.form['title']
       content = request.form['content']
       is_public = request.form['public'] 
       data = datetime.now()
       cursor.execute('UPDATE news SET title=?,content=?,is_public=?,updated_at=? WHERE id=? AND user_id=?',(title,content,is_public,data,id,userid))
       db.commit()
       db.close()
       return redirect('/profile')
    return render_template('editpsot.html',new = new)


@app.route('/zakpost')
def zakpost():
    if 'user_id' not in session:
        return redirect('/login')
    db = connect()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM news WHERE user_id=? AND is_public=?',(session['user_id'],False))
    news = cursor.fetchall()
    db.close()
    return render_template('zakpost.html',news = news)

if __name__ == '__main__':
    app.run(debug=True)