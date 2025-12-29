import sqlite3
import datetime
from dateutil.relativedelta import relativedelta

class Database:
    def __init__(self, db_path="kakeibo.db"):
        self.db_path = db_path
        self._create_table()

    def _get_connection(self):
        """DB接続を取得するヘルパーメソッド"""
        return sqlite3.connect(self.db_path)

    def _create_table(self):
        """テーブルが存在しない場合に作成する"""
        conn = self._get_connection()
        cursor = conn.cursor()
        # ID, ユーザーID, 日付, 品目, 金額
        # ※ユーザーIDはLINEから来るU...という文字列です
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                date DATE NOT NULL,
                item TEXT NOT NULL,
                amount INTEGER NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def add_expense(self, user_id, item, amount):
        """支出を登録し、登録後の今月の合計金額を返す"""
        conn = self._get_connection()
        cursor = conn.cursor()
        today = datetime.date.today()

        try:
            # 1. 登録 (INSERT)
            cursor.execute(
                "INSERT INTO expenses (user_id, date, item, amount) VALUES (?, ?, ?, ?)",
                (user_id, today.isoformat(), item, amount)
            )
            # 2. 確定 (COMMIT) - ここで確実に保存
            conn.commit()

            # 3. 再集計 (SELECT SUM)
            # 今月の範囲を計算
            start_date = today.replace(day=1) # 今月1日

            cursor.execute("""
                SELECT SUM(amount) FROM expenses
                WHERE user_id = ? AND date >= ?
            """, (user_id, start_date.isoformat()))

            total = cursor.fetchone()[0]
            return total if total else 0

        except Exception as e:
            conn.rollback() # 失敗したら取り消し
            print(f"Error: {e}")
            return None
        finally:
            conn.close()

    def get_history(self, limit=5):
        """直近のデータを取得する"""
        conn = sqlite3.connect(self.dbname)
        cur = conn.cursor()

        # 新しい順にデータを取得（id, 品目, 金額, 日付）
        cur.execute("SELECT id, item_name, price, date FROM expense ORDER BY id DESC LIMIT ?", (limit,))
        items = cur.fetchall()

        conn.close()
        return items

# 動作確認用（このファイルを直接実行した時だけ動く）
if __name__ == "__main__":
    db = Database()
    # テストデータ: user_id="dummy_user", item="テストランチ", amount=1000
    new_total = db.add_expense("dummy_user", "テストランチ", 1000)
    print(f"登録完了！今月の合計: {new_total}円")
