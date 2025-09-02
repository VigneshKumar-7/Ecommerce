from flask import Flask,request,render_template,url_for,flash,redirect,session,Response
from otp import genotp
import os
import re
import pdfkit
from cmail import sendmail
from flask_session import Session
from stoken import entoken,detoken
import bcrypt
import razorpay
from mysql.connector import (connection)










mydb=connection.MySQLConnection(user='root',host='localhost',password='admin',db='ecommy')
app=Flask(__name__)
client = razorpay.Client(auth = ('rzp_test_R9rdf8ejJ5iMeL', 'AWGI4TLwOmoE7jhAvzv98OzN'))







app.config['SESSION_TYPE']='filesystem'
app.secret_key='Mani@345'
config=pdfkit.configuration(wkhtmltopdf=r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe")
Session(app)







@app.route('/')
def index():
    return render_template('welcome.html')







@app.route('/home')
def home():
    try:
        cursor = mydb.cursor(buffered=True)
        cursor.execute('Select bin_to_uuid(itemid), itemname, description, category, price, quantity, added_by, imagename from items')
        items_data = cursor.fetchall()
    except Exception as e:
        print(e)
        flash('Could not fetch data')
        return redirect(url_for('home'))
    else:
        return render_template('index.html', items_data=items_data) 

     






@app.route('/admincreate',methods=['GET','POST'])
def admincreate():
    if request.method=='POST':
        adminname=request.form['username']
        adminemail=request.form['email']
        adminpassword=request.form['password']
        adminaddress=request.form['address']
        adminaggree=request.form['agree']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from admindata where adminemail=%s',[adminemail])
            count_email=cursor.fetchone()
        except Exception as e:
            print(e)
            flash('couldnot fetch data')
            return redirect(url_for('admincreate'))
        else:    
            if count_email[0]==0:
                gotp=genotp()
                admindata={
                'adminname':adminname,'adminemail':adminemail,
                'adminpassword':adminpassword,'adminaddress':adminaddress,
                'adminaggree':adminaggree,'adminotp':gotp
                }
                subject="otp for Ecommerce admin verification"
                body=f'use the given otp {gotp}'
                sendmail(to=adminemail,body=body,subject=subject)
                flash(f'otp has been sent to the given mail {adminemail}')
                return redirect(url_for('otpverify',endata=entoken(data=admindata)))
            elif count_email[0]==1:
                flash('Email already existed')
                return redirect(url_for('admincreate'))
            else:
                flash('could not create admin accoount')   
                return redirect(url_for('admincreate'))   
    return render_template('admincreate.html')














@app.route('/otpverify/<endata>',methods=['GET','POST'])
def otpverify(endata):
    try:
        dedata=detoken(endata)
    except Exception as e:
        print(e)
        flash('page could not fetch')
        return redirect(url_for('admincreate')) 
    else:
        if request.method=="POST":
            Givenotp=request.form['otp']
            if Givenotp==dedata['adminotp']:
                password=dedata['adminpassword'].encode('utf8')
                hashed_password=bcrypt.hashpw(password,bcrypt.gensalt())
                try:
                    cursor=mydb.cursor()
                    cursor.execute('insert into admindata(adminemail,adminname,password,adressn,agree) values(%s,%s,%s,%s,%s)',[dedata['adminemail'],dedata['adminname'],hashed_password,dedata['adminaddress'],dedata['adminaggree']])
                    mydb.commit()
                except Exception as e:
                    print(e)
                    flash('couldnot store data')
                    return redirect(url_for('admincreate'))
                else:
                    flash('details registered sucessfully')
                    return redirect(url_for('adminlogin'))        
            else:
                return 'failed'    
        return render_template('adminotp.html')
    











@app.route('/adminlogin', methods=['GET', 'POST'])
def adminlogin():
    if not session.get('admin'):

        if request.method == 'POST':
            admin_login_email = request.form['email']
            admin_login_password = request.form['password']
            try:
                cursor = mydb.cursor(buffered=True)
                cursor.execute('SELECT COUNT(*) FROM admindata WHERE adminemail=%s', [admin_login_email])
                email_count = cursor.fetchone()
            except Exception as e:
                print(e)
                flash('Could not fetch data')
                return redirect(url_for('adminlogin'))
            else:
                if email_count[0] == 1:
                    try:
                        cursor.execute('SELECT password FROM admindata WHERE adminemail=%s', [admin_login_email])
                        stored_password = cursor.fetchone()
                        if bcrypt.checkpw(admin_login_password.encode('utf-8'), bytes(stored_password[0])):
                            session['admin'] = admin_login_email
                            return redirect(url_for('admindashboard'))
                        else:
                            flash('Password wrong')
                            return redirect(url_for('adminlogin'))
                    except Exception as e:
                        print(e)
                        flash('Could not find login details')
                        return redirect(url_for('adminlogin'))
                else:
                    flash('Email not found')
                    return redirect(url_for('adminlogin'))

        return render_template('adminlogin.html') 
    else:
        return redirect(url_for('admindashboard'))
   












@app.route('/admindashboard')
def admindashboard():
    if session.get('admin'):
        return render_template('adminpanel.html')
    else:
        flash('please login first')
        return redirect(url_for('adminlogin'))













@app.route('/additem', methods=['GET', 'POST'])
def additem():
    if session.get('admin'):
        if request.method == 'POST':
            itemname = request.form['title']
            itemdescription = request.form['Description']
            itemprice = request.form['price']
            itemquantity = request.form['quantity']
            itemcategory = request.form['category']
            itemimage = request.files['file']
            filename = itemimage.filename or ''
            if '.' in filename:
                ext = filename.rsplit('.', 1)[1]
                imgname = f"{genotp()}.{ext}"
            else:
                imgname = genotp()

            filepath = os.path.abspath(__file__)
            dranme = os.path.dirname(filepath)
            static_path = os.path.join(dranme, 'static')
            os.makedirs(static_path, exist_ok=True)
            itemimage.save(os.path.join(static_path, imgname))

            try:
                cursor = mydb.cursor(buffered=True)
                cursor.execute(
                    'INSERT INTO items(itemid,itemname,description,category,price,quantity,added_by,imagename) '
                    'VALUES(uuid_to_bin(uuid()), %s, %s, %s, %s, %s, %s, %s)',
                    [itemname, itemdescription, itemcategory, itemprice, itemquantity, session.get('admin'), imgname])
                
                mydb.commit()
            except Exception as e:
                print(e)
                flash('Could not store item details')
                return redirect(url_for('additem'))
            else:
                flash('Item stored successfully')
                return redirect(url_for('additem'))

        return render_template('additem.html')
    else:
        flash('Please login first')
        return redirect(url_for('adminlogin'))    

















@app.route('/viewallitems')
def viewallitems():
    if session.get('admin'):
        try:
            cursor=mydb.cursor()
            cursor.execute('select bin_to_uuid(itemid),itemname,description,category,price,quantity,added_by,imagename  from items where added_by=%s',[session.get('admin')])
            itemsdata=cursor.fetchall()
            return render_template('viewall_items.html',itemsdata=itemsdata)
        except Exception as e:
            print(e)
            flash('could not fetch items details')
            return redirect(url_for('adminpanel')) 
    else:
        flash('please login first')
        return redirect(url_for('adminlogin'))           















@app.route('/deleteitem/<itemid>')
def deleteitem(itemid):
    if session.get('admin'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute(
                'SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, added_by, imagename FROM items WHERE itemid = uuid_to_bin(%s) AND added_by = %s',
                (itemid, session.get('admin')))
            
            item_data = cursor.fetchone()
            if item_data:
                filepath = os.path.abspath(__file__)
                dranme = os.path.dirname(filepath)
                static_path = os.path.join(dranme, 'static')
                try:
                    os.remove(os.path.join(static_path, item_data[7]))
                except Exception as e:
                    print('Could not remove file:', e)
                cursor.execute('DELETE FROM items WHERE itemid = uuid_to_bin(%s) AND added_by = %s', (itemid, session.get('admin')))
                mydb.commit()
                flash('Item deleted successfully')
                return redirect(url_for('viewallitems'))
            else:
                flash('Couldnot fetch item details')
                return redirect(url_for('viewallitems'))
        except Exception as e:
            print(e)
            flash('Could not delete item details')
            return redirect(url_for('admindashboard'))
    else:
        flash('Please login first')
        return redirect(url_for('adminlogin'))


















@app.route('/viewitem/<itemid>')
def viewitem(itemid):
    if session.get('admin'):
        try:
            cursor=mydb.cursor()
            cursor.execute('SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, added_by, imagename FROM items WHERE itemid = uuid_to_bin(%s) AND added_by = %s',[itemid,session.get('admin')])
            item_data=cursor.fetchone()
            return render_template('view_item.html',item_data=item_data)
        except Exception as e:
            print(e)
            flash('could not fetch item details')
            return redirect(url_for('admindashboard'))
    else:
        flash('please login first')
        return redirect(url_for('adminlogin')) 















@app.route('/updateitem/<itemid>', methods=['GET', 'POST'])
def updateitem(itemid):
    if session.get('admin'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute(
                'select bin_to_uuid(itemid), itemname, description, category, price, quantity, added_by, imagename '
                'from items where itemid = uuid_to_bin(%s) and added_by = %s',
                [itemid, session.get('admin')]
            )
            item_data = cursor.fetchone()
        except Exception as e:
            print(e)
            flash('Could not fetch item details')
            return redirect(url_for('admindashboard'))
        else:
            if request.method == 'POST':
                title = request.form['title']
                description = request.form.get('description', '')
                quantity = request.form['quantity']
                price = request.form['price']
                category = request.form['category']
                imgfile = request.files['file']

                if imgfile.filename == '':
                    filename = item_data[7]
                else:
                    filename = genotp() + '.' + imgfile.filename.split('.')[-1]
                    filepath = os.path.abspath(__file__)
                    drname = os.path.dirname(filepath)
                    static_path = os.path.join(drname, 'static')
                    imgfile.save(os.path.join(static_path, filename))
                    old_image_path = os.path.join(static_path, item_data[7])
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                try:
                    cursor = mydb.cursor(buffered=True)
                    cursor.execute(
                        'update items set itemname = %s, description = %s, category = %s, price = %s, quantity = %s, imagename = %s '
                        'where itemid = uuid_to_bin(%s) and added_by = %s',
                        [title, description, category, price, quantity, filename, itemid, session.get('admin')]
                    )
                    mydb.commit()
                    return redirect(url_for('viewitem', itemid=itemid))
                except Exception as e:
                    print(e)
                    flash('could not update item details')
                    return redirect(url_for('viewallitems'))

            return render_template('update_item.html', item_data=item_data)
    else:
        flash('Please login first')
        return redirect(url_for('adminlogin'))
       


























@app.route('/adminprofileupdate', methods = ['GET', 'POST'])
def adminprofileupdate():
    if session.get('admin'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute(
                'SELECT adminname, address, dp FROM admindata WHERE adminemail=%s',
                (session.get('admin'),)
            )
            admindetails = cursor.fetchone()
        except Exception as e:
            print(e)
            flash('Could not fetch admin details')
            return redirect(url_for('admindashboard'))
        else:
            if request.method == 'POST':
                adminusername = request.form['adminname']
                address = request.form['address']
                profilepic = request.files['file']
                imagename = profilepic.filename
                if imagename == '':
                    imagename = admindetails[2]
                else:
                    imagename = genotp() + '.' + imagename.split('.')[-1]
                    filepath = os.path.abspath(__file__)
                    print(filepath)
                    drname = os.path.dirname(filepath)
                    print(drname)
                    static_path = os.path.join(drname, 'static')
                    print(static_path)
                    profilepic.save(os.path.join(static_path, imagename))
                    if admindetails[2]:  
                        os.remove(os.path.join(static_path, admindetails[2]))
                cursor.execute(
                    'UPDATE admindata SET adminname=%s, address=%s, dp=%s WHERE adminemail=%s',
                    [adminusername, address, imagename, session.get('admin')]
                )
                mydb.commit()   
                cursor.close()
                flash('Profile updated successfully')
                return redirect(url_for('adminprofileupdate'))
            return render_template('adminupdate.html', admindetails=admindetails)
    else:
        flash('Please login first')
        return redirect(url_for('adminlogin'))















@app.route('/adminlogout')
def adminlogout():
    if session.get('admin'):
        session.pop('admin')
        flash('You have been logged out successfully')
        return redirect(url_for('adminlogin'))
    else:
        flash('You are not logged in')
        return redirect(url_for('adminlogin'))




















# @app.route("/user_signup", methods=["GET", "POST"])
# def user_signup():
#     if request.method == "POST":
#         username = request.form["username"]
#         email = request.form["email"]
#         password = request.form["password"].encode("utf-8")
#         cursor = mydb.cursor(buffered=True)
#         cursor.execute("SELECT 1 FROM users WHERE email=%s", (email,))
#         existing_user = cursor.fetchone()
#         if existing_user:
#             flash("Email already registered!", "danger")
#             return render_template("usersignup.html")
#         hashed_password = bcrypt.hashpw(password, bcrypt.gensalt())
#         otp = genotp()
#         session["temp_user"] = {
#             "username": username,
#             "email": email,
#             "password": hashed_password.decode("utf-8"),
#             "otp": otp
#         }
#         sendmail(to=email, subject="Your OTP Verification Code", body=f"Your OTP is {otp}")
#         flash("OTP sent to your email. Please verify.", "info")
#         return redirect(url_for("user_otp"))
#     return render_template("usersignup.html")

















@app.route('/usercreate', methods=['GET', 'POST'])
def usercreate():
    if request.method == 'POST':
        username = request.form['name']
        useremail = request.form['email']
        userpassword = request.form['password']
        useraddress = request.form['address']
        # usergender = request.form['user gender']
        usergender = request.form.get('usergender')
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where useremail=%s', [useremail])
            count_email = cursor.fetchone()
        except Exception as e:
            print(e)
            flash('couldnot fetch data')
            return redirect(url_for('usercreate'))
        else:    
            if count_email[0] == 0:
                gotp = genotp()
                userdata = {
                    'username': username, 'useremail': useremail,
                    'userpassword': userpassword, 'useraddress': useraddress,
                    'usergender': usergender, 'userotp': gotp
                }
                subject = "otp for Ecommerce user verification"
                body = f'use the given otp {gotp}'
                sendmail(to=useremail, body=body, subject=subject)
                flash(f'otp has been sent to the given mail {useremail}')
                return redirect(url_for('userotpverify', endata=entoken(data=userdata)))
            elif count_email[0] == 1:
                flash('Email already existed')
                return redirect(url_for('usercreate'))
            else:
                flash('could not create user account')
                return redirect(url_for('usercreate'))
    return render_template('usersignup.html')














# @app.route("/user_otp", methods=["GET", "POST"])
# def user_otp():
#     if "temp_user" not in session:
#         flash("Session expired. Please sign up again.", "warning")
#         return redirect(url_for("user_signup"))
#     if request.method == "POST":
#         entered_otp = request.form["otp"]
#         temp_user = session["temp_user"]
#         if entered_otp == temp_user["otp"]:
#             cursor = mydb.cursor(buffered=True)
#             cursor.execute(
#                 "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
#                 (temp_user["username"], temp_user["email"], temp_user["password"])
#             )
#             mydb.commit()
#             session.pop("temp_user", None)
#             flash("Signup successful! You can now log in.", "success")
#             return redirect(url_for("user_login"))
#         else:
#             flash("Invalid OTP. Please try again.", "danger")
#     return render_template("userotp.html")









@app.route('/userotpverify/<endata>', methods=['GET', 'POST'])
def userotpverify(endata):
    try:
        dedata = detoken(endata)
    except Exception as e:
        print(e)
        flash('page could not fetch')
        return redirect(url_for('usercreate'))
    else:
        if request.method == "POST":
            Givenotp = request.form['otp']
            if Givenotp == dedata['userotp']:
                password = dedata['userpassword'].encode('utf8')
                hashed_password = bcrypt.hashpw(password, bcrypt.gensalt())
                try:
                    cursor = mydb.cursor(buffered=True)
                    cursor.execute(
                        'INSERT INTO users (userid, username, useremail, address, gender, password) '
                        'VALUES (uuid_to_bin(uuid()), %s, %s, %s, %s, %s)',
                        [dedata['username'], dedata['useremail'], dedata['useraddress'], dedata['usergender'], hashed_password]
                    )
                    mydb.commit()
                except Exception as e:
                    print(e)
                    flash('could not store data')
                    return redirect(url_for('usercreate'))
                else:
                    flash('details registered successfully')
                    return redirect(url_for('userlogin'))
            else:
                return 'failed'
        return render_template('userotp.html')











# @app.route("/user_login", methods=["GET", "POST"])
# def user_login():
#     if request.method == "POST":
#         email = request.form["email"]
#         password = request.form["password"].encode("utf-8")
#         cursor = mydb.cursor(buffered=True)
#         cursor.execute("SELECT password FROM users WHERE email=%s", (email,))
#         row = cursor.fetchone()
#         if row and bcrypt.checkpw(password, row[0].encode("utf-8") if isinstance(row[0], str) else row[0]):
#             session["user"] = email
#             flash("Logged in successfully!", "success")
#             return redirect(url_for("home"))
#         flash("Invalid email or password", "danger")
#     return render_template("userlogin.html")













@app.route('/userlogin', methods=['GET', 'POST'])
def userlogin():
    if request.method == 'POST':
        user_login_email = request.form['email'].strip().lower()
        user_login_password = request.form['password']

        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('SELECT password FROM users WHERE useremail=%s', (user_login_email,))
            row = cursor.fetchone()
        except Exception as e:
            print(e)
            flash('Could not fetch data')
            return redirect(url_for('userlogin'))
        finally:
            cursor.close()

        if row:
            stored_password = row[0]
            if isinstance(stored_password, str):
                stored_password = stored_password.encode('utf-8')

            if bcrypt.checkpw(user_login_password.encode('utf-8'), stored_password):
                session['useremail'] = user_login_email
                return redirect(url_for('index'))
            else:
                flash('Incorrect password')
        else:
            flash("Email not found")
    return render_template('userlogin.html')




















@app.route('/addcart/<itemid>')
def addcart(itemid):
    if session.get('useremail'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename '
                           'FROM items WHERE itemid=uuid_to_bin(%s)', [itemid])
            item_data = cursor.fetchone()
        except Exception as e:
            print(e)
            flash('Could not fetch item details')
            return redirect(url_for('home'))
        else:
            user = session['useremail']
            if session.get(user) is None:
                session[user] = {}
            if itemid not in session[user]:
                session[user][itemid] = [item_data[1], item_data[2], item_data[4], 1, item_data[6]]
                session.modified = True
                flash('Item added to cart successfully')
            else:
                session[user][itemid][3] += 1
                session.modified = True
                flash('Item quantity updated in cart')
            print("\n=== CART DEBUG ===")
            print("User:", user)
            print("Cart contents:", session[user])
            print("==================\n")
            return redirect(url_for('home'))
    else:
        flash('Please login first to add items to cart')
        return redirect(url_for('home'))


















@app.route('/viewcart')
def viewcart():
    if session.get('useremail'):
        items = session[session.get('useremail')]
        print(items)
        if items:
            return render_template('cart.html',items=items)
        else:
            flash('No items in cart')
            return render_template('cart.html')
    else:
        flash('Please login first to view cart')
        return redirect(url_for('userlogin'))
    
















@app.route('/removecart/<itemid>')
def removecart(itemid):
    if session.get('useremail'):
        user = session['useremail']
        cart = session.get(user, {})

        if itemid in cart:
            cart.pop(itemid)
            session[user] = cart
            session.modified = True
            flash('Item removed from cart successfully')
        else:
            flash('Item not found in cart')

        return redirect(url_for('viewcart'))
    else:
        flash('Please login first to remove items from cart')
        return redirect(url_for('home'))
    





















@app.route('/category/<ctype>')
def category(ctype):
    try:
        cursor = mydb.cursor(buffered=True)
        cursor.execute('SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename FROM items WHERE category=%s', [ctype])
        items_data = cursor.fetchall()
    except Exception as e:
        print(e)
        flash('Could not fetch data')
        return redirect(url_for('home'))
    else:
        return render_template('dashboard.html', items_data=items_data)


















@app.route('/description/<itemid>')
def description(itemid):
    try:
        cursor = mydb.cursor(buffered=True)
        cursor.execute(
            'SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename '
            'FROM items WHERE itemid=uuid_to_bin(%s)',
            [itemid]
        )
        desc_item = cursor.fetchone()
    except Exception as e:
        print(e)
        flash('Could not fetch item data')
        return redirect(url_for('home'))
    else:
        return render_template('description.html', desc_item=desc_item)














@app.route('/addreviews/<itemid>', methods=['GET', 'POST'])
def addreviews(itemid):
    if session.get('useremail'):
        if request.method == 'POST':
            title = request.form['title']
            reviewtext = request.form['review']
            rating = request.form['rate']
            try:
                cursor = mydb.cursor(buffered=True)
                cursor.execute('select userid from users where useremail=%s',[session.get('useremail')])
                user_id = cursor.fetchone()
                if user_id:
                    cursor.execute('insert into reviews(title, reviewtxt, rating, itemid, reviewby) values(%s,%s,%s,uuid_to_bin(%s),%s)',[title,reviewtext,rating,itemid,user_id[0]])
                    mydb.commit()
                    cursor.close()
                else:
                    flash('Userid not found')
                    return redirect(url_for('description', itemid=itemid))
            except Exception as e:
                print(e)
                flash('Could not store review')
                return redirect(url_for('description', itemid=itemid))
            else:
                flash('Review added successfully')
                return redirect(url_for('description', itemid=itemid))
        return render_template('review.html')
    else:
        flash(f'Please login first to add reviews')
        return redirect(url_for('userlogin'))
    










@app.route('/readreview/<itemid>')
def readreview(itemid):
    try:
        cursor = mydb.cursor(buffered=True)
        cursor.execute("""
            SELECT BIN_TO_UUID(itemid), itemname, description, category, price, quantity, imagename
            FROM items 
            WHERE itemid = UUID_TO_BIN(%s)
        """, (itemid,))
        item_data = cursor.fetchone()
        if not item_data:
            flash("Item not found")
            return redirect(url_for("home"))
        cursor.execute("""
            SELECT u.username, 
                   r.reviewid, 
                   r.title, 
                   r.reviewtext, 
                   r.rating, 
                   r.reviewed_at
            FROM reviews r
            JOIN users u ON r.reviewby = u.userid
            WHERE r.itemid = UUID_TO_BIN(%s)
            ORDER BY r.reviewed_at DESC
        """, (itemid,))
        reviews = cursor.fetchall()
        cursor.close()
        return render_template(
            "readreview.html",
            item_data=item_data,
            reviews=reviews
        )
    except Exception as e:
        print("Error in readreview:", e)
        flash("Could not fetch review details")
        return redirect(url_for("home"))














# @app.route('/pay/<itemid>', methods=['GET', 'POST'])
# def pay(itemid):
#     if session.get('user'):
#         try:
#             cursor = mydb.cursor(buffered=True)
#             cursor.execute(
#                 'SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename '
#                 'FROM items WHERE itemid = uuid_to_bin(%s)',
#                 [itemid]
#             )
#             item_details = cursor.fetchone()
#         except Exception as e:
#             print(e)
#             flash('Could not fetch item details')
#             return redirect(url_for('home'))
#         try:
#             if request.method == 'POST':
#                 qty = int(request.form['qyt'])
#                 price = item_details[4] * 100
#                 print(price)
#                 amount = price * qty
#                 print(amount)
#                 print(f'Creating payment for item:{item_details[0]}, name:{item_details[1]}, Amount:{amount}')
#                 order = client.order.create({
#                     "amount": amount,
#                     "currency": "INR",
#                     "receipt": "receipt#1",
#                     "payment_capture": '1'
#                 })
#                 print(f'Order created: {order}')
#                 return render_template(
#                     'pay.html',
#                     order=order,
#                     itemid=itemid,
#                     name=item_details[1],
#                     total_amount=amount,
#                     quantity=qty
#                 )
#         except Exception as e:
#             print(f'Could not place order: {e}')
#             return redirect(url_for('home'))
#     else:
#         flash('Please login to buy')
#         return redirect(url_for('home'))
    


# @app.route('/pay/<itemid>', methods=['GET', 'POST'])
# def pay(itemid):
#     if session.get('useremail'):
#         try:
#             cursor = mydb.cursor(buffered=True)
#             cursor.execute(
#                 'SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename '
#                 'FROM items WHERE itemid = uuid_to_bin(%s)',
#                 [itemid]
#             )
#             item_details = cursor.fetchone()
#         except Exception as e:
#             print(e)
#             flash('Could not fetch item details')
#             return redirect(url_for('home'))
#         try:
#             if request.method == 'POST':
#                 qty = int(request.form['qyt'])

#                 # 🔥 Fix: convert Decimal → float → int (Razorpay needs int paise)
#                 price = float(item_details[4]) * 100
#                 amount = int(price * qty)

#                 print(price)
#                 print(amount)
#                 print(f'Creating payment for item:{item_details[0]}, name:{item_details[1]}, Amount:{amount}')
#                 order = client.order.create({
#                     "amount": amount,
#                     "currency": "INR",
#                     "receipt": "receipt#1",
#                     "payment_capture": '1'
#                 })
#                 print(f'Order created: {order}')
#                 return render_template(
#                     'pay.html',
#                     order=order,
#                     itemid=itemid,
#                     name=item_details[1],
#                     total_amount=amount,
#                     quantity=qty
#                 )
#         except Exception as e:
#             print(f'Could not place order: {e}')
#             return redirect(url_for('home'))
#     else:
#         flash('Please login to buy')
#         return redirect(url_for('home'))

# @app.route('/pay/<itemid>', methods=['GET', 'POST'])
# def pay(itemid):
#     if session.get('useremail'):
#         try:
#             cursor = mydb.cursor(buffered=True)
#             cursor.execute(
#                 'SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename '
#                 'FROM items WHERE itemid = uuid_to_bin(%s)',
#                 [itemid]
#             )
#             item_details = cursor.fetchone()
#         except Exception as e:
#             print(e)
#             flash('Could not fetch item details')
#             return redirect(url_for('home'))
#         try:
#             if request.method == 'POST':
#                 qty = int(request.form['qyt'])
#                 price = float(item_details[4]) * 100
#                 amount = int(price * qty)
#                 print(price)
#                 print(amount)
#                 print(f'Creating payment for item:{item_details[0]}, name:{item_details[1]}, Amount:{amount}')
#                 order = client.order.create({
#                     "amount": amount,
#                     "currency": "INR",
#                     "receipt": "receipt#1",
#                     "payment_capture": '1'
#                 })
#                 print(f'Order created: {order}')
#                 return render_template(
#                     'pay.html',
#                     order=order,
#                     itemid=itemid,
#                     name=item_details[1],
#                     total_amount=amount,
#                     quantity=qty
#                 )
#         except Exception as e:
#             print(f'Could not place order: {e}')
#             return redirect(url_for('home'))
#     else:
#         flash('Please login to buy')
#         return redirect(url_for('home'))


@app.route('/pay/<itemid>', methods=['GET', 'POST'])
def pay(itemid):
    if session.get('useremail'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute(
                'SELECT bin_to_uuid(itemid) as itemid, itemname, description, category, price, quantity, imagename '
                'FROM items WHERE itemid = uuid_to_bin(%s)',
                [itemid]
            )
            item_details = cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not fetch item details')
            return redirect(url_for('home'))

        if not item_details:
            flash("Item not found")
            return redirect(url_for('home'))

        try:
            if request.method == 'POST':
                qty = int(request.form['qyt'])
                price = float(item_details[4]) * 100   # convert to paise
                amount = int(price * qty)
                print(price, amount)
                print(f'Creating payment for item:{item_details[0]}, name:{item_details[1]}, Amount:{amount}')

                order = client.order.create({
                    "amount": amount,
                    "currency": "INR",
                    "receipt": "receipt#1",
                    "payment_capture": '1'
                })
                print(f'Order created: {order}')

                return render_template(
                    'pay.html',
                    order=order,
                    itemid=itemid,
                    name=item_details[1],
                    total_amount=amount,
                    quantity=qty
                )

            # ✅ Handle GET request
            return render_template(
                'pay.html',
                itemid=itemid,
                name=item_details[1],
                description=item_details[2],
                category=item_details[3],
                price=item_details[4],
                stock=item_details[5],
                imagename=item_details[6]
            )

        except Exception as e:
            print(f'Could not place order: {e}')
            return redirect(url_for('home'))

    else:
        flash('Please login to buy')
        return redirect(url_for('home'))










@app.route('/success',methods=['POST'])
def success():
    if session.get('useremail'):
        if request.method=='POST':
            payment_id=request.form['razorpay_payment_id']
            order_id=request.form['razorpay_order_id']
            order_signature=request.form['razorpay_signature']
            itemid=request.form['itemid']
            total_amount=request.form['total_price']
            print(total_amount)
            order_qty=request.form['qyt']
            order_name=request.form['name']
            params_dict={
                'razorpay_payment_id':payment_id,
                'razorpay_order_id':order_id,
                'razorpay_signature':order_signature
            }
            try:
                client.utility.verify_payment_signature(params_dict)
            except razorpay.errors.SignatureVerificationError:
                return 'Payment Verification failed',400
            else:
                try:
                    cursor = mydb.cursor(buffered=True)
                    cursor.execute('select userid from users where useremail=%s',[session.get('useremail')])
                    user_id = cursor.fetchone()
                    if user_id:
                        cursor.execute('''
                   INSERT INTO orders(orderid, order_name, total_amount, quantity, itemid, payment_by) 
                  VALUES(%s, %s, %s, %s, uuid_to_bin(%s), %s)
                 ''', [order_id, order_name, total_amount, order_qty, itemid, user_id[0]])

                        # cursor.execute('insert into orders(orderid,order_name,total_amount,quantity,itemid,payment_by) values(%s,%s,%s,%s,uuid_to_bin(%s),%s)',[order_id,order_name,toatl_amount,order_qyt,itemid,user_id[0]])
                        mydb.commit()
                        cursor.close()
                    else:
                        flash('Userid not found')
                        return redirect(url_for('home'))
                except Exception as e:
                    print(e)
                    flash('Could not store order details')
                    return redirect(url_for('home'))
            
                else:
                    flash('Order details stored successfully')
                    return redirect(url_for('myorders'))
    else:
        flash('Please login first to buy')
        return redirect(url_for('home'))


@app.route('/myorders')
def myorders():
    if session.get('useremail'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('useremail')])
            user_id = cursor.fetchone()
            if user_id:
                cursor.execute('select * from orders where payment_by = %s',[user_id[0]])
                order_list = cursor.fetchall()
            else:
                flash('Userid not found')
                return redirect(url_for('home'))
        except Exception as e:
            print(e)
            flash('Could not fetch order list')
            return redirect(url_for('home'))
        else:
            return render_template('orders.html',order_list=order_list)
    else:
        flash('Please login first to view orders')
        return redirect(url_for('userlogin'))
    

@app.route('/getinvoice/<ordid>.pdf')
def getinvoice(ordid):
    if session.get('useremail'):
        try:
            cursor = mydb.cursor(buffered=True)
            cursor.execute('select * from users where useremail = %s',[session.get('useremail')])
            user_data = cursor.fetchone()
            if user_data:
                cursor.execute('select * from orders where orderid = %s and payment_by = %s',[ordid,user_data[0]])
                order_data = cursor.fetchone()
                html = render_template('bill.html',order_data = order_data,user_data=user_data)
                pdf = pdfkit.from_string(html,False,configuration=config)
                response = Response(pdf,content_type='application/pdf')
                response.headers['Content-Disposition']='inline; filename=output.pdf'
                return response
        except Exception as e:
            print(e)
            flash('Could not fetch invoice')
            return redirect(url_for('home'))



# @app.route('/search', methods=['GET', 'POST'])
# def search():
#     if session.get('useremail'):
#         if request.method == 'POST':
#             sdata=request.form['search']
#             strg=['a-zA-Z0-9']
#             pattern=re.compile(f'[^{strg}]',re.IGNORECASE)
#             print(pattern)
#             if pattern.match(sdata):
#                 cursor = mydb.cursor(buffered=True)
#                 cursor.execute("SELECT bin_to_uuid(itemid),itemname,description,category,price,quantity,imagename FROM items WHERE bin_to_uuid(itemid) LIKE %s or itemname LIKE %s or description like %s or category LIKE %s or price like %s or quantity like %s or imagename like %s", ('%' + sdata + '%',  '%' + sdata + '%', '%' + sdata + '%', '%' + sdata + '%', '%' + sdata + '%', '%' + sdata + '%', '%' + sdata + '%'))
#                 items_data=cursor.fetchall()
#                 if items_data:
#                     return render_template('dashboard.html', items_data=items_data)
#                 else:
#                     flash('No items found')
#                     return redirect(url_for('dashboard'))
#             else:
#                 flash('Invalid search input')
#                 return redirect(url_for('dashboard'))



@app.route('/search', methods=['GET', 'POST'])
def search():
    if session.get('useremail'):
        if request.method == 'POST':
            sdata = request.form['search']
            
            # regex: if any invalid character exists (not a-z, A-Z, 0-9)
            pattern = re.compile(r'[^a-zA-Z0-9]', re.IGNORECASE)

            if not pattern.search(sdata):  # ✅ valid input
                cursor = mydb.cursor(buffered=True)
                cursor.execute("""SELECT bin_to_uuid(itemid), itemname, description, category, price, quantity, imagename 
                                  FROM items 
                                  WHERE bin_to_uuid(itemid) LIKE %s 
                                     OR itemname LIKE %s 
                                     OR description LIKE %s 
                                     OR category LIKE %s 
                                     OR price LIKE %s 
                                     OR quantity LIKE %s 
                                     OR imagename LIKE %s""",
                               tuple('%' + sdata + '%' for _ in range(7)))
                items_data = cursor.fetchall()
                
                if items_data:
                    return render_template('dashboard.html', items_data=items_data)
                else:
                    flash('No items found')
                    return redirect(url_for('dashboard'))
            else:
                flash('Invalid search input')
                return redirect(url_for('dashboard'))

                



app.run(use_reloader=True,debug=True)