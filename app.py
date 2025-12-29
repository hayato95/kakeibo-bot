import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage
from dotenv import load_dotenv
from database import Database

# .envファイルを読み込む
load_dotenv()

app = Flask(__name__)

# LINE Botの設定
line_bot_api = LineBotApi(os.environ["LINE_CHANNEL_ACCESS_TOKEN"])
handler = WebhookHandler(os.environ["LINE_CHANNEL_SECRET"])

# データベースの準備（テーブル作成）
db = Database()
db.create_table()

@app.route("/callback", methods=['POST'])
def callback():
    # LINEからの署名検証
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

    # --- 1. 「履歴」機能 ---
    if text == "履歴":
        items = db.get_history()

        if not items:
            response_message = "まだ記録がありません。"
        else:
            response_message = "📋 直近の履歴（最新5件）\n"
            response_message += "----------------\n"
            for item in items:
                # item = (id, 品目, 金額, 日付)
                response_message += f"[{item[0]}] {item[3]} : {item[1]} {item[2]}円\n"

        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=response_message)
        )
        return

    # --- 2. 「削除」機能（追加！） ---
    # 「削除 1」のように、先頭が「削除」で始まる場合
    elif text.startswith("削除"):
        try:
            # "削除 1" をスペースで分けて、番号を取り出す
            parts = text.split()
            if len(parts) == 2:
                expense_id = int(parts[1])

                # 削除実行
                db.delete_expense(expense_id)

                line_bot_api.reply_message(
                    event.reply_token,
                    TextSendMessage(text=f"ID: {expense_id} のデータを削除しました🗑️")
                )
            else:
                line_bot_api.reply_message(
                    event.reply_token,
                    TextSendMessage(text="削除するには「削除 番号」のように送ってください。\n例：削除 1")
                )
        except ValueError:
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text="番号は数字で指定してください。\n例：削除 1")
            )
        return

    # --- 3. 家計簿登録機能（それ以外） ---
    else:
        try:
            # 全角スペース対応
            text = text.replace("　", " ")
            item_name, item_price = text.split()
            item_price = int(item_price)

            db.add_expense(item_name, item_price)
            total = db.get_monthly_total()

            reply_text = f"「{item_name}」を{item_price}円で登録しました。\n今月の合計: {total}円"

            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=reply_text)
            )

        except ValueError:
            error_message = (
                "入力形式が間違っています。\n"
                "・登録：品目 金額（例：ランチ 800）\n"
                "・履歴：履歴\n"
                "・削除：削除 番号（例：削除 1）"
            )
            line_bot_api.reply_message(
                event.reply_token,
                TextSendMessage(text=error_message)
            )

    # --- 2. 家計簿登録機能（品目 金額） ---
    try:
        # 全角スペースがあれば半角に変換してから分割
        text = text.replace("　", " ")
        item_name, item_price = text.split()
        item_price = int(item_price)

        # データベースに追加
        db.add_expense(item_name, item_price)

        # 合計を計算
        total = db.get_monthly_total()

        reply_text = f"「{item_name}」を{item_price}円で登録しました。\n今月の合計: {total}円"

        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=reply_text)
        )

    except ValueError:
        # 入力フォーマットエラー時
        error_message = (
            "入力形式が間違っています。\n"
            "「品目 金額」のようにスペースで区切ってください。\n"
            "例：ランチ 800\n\n"
            "※履歴を見たい場合は「履歴」と送信してください。"
        )
        line_bot_api.reply_message(
            event.reply_token,
            TextSendMessage(text=error_message)
        )

if __name__ == "__main__":
    app.run(port=5000)
