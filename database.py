import sqlite3
import datetime

class Database:
    def __init__(self, dbname="kakeibo.db"):
        self.dbname = dbname

    def create_table(self):
        """テーブルが存在しなければ作成する"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()
        # id, item_name, price, date の4つの列を作る
        cur.execute(
            "CREATE TABLE IF NOT EXISTS expense (id INTEGER PRIMARY KEY AUTOINCREMENT, item_name TEXT, price INTEGER, date TEXT)"
        )
        conn.commit()
        conn.close()

    def add_expense(self, item_name, price):
        """家計簿データを追加する"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()
        date = datetime.date.today()
        # データを挿入
        cur.execute(
            "INSERT INTO expense (item_name, price, date) VALUES (?, ?, ?)",
            (item_name, price, date)
        )
        conn.commit()
        conn.close()

    def get_monthly_total(self):
        """今月の合計金額を計算する"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()

        # 今月の日付（例: 2025-12-%）に一致するデータを集計
        current_month = datetime.date.today().strftime('%Y-%m-%%')
        cur.execute("SELECT SUM(price) FROM expense WHERE date LIKE ?", (current_month,))

        result = cur.fetchone()
        total = result[0] if result[0] else 0  # データがない場合は0円にする

        conn.close()
        return total

    def get_history(self, limit=5):
        """直近のデータを取得する（デフォルト最新5件）"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()

        # IDの大きい順（新しい順）に取得
        cur.execute("SELECT id, item_name, price, date FROM expense ORDER BY id DESC LIMIT ?", (limit,))
        items = cur.fetchall()

        conn.close()
        return items

    def delete_expense(self, expense_id):
        """指定されたIDのデータを削除する"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()

        # 指定されたIDの行を削除
        cur.execute("DELETE FROM expense WHERE id=?", (expense_id,))

        conn.commit()
        conn.close()
