import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage
from dotenv import load_dotenv
from database import Database

load_dotenv()

app = Flask(__name__)

line_bot_api = LineBotApi(os.environ["LINE_CHANNEL_ACCESS_TOKEN"])
handler = WebhookHandler(os.environ["LINE_CHANNEL_SECRET"])

db = Database()
db.create_table()

@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    text = event.message.text

    # --- 1. 案内メッセージ（リッチメニュー用） ---
    # ボタンが押された時に、使い方を案内します
    if text == "登録方法":
        msg = "✏️ 登録の方法\n\n「品目 金額」のようにスペースで区切って送ってください。\n\n例：ランチ 800"
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=msg))
        return

    if text == "削除方法":
        msg = "🗑️ 削除の方法\n\nまず「履歴」を見てIDを確認し、「削除 ID」と送ってください。\n\n例：削除 5"
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=msg))
        return

    if text == "修正方法":
        msg = "🔄 修正の方法\n\nまず「履歴」を見てIDを確認し、「修正 ID 新しい品目 新しい金額」と送ってください。\n\n例：修正 5 ランチ 1000"
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=msg))
        return

    if text == "使い方" or text == "ヘルプ":
        msg = (
            "📖 家計簿Botの使い方\n\n"
            "■登録：品目 金額（例：ランチ 800）\n"
            "■履歴：履歴を見る\n"
            "■削除：削除 [ID]（例：削除 1）\n"
            "■修正：修正 [ID] [品目] [金額]\n"
            "（例：修正 1 ランチ 1000）"
        )
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=msg))
        return

    # --- 2. 「履歴」機能 ---
    if text == "履歴":
        items = db.get_history()
        if not items:
            response_message = "まだ記録がありません。"
        else:
            response_message = "📋 直近の履歴（最新5件）\n----------------\n"
            for item in items:
                response_message += f"[{item[0]}] {item[3]} : {item[1]} {item[2]}円\n"
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=response_message))
        return

    # --- 3. 「削除」機能 ---
    if text.startswith("削除"):
        try:
            parts = text.split()
            if len(parts) == 2:
                expense_id = int(parts[1])
                db.delete_expense(expense_id)
                line_bot_api.reply_message(event.reply_token, TextSendMessage(text=f"ID: {expense_id} のデータを削除しました🗑️"))
            else:
                line_bot_api.reply_message(event.reply_token, TextSendMessage(text="削除するには「削除 番号」のように送ってください。\n例：削除 1"))
        except ValueError:
            line_bot_api.reply_message(event.reply_token, TextSendMessage(text="番号は数字で指定してください。\n例：削除 1"))
        return

    # --- 4. 「修正」機能（新規追加！） ---
    if text.startswith("修正"):
        try:
            # "修正 1 ランチ 1000" -> ["修正", "1", "ランチ", "1000"]
            parts = text.split()
            if len(parts) == 4:
                expense_id = int(parts[1])
                new_name = parts[2]
                new_price = int(parts[3])

                db.update_expense(expense_id, new_name, new_price)

                line_bot_api.reply_message(
                    event.reply_token,
                    TextSendMessage(text=f"ID: {expense_id} を「{new_name} {new_price}円」に修正しました🔄")
                )
            else:
                line_bot_api.reply_message(event.reply_token, TextSendMessage(text="修正形式が違います。\n例：修正 1 ランチ 1000"))
        except ValueError:
            line_bot_api.reply_message(event.reply_token, TextSendMessage(text="IDと金額は数字で入力してください。"))
        return

    # --- 5. 登録機能（それ以外） ---
    try:
        text = text.replace("　", " ")
        item_name, item_price = text.split()
        item_price = int(item_price)

        db.add_expense(item_name, item_price)
        total = db.get_monthly_total()

        reply_text = f"「{item_name}」を{item_price}円で登録しました。\n今月の合計: {total}円"
        line_bot_api.reply_message(event.reply_token, TextSendMessage(text=reply_text))

    except ValueError:
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text="入力形式が間違っています。\nまずはメニューの「使い方」を押してみてください👇")
        )

if __name__ == "__main__":
    app.run(port=5000)
