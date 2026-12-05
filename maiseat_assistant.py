# -*- coding: utf-8 -*-
"""
PARK SIWOO / MAISEAT personal ticketing companion
V1.0 - local desktop assistant; no website automation.
Python 3.10+; standard library only.
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from pathlib import Path
from datetime import datetime, timezone, timedelta
import webbrowser
import json
import sys

APP_DIR = Path.home() / "MAISEAT_ParkSiwoo_Assistant"
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "assistant.db"
CONFIG = {
    "event": "PARK SIWOO - INUFF COMPANY : OFFICE CRUSH",
    "platform": "MAISEAT",
    "event_id": "18796",
    "url": "https://www.maiseat.com/zh-CN/skuSelect/18796",
    "sale_time": "2026-12-08T14:00:00+08:00",
    "show_time": "2026-12-26 14:00 (Hong Kong time)",
    "quantity": 1,
    "tiers": [
        {"name": "SVIP", "price": 2080, "priority": 1},
        {"name": "VIP", "price": 1580, "priority": 2},
        {"name": "A區", "price": 980, "priority": 3},
    ],
}

STAGES = [
    "待开售 / 准备就绪",
    "排队中（由本人在官方页面查看）",
    "已进入购票页面（由本人确认）",
    "订单信息核对",
    "等待本人付款",
    "已完成 / 已记录",
]

def now_hk():
    return datetime.now(timezone(timedelta(hours=8)))

def parse_sale():
    return datetime.fromisoformat(CONFIG["sale_time"])

class Assistant:
    def __init__(self, root):
        self.root = root
        self.root.title("PARK SIWOO · MAISEAT 购票助手 V1.0")
        self.root.geometry("900x700")
        self.root.minsize(820, 620)
        self.stage_index = 0
        self.test_mode = False
        self.init_db()
        self.build_ui()
        self.refresh_clock()
        self.log("程序启动。当前为本地辅助模式，不会自动操作MAISEAT网页。")

    def init_db(self):
        with sqlite3.connect(DB_PATH) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                mode TEXT NOT NULL,
                stage TEXT NOT NULL,
                note TEXT NOT NULL
            )""")

    def log(self, note):
        stamp = now_hk().strftime("%Y-%m-%d %H:%M:%S")
        mode = "测试" if self.test_mode else "正式"
        with sqlite3.connect(DB_PATH) as con:
            con.execute("INSERT INTO logs(created_at,mode,stage,note) VALUES(?,?,?,?)",
                        (stamp, mode, STAGES[self.stage_index], note))
        if hasattr(self, "log_box"):
            self.log_box.insert("end", f"[{stamp}] [{mode}] {note}\n")
            self.log_box.see("end")

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("vista")
        except tk.TclError:
            pass

        header = ttk.Frame(self.root, padding=(18, 14))
        header.pack(fill="x")
        ttk.Label(header, text="PARK SIWOO · OFFICE CRUSH", font=("Microsoft YaHei UI", 18, "bold")).pack(anchor="w")
        ttk.Label(header, text="MAISEAT 香港站｜单人单票｜本地运行", foreground="#555").pack(anchor="w", pady=(3,0))

        info = ttk.LabelFrame(self.root, text="本场固定购票参数", padding=12)
        info.pack(fill="x", padx=18, pady=6)
        left = ttk.Frame(info)
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="开售：2026-12-08 14:00（香港时间）").pack(anchor="w")
        ttk.Label(left, text="演出：2026-12-26 14:00｜购买数量：1张").pack(anchor="w", pady=(4,0))
        ttk.Label(left, text="入口：maiseat.com｜活动ID：18796").pack(anchor="w", pady=(4,0))
        right = ttk.Frame(info)
        right.pack(side="right", padx=12)
        ttk.Button(right, text="打开官方购票页面", command=self.open_site).pack()

        tiers = ttk.LabelFrame(self.root, text="票档优先级（固定）", padding=12)
        tiers.pack(fill="x", padx=18, pady=6)
        for t in CONFIG["tiers"]:
            ttk.Label(tiers, text=f'{t["priority"]}. {t["name"]}　HKD {t["price"]:,}',
                      font=("Microsoft YaHei UI", 11, "bold" if t["priority"] == 1 else "normal")).pack(side="left", padx=(0,24))

        status = ttk.LabelFrame(self.root, text="运行状态", padding=12)
        status.pack(fill="x", padx=18, pady=6)
        self.clock_var = tk.StringVar(value="香港时间：")
        ttk.Label(status, textvariable=self.clock_var, font=("Consolas", 12)).pack(anchor="w")
        self.countdown_var = tk.StringVar(value="距离开售：")
        ttk.Label(status, textvariable=self.countdown_var, font=("Microsoft YaHei UI", 11, "bold")).pack(anchor="w", pady=(4,4))
        self.stage_var = tk.StringVar(value=STAGES[0])
        ttk.Label(status, text="当前流程：", foreground="#555").pack(anchor="w")
        ttk.Label(status, textvariable=self.stage_var, font=("Microsoft YaHei UI", 12, "bold")).pack(anchor="w", pady=(2,0))

        controls = ttk.LabelFrame(self.root, text="操作区", padding=12)
        controls.pack(fill="x", padx=18, pady=6)
        row1 = ttk.Frame(controls)
        row1.pack(fill="x")
        ttk.Button(row1, text="开始测试模式", command=self.start_test).pack(side="left", padx=(0,8))
        ttk.Button(row1, text="模拟完整流程", command=self.run_full_test).pack(side="left", padx=8)
        ttk.Button(row1, text="退出测试 / 正式模式", command=self.reset_mode).pack(side="left", padx=8)
        ttk.Button(row1, text="导出测试报告", command=self.export_report).pack(side="right")
        row2 = ttk.Frame(controls)
        row2.pack(fill="x", pady=(10,0))
        ttk.Button(row2, text="记录：已进入排队", command=lambda: self.set_stage(1)).pack(side="left", padx=(0,6))
        ttk.Button(row2, text="记录：已进入购票页", command=lambda: self.set_stage(2)).pack(side="left", padx=6)
        ttk.Button(row2, text="进入订单核对", command=lambda: self.set_stage(3)).pack(side="left", padx=6)
        ttk.Button(row2, text="等待付款", command=lambda: self.set_stage(4)).pack(side="left", padx=6)
        ttk.Button(row2, text="记录完成", command=lambda: self.set_stage(5)).pack(side="left", padx=6)

        note = ttk.Label(self.root,
            text="安全边界：本软件不读取密码/Cookie/验证码，不自动刷新排队页、不自动点击购票或提交订单、不处理支付。请按MAISEAT页面指引操作。",
            foreground="#9a4b00", wraplength=850, justify="left")
        note.pack(fill="x", padx=20, pady=(5,8))

        log_frame = ttk.LabelFrame(self.root, text="本地运行日志", padding=8)
        log_frame.pack(fill="both", expand=True, padx=18, pady=(0,16))
        self.log_box = tk.Text(log_frame, height=10, wrap="word", font=("Consolas", 9))
        self.log_box.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(log_frame, command=self.log_box.yview)
        scroll.pack(side="right", fill="y")
        self.log_box.configure(yscrollcommand=scroll.set)

    def open_site(self):
        webbrowser.open(CONFIG["url"])
        self.log("已请求打开MAISEAT官方活动页面。请本人登录并操作。")

    def refresh_clock(self):
        now = now_hk()
        self.clock_var.set("香港时间：" + now.strftime("%Y-%m-%d %H:%M:%S"))
        if self.test_mode:
            self.countdown_var.set("测试模式：真实开售时间不会触发任何网站操作")
        else:
            delta = parse_sale() - now
            if delta.total_seconds() > 0:
                secs = int(delta.total_seconds())
                days, rem = divmod(secs, 86400)
                hours, rem = divmod(rem, 3600)
                mins, seconds = divmod(rem, 60)
                self.countdown_var.set(f"距离开售：{days}天 {hours:02d}:{mins:02d}:{seconds:02d}")
            else:
                self.countdown_var.set("已到计划开售时间。请按官方页面指引操作。")
        self.root.after(1000, self.refresh_clock)

    def start_test(self):
        self.test_mode = True
        self.stage_index = 0
        self.stage_var.set("【测试】" + STAGES[0])
        self.log("已进入测试模式；不会访问或操作真实购票流程。")
        messagebox.showinfo("测试模式", "测试模式已启动。可运行完整模拟流程，验证本地软件状态与日志。")

    def set_stage(self, index, test_action=False):
        if not self.test_mode and index > 0:
            # Real mode only records user-reported status; it does not operate the site.
            if not messagebox.askyesno("确认记录", "确认你已在官方页面亲自完成该步骤？程序只记录状态，不会代替你操作网页。"):
                return
        self.stage_index = index
        prefix = "【测试】" if self.test_mode else ""
        self.stage_var.set(prefix + STAGES[index])
        self.log("状态更新：" + STAGES[index])

    def run_full_test(self):
        self.test_mode = True
        self.stage_index = 0
        self.stage_var.set("【测试】" + STAGES[0])
        self.log("开始自动化测试：检查配置、票档顺序、数量、状态流转。")
        checks = []
        checks.append(("活动ID", CONFIG["event_id"] == "18796"))
        checks.append(("购买数量", CONFIG["quantity"] == 1))
        checks.append(("票档优先级", [x["name"] for x in sorted(CONFIG["tiers"], key=lambda x:x["priority"])] == ["SVIP","VIP","A區"]))
        checks.append(("票价配置", [x["price"] for x in sorted(CONFIG["tiers"], key=lambda x:x["priority"])] == [2080,1580,980]))
        checks.append(("开售时间格式", parse_sale().isoformat() == CONFIG["sale_time"]))
        for name, ok in checks:
            self.log(f"测试项：{name} —— {'通过' if ok else '失败'}")
        for i in range(1, 6):
            self.stage_index = i
            self.stage_var.set("【测试模拟】" + STAGES[i])
            self.log("模拟流程：" + STAGES[i])
            self.root.update_idletasks()
        passed = sum(1 for _, ok in checks if ok)
        self.log(f"测试结束：{passed}/{len(checks)}项通过。此结果仅验证本地程序，不代表真实售票成功。")
        messagebox.showinfo("测试完成", f"本地配置测试：{passed}/{len(checks)}项通过。\n流程模拟：排队记录 → 购票页 → 订单核对 → 付款等待 → 完成记录。\n\n注意：没有连接MAISEAT，也没有创建真实订单。")

    def reset_mode(self):
        self.test_mode = False
        self.stage_index = 0
        self.stage_var.set(STAGES[0])
        self.log("已退出测试模式，返回正式记录模式。")

    def export_report(self):
        rows = []
        with sqlite3.connect(DB_PATH) as con:
            rows = con.execute("SELECT created_at,mode,stage,note FROM logs ORDER BY id").fetchall()
        path = APP_DIR / "test_report.txt"
        with path.open("w", encoding="utf-8") as f:
            f.write("PARK SIWOO MAISEAT Assistant - Local Report\n")
            f.write(json.dumps(CONFIG, ensure_ascii=False, indent=2) + "\n\n")
            for row in rows:
                f.write(" | ".join(row) + "\n")
        messagebox.showinfo("报告已导出", f"报告位置：\n{path}")

def main():
    root = tk.Tk()
    Assistant(root)
    root.mainloop()

if __name__ == "__main__":
    main()
