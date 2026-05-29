# Copyright (c) 2026 YourName <your.email@example.com>
# This software is released under the MIT License.
# http://opensource.org


import tkinter as tk
from tkinter import messagebox
import urllib.request
import urllib.error

class MediaRemoteClient:
    def __init__(self, root):
        self.root = root
        self.root.title("Ubuntu Media Remote")
        self.root.geometry("350x260")
        self.root.configure(bg="#222222")

        # --- 接続設定エリア ---
        config_frame = tk.LabelFrame(root, text=" 接続設定 ", bg="#222222", fg="#ffffff", padx=10, pady=10)
        config_frame.pack(padx=15, pady=15, fill="x")

        tk.Label(config_frame, text="IPアドレス:", bg="#222222", fg="#ffffff").grid(row=0, column=0, sticky="w")
        self.entry_ip = tk.Entry(config_frame, width=15)
        self.entry_ip.insert(0, "192.168.1.X")  # 初期値のヒント
        self.entry_ip.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(config_frame, text="ポート:", bg="#222222", fg="#ffffff").grid(row=1, column=0, sticky="w")
        self.entry_port = tk.Entry(config_frame, width=8)
        self.entry_port.insert(0, "5000")       # 初期値のヒント
        self.entry_port.grid(row=1, column=1, padx=5, pady=2, sticky="w")

        # --- メディアコントロールエリア ---
        ctrl_frame = tk.Frame(root, bg="#222222")
        ctrl_frame.pack(padx=15, pady=5)

        # メディア操作ボタン
        btn_prev = tk.Button(ctrl_frame, text="⏮ 前へ", width=8, command=lambda: self.post_action("previous"))
        btn_prev.grid(row=0, column=0, padx=5, pady=5)

        btn_pp = tk.Button(ctrl_frame, text="⏸ 再生/一時停止", width=14, command=lambda: self.post_action("play-pause"))
        btn_pp.grid(row=0, column=1, padx=5, pady=5)

        btn_next = tk.Button(ctrl_frame, text="⏭ 次へ", width=8, command=lambda: self.post_action("next"))
        btn_next.grid(row=0, column=2, padx=5, pady=5)

        # 音量操作ボタン
        btn_vdown = tk.Button(ctrl_frame, text="🔉 音量下げる", width=12, command=lambda: self.post_action("volume_down"))
        btn_vdown.grid(row=1, column=0, columnspan=2, padx=5, pady=10, sticky="e")

        btn_vup = tk.Button(ctrl_frame, text="🔊 音量上げる", width=12, command=lambda: self.post_action("volume_up"))
        btn_vup.grid(row=1, column=1, columnspan=2, padx=5, pady=10, sticky="e")

    def post_action(self, action):
        ip = self.entry_ip.get().strip()
        port = self.entry_port.get().strip()
        url = f"http://{ip}:{port}/api/{action}"

        # 外部ライブラリ依存を無くすため、Python標準のurllibでPOST送信
        req = urllib.request.Request(url, data=b"", method="POST")
        try:
            with urllib.request.urlopen(req, timeout=2) as response:
                if response.status != 200:
                    print(f"サーバーエラー: {response.status}")
        except urllib.error.URLError as e:
            messagebox.showerror("通信エラー", f"サーバーに接続できません。\nIPやポート、ネットワークを確認してください。\n({e.reason})")

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaRemoteClient(root)
    root.mainloop()
