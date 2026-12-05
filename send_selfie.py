"""朝・深夜の自撮り画像を、自分のLINEに送るプログラム。

使い方:
  python3 send_selfie.py prepare   小さい画像を作る(Pillowが必要)
  python3 send_selfie.py morning   朝の画像を送る(night も同じ)
トークンとユーザーIDは、GitHubのSecretsから環境変数で受け取る。
"""
import json
import os
import sys
import urllib.error
import urllib.request

# --- ここは必要なら書き換える -------------------------------
OWNER = "freeai175"
REPO = "selfie-bot"
BRANCH = "main"

IMAGES = {"morning": "morning.png", "night": "night.png"}
MESSAGES = {"morning": "おはよう", "night": "まだ起きてるよ"}
# ----------------------------------------------------------


def raw_url(path):
    return f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/{path}"


def prepare():
    """LINEの制限(プレビューは1MBまで)に収まる小さいJPEGを作る。"""
    from PIL import Image

    os.makedirs("small", exist_ok=True)
    for kind, name in IMAGES.items():
        for suffix, width in (("full", 1536), ("preview", 480)):
            out = f"small/{kind}_{suffix}.jpg"
            if os.path.exists(out):
                continue
            img = Image.open(name).convert("RGB")
            if img.width > width:
                height = round(img.height * width / img.width)
                img = img.resize((width, height), Image.LANCZOS)
            img.save(out, "JPEG", quality=85)
            print("作った:", out, os.path.getsize(out), "bytes")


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
    if kind == "prepare":
        prepare()
        return
    if kind not in IMAGES:
        sys.exit("prepare か morning か night を指定してね")

    token = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.environ.get("LINE_USER_ID")
    if not token or not user_id:
        sys.exit("SecretsにトークンとユーザーIDが入っていないよ")

    messages = [
        {
            "type": "image",
            "originalContentUrl": raw_url(f"small/{kind}_full.jpg"),
            "previewImageUrl": raw_url(f"small/{kind}_preview.jpg"),
        },
        {"type": "text", "text": MESSAGES[kind]},
    ]
    try:
        print("送信できた:", push(token, user_id, messages))
    except urllib.error.HTTPError as e:
        sys.exit(f"送信に失敗: {e.code} {e.read().decode('utf-8', 'replace')}")


if __name__ == "__main__":
    main()
