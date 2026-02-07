import mysql.connector
from datetime import datetime

last_printed_feed_no = None
def get_db():
    return mysql.connector.connect(
        host="iot01.its.liepu.edu.lv",
        user="iot01",
        passwd="KeuCO5hWe1LCXgr",
        database="iot01"
    )

def ensure_table():
    # Nodrošina, ka barošanas datu tabula vispār eksistē
    # Ja tabulas nav, tā tiek izveidota ar create
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS feed_count_1 (
            id INT AUTO_INCREMENT PRIMARY KEY,
            ts DATETIME NOT NULL,
            feed_no INT NOT NULL,
            fish_count INT NOT NULL,
            duration_s FLOAT NOT NULL,
            feed_level_cm FLOAT
        )
    """)
    cur.close()
    db.close()

def insert_feed(feed_no, fish_count, duration_s, feed_level_cm):
    # Saglabā jaunu barošanas ierakstu datubāzē
    db = get_db()
    cur = db.cursor()
    # Pašreizējais laiks
    ts = datetime.now()

    cur.execute("""
        INSERT INTO feed_count_1
        (ts, feed_no, fish_count, duration_s, feed_level_cm)
        VALUES (%s,%s,%s,%s,%s)
    """, (ts, feed_no, fish_count, duration_s, feed_level_cm))
    
    db.commit() # apstiprina izmaiņas datubāzē
    cur.close()
    db.close()


def print_last_feed():
    # Izdrukā pēdējo barošanas ierakstu konsolē
    # tikai vienu reizi katram feed_no
    global last_printed_feed_no
    
    db = get_db()
    cur = db.cursor()
    
    cur.execute("""
        SELECT ts, feed_no, fish_count, duration_s, feed_level_cm
        FROM feed_count_1
        ORDER BY id DESC
        LIMIT 1
    """)
    row = cur.fetchone()

    cur.close()
    db.close()

    if not row:  # Ja datubāzē nav neviena ieraksta
        return  # neko nedrukā

    ts, feed_no, fish_count, duration, level = row

    # Ja šis barošanas ieraksts jau ir izdrukāts
    if last_printed_feed_no ==feed_no:
        return
    # Atzīmē, ka šis feed_no jau ir apstrādāts lai vairākas reizes nedrukā ārā to pāšu
    last_printed_feed_no = feed_no
    # struktūra ierakstiem
    print("\n==============================")
    print(f"[FEED #{feed_no}]")
    print(f"Laiks: {ts}")
    print(f"Zivju skaits: {fish_count}")
    print(f"Ilgums: {duration:.2f} s")
    # Barības līmenis tiek drukāts tikai, ja barībaa ir pieejama
    if level is not None:
        print(f"Barības līmenis: {level:.2f} cm")
    print("[FEED] Pabeigts")
    print("==============================")

