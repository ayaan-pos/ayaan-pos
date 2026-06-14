
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3, os, urllib.parse
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ayaan-electronics-pos-secret-change-this"
DB_NAME = "ayaan_online_pos.db"

SHOP_NAME = "Ayaan Electronics"
SHOP_PHONE = "03124639696"
SHOP_ADDRESS = "Ghani Park Sargodha"

def today():
    return datetime.now().strftime("%Y-%m-%d")

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def money(v):
    try:
        return "Rs. {:,.0f}".format(float(v or 0))
    except:
        return "Rs. 0"

app.jinja_env.filters["money"] = money

def db():
    con = sqlite3.connect(DB_NAME)
    con.row_factory = sqlite3.Row
    return con

def q(sql, params=(), one=False, commit=False):
    con = db()
    cur = con.cursor()
    cur.execute(sql, params)
    data = cur.fetchone() if one else cur.fetchall()
    if commit:
        con.commit()
    con.close()
    return data

def init_db():
    con = db()
    cur = con.cursor()

    cur.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS customers(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        address TEXT,
        opening_balance REAL DEFAULT 0,
        created_at TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS products(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT,
        category TEXT,
        brand TEXT,
        purchase_price REAL DEFAULT 0,
        sale_price REAL DEFAULT 0,
        stock_qty INTEGER DEFAULT 0,
        low_stock INTEGER DEFAULT 5,
        warranty_days INTEGER DEFAULT 0
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS invoices(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no TEXT,
        sale_date TEXT,
        customer_id INTEGER,
        subtotal REAL,
        discount REAL DEFAULT 0,
        total REAL,
        paid REAL DEFAULT 0,
        profit REAL DEFAULT 0,
        created_by TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS invoice_items(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_id INTEGER,
        product_id INTEGER,
        product_name TEXT,
        code TEXT,
        qty INTEGER,
        purchase_price REAL,
        unit_price REAL,
        total REAL,
        profit REAL
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS payments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pay_date TEXT,
        customer_id INTEGER,
        amount REAL,
        method TEXT,
        note TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS purchases(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        purchase_date TEXT,
        product_id INTEGER,
        qty INTEGER,
        purchase_price REAL,
        supplier TEXT,
        note TEXT
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS expenses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        expense_date TEXT,
        title TEXT,
        amount REAL,
        note TEXT
    )""")

    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO users(username,password,role) VALUES('admin','1234','Admin')")
        cur.execute("INSERT INTO users(username,password,role) VALUES('staff','1234','Staff')")

    cur.execute("SELECT COUNT(*) FROM customers")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO customers(name,phone,address,opening_balance,created_at) VALUES(?,?,?,?,?)",
                    ("Walk-in Customer","03000000000","Sargodha",0,now()))
        cur.execute("INSERT INTO customers(name,phone,address,opening_balance,created_at) VALUES(?,?,?,?,?)",
                    ("Mazhar Iqbal","03124639696","Ghani Park Sargodha",0,now()))

    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] == 0:
        products = [
            ("Huawei HG8145C XPON","P001","GPON ONT","Huawei",2200,2700,25,5,15),
            ("Huawei HG8245H XPON","P002","GPON ONT","Huawei",1900,2300,20,5,15),
            ("GS3101 XPON New Casing","P003","XPON ONU","GS",1700,1900,18,5,15),
            ("EPON SFP 9+","P004","SFP","Generic",3200,3600,8,3,0),
            ("12V ONU Adapter","P005","Adapter","Generic",250,350,60,10,0),
            ("Fiber Cable 5.5mm","P006","Cable","Generic",0,24000,6,2,0),
        ]
        cur.executemany("""INSERT INTO products(name,code,category,brand,purchase_price,sale_price,stock_qty,low_stock,warranty_days)
                           VALUES(?,?,?,?,?,?,?,?,?)""", products)

    con.commit()
    con.close()

def login_required():
    return "user" in session

@app.context_processor
def inject_shop():
    return dict(SHOP_NAME=SHOP_NAME, SHOP_PHONE=SHOP_PHONE, SHOP_ADDRESS=SHOP_ADDRESS, money=money)

@app.before_request
def protect():
    allowed = ["login", "static"]
    if request.endpoint not in allowed and not login_required():
        return redirect(url_for("login"))

@app.route("/", methods=["GET"])
def home():
    return redirect(url_for("dashboard"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","").strip()
        user = q("SELECT * FROM users WHERE username=? AND password=?", (username,password), one=True)
        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("Username ya password ghalat hai")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    total = q("SELECT IFNULL(SUM(total),0) sale, IFNULL(SUM(paid),0) paid, IFNULL(SUM(profit),0) profit FROM invoices", one=True)
    today_row = q("SELECT IFNULL(SUM(total),0) sale, IFNULL(SUM(paid),0) paid, IFNULL(SUM(profit),0) profit FROM invoices WHERE sale_date=?", (today(),), one=True)
    payments_today = q("SELECT IFNULL(SUM(amount),0) amount FROM payments WHERE pay_date=?", (today(),), one=True)["amount"]
    expenses_today = q("SELECT IFNULL(SUM(amount),0) amount FROM expenses WHERE expense_date=?", (today(),), one=True)["amount"]
    customers = q("SELECT COUNT(*) c FROM customers", one=True)["c"]
    products = q("SELECT COUNT(*) c FROM products", one=True)["c"]
    low = q("SELECT * FROM products WHERE stock_qty<=low_stock ORDER BY stock_qty")
    recent = q("""SELECT invoices.*, customers.name customer_name FROM invoices 
                  LEFT JOIN customers ON customers.id=invoices.customer_id
                  ORDER BY invoices.id DESC LIMIT 10""")
    return render_template("dashboard.html", total=total, today_row=today_row, payments_today=payments_today,
                           expenses_today=expenses_today, customers=customers, products=products, low=low, recent=recent)

@app.route("/customers", methods=["GET","POST"])
def customers():
    if request.method == "POST":
        q("""INSERT INTO customers(name,phone,address,opening_balance,created_at) VALUES(?,?,?,?,?)""",
          (request.form["name"], request.form.get("phone",""), request.form.get("address",""),
           float(request.form.get("opening_balance") or 0), now()), commit=True)
        return redirect(url_for("customers"))
    search = request.args.get("search","").strip()
    if search:
        rows = q("SELECT * FROM customers WHERE name LIKE ? OR phone LIKE ? ORDER BY id DESC", (f"%{search}%", f"%{search}%"))
    else:
        rows = q("SELECT * FROM customers ORDER BY id DESC")
    data = []
    for c in rows:
        inv = q("SELECT IFNULL(SUM(total-paid),0) v FROM invoices WHERE customer_id=?", (c["id"],), one=True)["v"]
        pay = q("SELECT IFNULL(SUM(amount),0) v FROM payments WHERE customer_id=?", (c["id"],), one=True)["v"]
        outstanding = float(c["opening_balance"] or 0) + float(inv or 0) - float(pay or 0)
        data.append((c, outstanding))
    return render_template("customers.html", data=data, search=search)

@app.route("/products", methods=["GET","POST"])
def products():
    if request.method == "POST":
        q("""INSERT INTO products(name,code,category,brand,purchase_price,sale_price,stock_qty,low_stock,warranty_days)
             VALUES(?,?,?,?,?,?,?,?,?)""",
          (request.form["name"],request.form.get("code",""),request.form.get("category",""),request.form.get("brand",""),
           float(request.form.get("purchase_price") or 0),float(request.form.get("sale_price") or 0),
           int(float(request.form.get("stock_qty") or 0)),int(float(request.form.get("low_stock") or 5)),
           int(float(request.form.get("warranty_days") or 0))), commit=True)
        return redirect(url_for("products"))
    rows = q("SELECT * FROM products ORDER BY id DESC")
    return render_template("products.html", rows=rows)

@app.route("/pos", methods=["GET","POST"])
def pos():
    customers = q("SELECT * FROM customers ORDER BY name")
    products = q("SELECT * FROM products ORDER BY name")
    if request.method == "POST":
        customer_id = int(request.form["customer_id"])
        discount = float(request.form.get("discount") or 0)
        paid = float(request.form.get("paid") or 0)
        product_ids = request.form.getlist("product_id[]")
        qtys = request.form.getlist("qty[]")
        rates = request.form.getlist("rate[]")

        items = []
        subtotal = 0
        profit = 0
        for pid, qty, rate in zip(product_ids, qtys, rates):
            if not pid or not qty or float(qty) <= 0:
                continue
            p = q("SELECT * FROM products WHERE id=?", (int(pid),), one=True)
            qty = int(float(qty))
            rate = float(rate or p["sale_price"])
            line_total = qty * rate
            line_profit = (rate - float(p["purchase_price"] or 0)) * qty
            subtotal += line_total
            profit += line_profit
            items.append((p, qty, rate, line_total, line_profit))

        if not items:
            flash("Kam az kam 1 item add karen")
            return redirect(url_for("pos"))

        total = max(0, subtotal - discount)
        profit = profit - discount

        con = db()
        cur = con.cursor()
        cur.execute("""INSERT INTO invoices(invoice_no,sale_date,customer_id,subtotal,discount,total,paid,profit,created_by)
                       VALUES(?,?,?,?,?,?,?,?,?)""", ("",today(),customer_id,subtotal,discount,total,paid,profit,session["user"]))
        inv_id = cur.lastrowid
        inv_no = f"INV-{datetime.now().strftime('%Y')}-{inv_id:06d}"
        cur.execute("UPDATE invoices SET invoice_no=? WHERE id=?", (inv_no, inv_id))

        for p, qty, rate, line_total, line_profit in items:
            cur.execute("""INSERT INTO invoice_items(invoice_id,product_id,product_name,code,qty,purchase_price,unit_price,total,profit)
                           VALUES(?,?,?,?,?,?,?,?,?)""",
                        (inv_id,p["id"],p["name"],p["code"],qty,p["purchase_price"],rate,line_total,line_profit))
            cur.execute("UPDATE products SET stock_qty=stock_qty-? WHERE id=?", (qty,p["id"]))
        con.commit()
        con.close()
        return redirect(url_for("invoice", invoice_id=inv_id))
    return render_template("pos.html", customers=customers, products=products)

@app.route("/invoice/<int:invoice_id>")
def invoice(invoice_id):
    inv = q("""SELECT invoices.*, customers.name customer_name, customers.phone, customers.address FROM invoices
               LEFT JOIN customers ON customers.id=invoices.customer_id WHERE invoices.id=?""", (invoice_id,), one=True)
    items = q("SELECT * FROM invoice_items WHERE invoice_id=?", (invoice_id,))
    outstanding_row = q("SELECT IFNULL(SUM(total-paid),0) v FROM invoices WHERE customer_id=?", (inv["customer_id"],), one=True)
    payments_row = q("SELECT IFNULL(SUM(amount),0) v FROM payments WHERE customer_id=?", (inv["customer_id"],), one=True)
    opening = q("SELECT opening_balance FROM customers WHERE id=?", (inv["customer_id"],), one=True)["opening_balance"]
    outstanding = float(opening or 0) + float(outstanding_row["v"] or 0) - float(payments_row["v"] or 0)

    text = f"""{SHOP_NAME}
{SHOP_ADDRESS} | {SHOP_PHONE}
Invoice: {inv['invoice_no']}
Date: {inv['sale_date']}
Customer: {inv['customer_name']}
Total: {money(inv['total'])}
Paid: {money(inv['paid'])}
Bill Due: {money(inv['total']-inv['paid'])}
Total Outstanding: {money(outstanding)}
Thank you."""
    phone = (inv["phone"] or "").replace(" ","").replace("-","").replace("+","")
    if phone.startswith("0"):
        phone = "92" + phone[1:]
    wa_url = "https://wa.me/" + phone + "?text=" + urllib.parse.quote(text)
    return render_template("invoice.html", inv=inv, items=items, outstanding=outstanding, wa_url=wa_url)

@app.route("/payments", methods=["GET","POST"])
def payments():
    customers = q("SELECT * FROM customers ORDER BY name")
    if request.method == "POST":
        q("INSERT INTO payments(pay_date,customer_id,amount,method,note) VALUES(?,?,?,?,?)",
          (today(), int(request.form["customer_id"]), float(request.form.get("amount") or 0),
           request.form.get("method","Cash"), request.form.get("note","")), commit=True)
        return redirect(url_for("payments"))
    rows = q("""SELECT payments.*, customers.name customer_name FROM payments
                LEFT JOIN customers ON customers.id=payments.customer_id ORDER BY payments.id DESC""")
    return render_template("payments.html", customers=customers, rows=rows)

@app.route("/stockin", methods=["GET","POST"])
def stockin():
    products = q("SELECT * FROM products ORDER BY name")
    if request.method == "POST":
        pid = int(request.form["product_id"])
        qty = int(float(request.form.get("qty") or 0))
        price = float(request.form.get("purchase_price") or 0)
        q("INSERT INTO purchases(purchase_date,product_id,qty,purchase_price,supplier,note) VALUES(?,?,?,?,?,?)",
          (today(), pid, qty, price, request.form.get("supplier",""), request.form.get("note","")), commit=True)
        q("UPDATE products SET stock_qty=stock_qty+?, purchase_price=? WHERE id=?", (qty, price, pid), commit=True)
        return redirect(url_for("stockin"))
    rows = q("""SELECT purchases.*, products.name product_name FROM purchases
                LEFT JOIN products ON products.id=purchases.product_id ORDER BY purchases.id DESC""")
    return render_template("stockin.html", products=products, rows=rows)

@app.route("/ledger/<int:customer_id>")
def ledger(customer_id):
    c = q("SELECT * FROM customers WHERE id=?", (customer_id,), one=True)
    invs = q("SELECT * FROM invoices WHERE customer_id=? ORDER BY id DESC", (customer_id,))
    pays = q("SELECT * FROM payments WHERE customer_id=? ORDER BY id DESC", (customer_id,))
    inv_due = q("SELECT IFNULL(SUM(total-paid),0) v FROM invoices WHERE customer_id=?", (customer_id,), one=True)["v"]
    paid_sep = q("SELECT IFNULL(SUM(amount),0) v FROM payments WHERE customer_id=?", (customer_id,), one=True)["v"]
    outstanding = float(c["opening_balance"] or 0) + float(inv_due or 0) - float(paid_sep or 0)
    phone = (c["phone"] or "").replace(" ","").replace("-","").replace("+","")
    if phone.startswith("0"):
        phone = "92" + phone[1:]
    msg = f"{SHOP_NAME}\nDear {c['name']},\nAap ka outstanding balance {money(outstanding)} hai.\nContact: {SHOP_PHONE}"
    wa_url = "https://wa.me/" + phone + "?text=" + urllib.parse.quote(msg)
    return render_template("ledger.html", c=c, invs=invs, pays=pays, outstanding=outstanding, wa_url=wa_url)

@app.route("/expenses", methods=["GET","POST"])
def expenses():
    if request.method == "POST":
        q("INSERT INTO expenses(expense_date,title,amount,note) VALUES(?,?,?,?)",
          (today(), request.form["title"], float(request.form.get("amount") or 0), request.form.get("note","")), commit=True)
        return redirect(url_for("expenses"))
    rows = q("SELECT * FROM expenses ORDER BY id DESC")
    return render_template("expenses.html", rows=rows)

@app.route("/reports")
def reports():
    total = q("SELECT IFNULL(SUM(total),0) sale, IFNULL(SUM(paid),0) paid, IFNULL(SUM(profit),0) profit FROM invoices", one=True)
    today_row = q("SELECT IFNULL(SUM(total),0) sale, IFNULL(SUM(paid),0) paid, IFNULL(SUM(profit),0) profit FROM invoices WHERE sale_date=?", (today(),), one=True)
    expenses_total = q("SELECT IFNULL(SUM(amount),0) amount FROM expenses", one=True)["amount"]
    top = q("SELECT product_name, SUM(qty) qty, SUM(total) sale, SUM(profit) profit FROM invoice_items GROUP BY product_name ORDER BY qty DESC LIMIT 10")
    low = q("SELECT * FROM products WHERE stock_qty<=low_stock ORDER BY stock_qty")
    return render_template("reports.html", total=total, today_row=today_row, expenses_total=expenses_total, top=top, low=low)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
