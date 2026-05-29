# Copyright (c) 2026 YourName <your.email@example.com>
# This software is released under the MIT License.
# http://opensource.org


import sys
import os
import socket
import shutil
import subprocess
import threading
from flask import Flask, jsonify

# Textual 関連のインポート
from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Static, Log
from textual.containers import Container, Horizontal

import qrcode

# --- [Flask サーバー定義] ---
flask_app = Flask(__name__)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ubuntu Media Remote</title>
    <style>
        body { text-align: center; font-family: sans-serif; background: #1e1e1e; color: #eceff1; padding: 40px 10px; user-select: none; }
        .container { max-width: 400px; margin: 0 auto; background: #2d2d2d; padding: 30px; border-radius: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.5); }
        h2 { margin-bottom: 30px; color: #4caf50; }
        button { font-size: 20px; margin: 10px; padding: 15px 25px; border-radius: 10px; border: none; background: #444; color: #fff; cursor: pointer; transition: 0.2s; -webkit-tap-highlight-color: transparent; }
        button:hover { background: #555; }
        button:active { background: #4caf50; }
        .vol-container { margin-top: 30px; }
    </style>
</head>
<body>
    <div class="container">
        <h2>Media Control</h2>
        <div>
            <button onclick="sendAction('previous')">⏮ 前へ</button>
            <button onclick="sendAction('play-pause')">⏸ 再生/一時停止</button>
            <button onclick="sendAction('next')">⏭ 次へ</button>
        </div>
        <div class="vol-container">
            <p>OS音量調整</p>
            <button onclick="sendAction('volume_down')">🔉 下げる</button>
            <button onclick="sendAction('volume_up')">🔊 上げる</button>
        </div>
    </div>
    <script>
        function sendAction(action) { fetch('/api/' + action, { method: 'POST' }); }
    </script>
</body>
</html>
"""

def run_playerctl(args):
    try:
        uid = subprocess.check_output("id -u", shell=True).decode().strip()
        env = os.environ.copy()
        env["XDG_RUNTIME_DIR"] = f"/run/user/{uid}"
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{uid}/bus"
        subprocess.run(f"playerctl {args}", shell=True, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass

def run_os_volume(args):
    subprocess.run(f"pactl set-sink-volume @DEFAULT_SINK@ {args}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

@flask_app.route('/')
def index():
    tui_log("[ブラウザ訪問] 端末がWebUIに接続しました。")
    return HTML_PAGE

@flask_app.route('/api/<action>', methods=['POST'])
def api_action(action):
    tui_log(f"[API受信] アクション: {action}")
    if action == 'play-pause': run_playerctl('play-pause')
    elif action == 'next': run_playerctl('next')
    elif action == 'previous': run_playerctl('previous')
    elif action == 'volume_up': run_os_volume('+5%')
    elif action == 'volume_down': run_os_volume('-5%')
    return jsonify({"status": "success", "action": action})

# --- [TUIからログを出力するためのグローバル関数ポインタ] ---
tui_log = lambda msg: print(msg)

# --- [Textual TUI アプリケーション定義] ---
class MediaServerTUI(App):
    CSS = """
    Screen {
        align: center middle;
        background: #1e1e1e;
    }
    #main-layout {
        width: 80;
        height: 26;
        border: round #4caf50;
        background: #2d2d2d;
        padding: 1 2;
    }
    #qr-pane {
        width: 35;
        height: 18;
        content-align: center middle;
        background: #ffffff;
        color: #000000;
        border: solid #aaaaaa;
    }
    #info-pane {
        width: 39;
        margin-left: 2;
    }
    .title {
        text-style: bold;
        color: #4caf50;
        margin-bottom: 1;
    }
    .url-box {
        background: #333333;
        color: #ffffff;
        padding: 0 1;
        margin: 1 0;
    }
    #api-log {
        height: 6;
        border: solid #555555;
        background: #151515;
    }
    """
    
    BINDINGS = [("q", "quit", "終了 (Quit)")]

    def __init__(self, url, **kwargs):
        super().__init__(**kwargs)
        self.url = url

    def generate_text_qrcode(self) -> str:
        """QRコードを特殊な文字ブロック(CUI用)として生成する"""
        qr = qrcode.QRCode(version=1, box_size=1, border=1)
        qr.add_data(self.url)
        qr.make(fit=True)
        
        # ターミナル用の文字列としてQRを取得
        f = os.popen(f"python3 -c 'import qrcode; qr=qrcode.QRCode(version=1, border=1); qr.add_data(\"{self.url}\"); qr.print_ascii(invert=True)'")
        return f.read()

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        
        # CUI用のQR文字絵を取得
        qr_text = self.generate_text_qrcode()
        
        with Container(id="main-layout"):
            with Horizontal():
                # 左側：QRコード
                yield Static(qr_text, id="qr-pane")
                
                # 右側：ステータス情報
                with Container(id="info-pane"):
                    yield Static("Ubuntu Media Remote Server", classes="title")
                    yield Static("スマートフォン等のカメラで左のQRコードを\nスキャンすると、ブラウザ操作画面が開きます。")
                    yield Static(f" [URL] {self.url} ", classes="url-box")
                    yield Static("\n[リアルタイムAPIログ]")
                    log_widget = Log(id="api-log")
                    yield log_widget
                    
        yield Footer()

    def on_mount(self) -> None:
        global tui_log
        # グローバル関数をTextualのLogウィジェットへの書き込みに差し替える
        log_widget = self.query_one("#api-log", Log)
        def write_log(msg: str) -> None:
            if threading.get_ident() == self._thread_id:
                log_widget.write_line(msg)
            else:
                self.call_from_thread(log_widget.write_line, msg)

        tui_log = write_log
        tui_log("[システム] TUIの初期化が完了しました。")

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

if __name__ == '__main__':
    # 1. 前提アプリケーションの存在チェック
    required_commands = {"playerctl": "sudo apt install playerctl", "pactl": "sudo apt install pulseaudio-utils"}
    missing = [cmd for cmd in required_commands if not shutil.which(cmd)]
    if missing:
        print("=" * 60)
        print("【エラー】システムに必要なコマンドが不足しています。")
        for cmd in missing: print(f"  ■ {cmd} がありません: {required_commands[cmd]}")
        print("=" * 60)
        sys.exit(1)

    # 2. ポート番号の取得
    port = 5000
    if len(sys.argv) > 1:
        try: port = int(sys.argv[1])
        except ValueError: sys.exit(1)

    local_ip = get_local_ip()
    target_url = f"http://{local_ip}:{port}"

    # 3. Flaskサーバーをバックグラウンドスレッドで起動
    # Textualとの競合やリローダーの無限ループを防ぐため、use_reloader=Falseが必須
    flask_thread = threading.Thread(target=lambda: flask_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False))
    flask_thread.daemon = True
    flask_thread.start()

    # 4. メインスレッドでTextual TUIを起動
    app = MediaServerTUI(url=target_url)
    app.run()
