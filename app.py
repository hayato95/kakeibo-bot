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

# LINE Developersで取得するキーを環境変数から読み込む
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
LINE_CHANNEL_SECRET = os.environ.get("LINE_CHANNEL_SECRET")

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)
db = Database()

# LINEからのアクセスを受け取る「窓口」
@app.route("/callback", methods=['POST'])
def callback():
    # 署名の検証（LINEからの正当なリクエストか確認）
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    app.logger.info("Request body: " + body)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'

# メッセージを受け取った時の処理
@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    text = event.message.text  # 受信したメッセージ
    user_id = event.source.user_id # 送信者のID

    # 1. 入力データの解析 (例: "ランチ 800")
    try:
        # スペースで分割 (全角スペースも対応するためにsplit()を使用)
        parts = text.split()

        # 2つの要素（品目と金額）があるかチェック
        if len(parts) == 2:
            item = parts[0]
            amount = int(parts[1]) # 金額を数値に変換

            # 2. データベースへの登録と集計
            total = db.add_expense(user_id, item, amount)

            # 3. 返信メッセージの作成
            if total is not None:
                reply_text = f"「{item}」を{amount}円で登録しました。\n今月の合計: {total}円"
            else:
                reply_text = "エラーが発生しました。もう一度お試しください。"

        else:
            # フォーマットが違う場合
            reply_text = "【入力エラー】\n「品目 金額」の形式で入力してください。\n例：ランチ 800"

    except ValueError:
        # 金額が数字じゃない場合
        reply_text = "【入力エラー】\n金額は数字で入力してください。\n例：ランチ 800"

    # LINEに返信
    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    app.run(port=5000)
