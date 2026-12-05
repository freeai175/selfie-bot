"""朝・深夜の自撮り画像を、自分のLINEに送るプログラム。

使い方: python3 send_selfie.py morning   (または night)
トークンとユーザーIDは、GitHubのSecretsから環境変数で受け取る。
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

# --- ここは必要なら書き換える -------------------------------
OWNER = "freeai175"
REPO = "selfie-bot"
BRANCH = "main"

IMAGES = {"morning": "morning.png", "night": "night.png"}
MESSAGES = {"morning": "おはよう", "night": "まだ起きてるよ"}
# ----------------------------------------------------------


def raw_url(name):
    return f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/{name}"


def resized(url, width):
    """LINEの画像サイズ制限(プレビューは1MBまで)に収めるため、
    無料の画像変換サービス(wsrv.nl)で小さいJPEGにして渡す。"""
    query = urllib.parse.urlencode({"url": url, "w": width, "output": "jpg", "q": 85})
    return "https://wsrv.nl/?" + query


def push(token, user_id, messages):
    body = json.dumps({"to": user_id, "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.line.me/v2/bot/message/push",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.status


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else ""
    if kind not in IMAGES:
        sys.exit("morning か night を指定してね")

    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.environ.get("LINE_USER_ID")
    if not token or not user_id:
        sys.exit("SecretsにトークンとユーザーIDが入っていないよ")

    src = raw_url(IMAGES[kind])
    # 1回目は変換サービス経由、だめだったら元の画像のURLで再挑戦する
    attempts = [(resized(src, 1536), resized(src, 480)), (src, src)]

    for original, preview in attempts:
        messages = [
            {
                "type": "image",
                "originalContentUrl": original,
                "previewImageUrl": preview,
            },
            {"type": "text", "text": MESSAGES[kind]},
        ]
        try:
            status = push(token, user_id, messages)
            print("送信できた:", status)
            return
        except urllib.error.HTTPError as e:
            print("送信に失敗:", e.code, e.read().decode("utf-8", "replace"))

    sys.exit(1)


if __name__ == "__main__":
    main()
