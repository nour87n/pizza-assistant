import os
import gspread
from dotenv import load_dotenv
load_dotenv()

HEADER = ["time", "restaurant", "items", "zone", "address", "phone", "delivery_fee", "total_da"]

def save_order(tk):
    ws = gspread.service_account(filename="credentials.json").open_by_key(os.environ["GOOGLE_SHEET_ID"]).sheet1
    if not ws.get_all_values():
        ws.append_row(HEADER)
    items = "; ".join(f"{i['qty']}x {i['item']} ({i['size']}) {' '.join(i['options'])}".strip() for i in tk["items"])
    ws.append_row([tk["time"], tk["restaurant"], items, tk["zone"], tk["address"], tk["phone"], tk["delivery_fee"], tk["total_da"]])