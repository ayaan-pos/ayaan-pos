
Ayaan Electronics Online POS Web App

Login:
admin / 1234
staff / 1234

Local Run on Windows:
1. Python install karen:
   https://www.python.org/downloads/
   Install ke waqt "Add Python to PATH" tick karen.
2. ZIP extract karen.
3. run_online_pos.bat double click karen.
4. Browser mein open karen:
   http://127.0.0.1:5000

Same WiFi/LAN par mobile se chalana:
1. PC ka IP check karen, example 192.168.1.10
2. Mobile browser mein open karen:
   http://192.168.1.10:5000

Internet par online chalana:
Option A: VPS / Cloud server
- Ubuntu VPS lein.
- Python, pip install karen.
- Project upload karen.
- pip install -r requirements.txt
- python3 app.py
- Domain/subdomain server IP par point karen.

Option B: Render/Railway type hosting
- Project GitHub par upload karen.
- Build command: pip install -r requirements.txt
- Start command: python app.py

Important:
- Current version SQLite database use karta hai: ayaan_online_pos.db
- Real public online multi-user system ke liye VPS par regular backup zaroor rakhen.
- WhatsApp button message ready karta hai; final send user press karega.
- Full automatic WhatsApp send ke liye paid WhatsApp Business API chahiye.
