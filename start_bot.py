from DrissionPage import ChromiumPage, ChromiumOptions
import firebase_admin
from firebase_admin import credentials, db
import time
import os
import tkinter as tk
from tkinter import filedialog
from datetime import datetime
import sys
import gc

# ==============================================================================
# KONFIGURASI
# ==============================================================================
KEY_FILENAME = "firebase_key.json"
DATABASE_URL = "https://quant-trading-d5411-default-rtdb.asia-southeast1.firebasedatabase.app/"

# URL INI SUDAH BERSIH (JANGAN DIUBAH LAGI)
URL_TARGET = "https://orionterminal.com/screener"

# 36 VARIABEL
COLUMNS_KEYS = [
    "price", "ticks_5m", "change_5m", "volume_5m", "volatility_15m",
    "volume_1h", "vdelta_1h", "oi_change_8h", "change_1d", "funding_rate",
    "open_interest", "oi_mc_ratio", "btc_corr_1d", "eth_corr_1d", "btc_corr_3d",
    "eth_corr_3d", "btc_beta_1d", "eth_beta_1d", "change_15m", "change_1h",
    "change_8h", "oi_change_15m", "oi_change_1d", "oi_change_1h", "oi_change_5m",
    "volatility_1h", "volatility_5m", "ticks_15m", "ticks_1h", "vdelta_15m",
    "vdelta_1d", "vdelta_5m", "vdelta_8h", "volume_15m", "volume_1d", "volume_8h"
]

def init_firebase():
    print("Menghubungkan ke Firebase...")
    path = os.path.join(os.getcwd(), KEY_FILENAME)
    if not os.path.exists(path):
        print("ERROR: File kunci tidak ditemukan!")
        return False
    try:
        if not firebase_admin._apps:
            cred = credentials.Certificate(path)
            firebase_admin.initialize_app(cred, {'databaseURL': DATABASE_URL})
        print("Firebase Terhubung!")
        return True
    except Exception as e:
        print("Gagal Konek: " + str(e))
        return False

def run_smart_scanner():
    print("BOT SCANNER CERDAS (FIX URL)...")
    if not init_firebase(): return

    co = ChromiumOptions()
    co.set_argument('--no-sandbox')
    co.set_argument('--disable-gpu')
    co.set_argument('--mute-audio')
    # Paksa Layar 4K agar muat banyak
    co.set_argument('--window-size=3840,2160')
    
    paths = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    edge_path = next((p for p in paths if os.path.exists(p)), None)
    
    if not edge_path:
        print("Edge tidak ketemu.")
        return
    co.set_browser_path(edge_path)

    try:
        print("Membuka Orion...")
        page = ChromiumPage(addr_or_opts=co)
        # Geser ke kiri agar tidak mengganggu
        page.set.window.location(-1000, 0)
        page.get(URL_TARGET)

        print("Menunggu Loading (40 detik)...")
        time.sleep(40)
        
        if not page.ele('tag:body'):
            print("Gagal Load (Layar Putih).")
            return
        
        try:
            page.run_js("document.body.style.zoom = '25%'")
        except: pass

        ref = db.reference('screener_full_data')
        print("MONITORING AKTIF...")

        cycle = 0
        while True:
            try:
                page.scroll.to_bottom(); time.sleep(1)
                page.scroll.to_top(); time.sleep(1)
                
                raw_text = page.run_js("return document.body.innerText")
                lines = raw_text.split('\n')
                
                data_batch = {}
                count = 0
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                for i, line in enumerate(lines):
                    line = line.strip()
                    # Cari Simbol (2-6 Huruf Besar)
                    if 2 <= len(line) <= 6 and line.isalpha() and line.isupper():
                        symbol = line
                        try:
                            # Cek data di bawahnya
                            if i + 35 < len(lines):
                                raw_values = lines[i+1 : i+37]
                                c_data = {'updated': ts}
                                
                                # Validasi: Data pertama harus mengandung angka atau $
                                valid_check = raw_values[0]
                                if any(c.isdigit() for c in valid_check) or '$' in valid_check:
                                    for k, key_name in enumerate(COLUMNS_KEYS):
                                        if k < len(raw_values):
                                            c_data[key_name] = raw_values[k]
                                        else:
                                            c_data[key_name] = "-"
                                    
                                    symbol_clean = symbol.replace('.', '_')
                                    data_batch[symbol_clean] = c_data
                                    count += 1
                        except:
                            continue

                if data_batch:
                    try:
                        ref.update(data_batch)
                        sys.stdout.write(f"\r✅ TERKIRIM: {count} Koin (Mode Cerdas)   ")
                        sys.stdout.flush()
                    except: pass
                else:
                    sys.stdout.write("\r⚠️ Data Kosong. Mencoba scroll lagi...        ")
                    page.scroll.down(500)
                
                cycle += 1
                if cycle >= 30: gc.collect(); cycle = 0
                time.sleep(5)

            except Exception:
                pass

    except Exception as e:
        print("Error Fatal: " + str(e))

if __name__ == "__main__":
    try: run_smart_scanner()
    except: pass
    input("\nTekan Enter...")