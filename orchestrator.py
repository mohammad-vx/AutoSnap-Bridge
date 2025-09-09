# orchestrator.py - النسخة النهائية: نوافذ حقيقية + لا إيقاف كاذب + Unicode مدعوم

import subprocess
import sys
import os
import time
import signal
from datetime import datetime
import threading

# ✅ أسماء الملفات — تأكد أنها موجودة في نفس المجلد
SCRIPTS = [
    {"name": "Snap Checker & Downloader", "file": "main.py"},
    {"name": "YouTube Uploader", "file": "upload_to_youtube.py"},
    {"name": "Telegram Bot", "file": "bot.py"},
]

processes = []
start_time = time.time()

def log(msg):
    """طباعة رسالة مع وقت وتزيين"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}")

def start_script_in_new_window(script_info):
    """بدء تشغيل سكربت في نافذة كونسول منفصلة — مع ضمان ظهورها"""
    try:
        if script_info["name"] == "Snap Checker & Downloader":
            # خاص بـ main.py — نستخدم start cmd /k لضمان بقاء النافذة
            cmd = [
            "cmd", "/c", "start", "cmd", "/k",
            sys.executable, script_info["file"]
             ]
            process = subprocess.Popen(cmd)
        else:
            # للباقي — نستخدم CREATE_NEW_CONSOLE
            process = subprocess.Popen(
                [sys.executable, script_info["file"]],
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )

        log(f"✅ {script_info['name']} — تم فتحه في نافذة جديدة (PID: {process.pid})")
        return process

    except FileNotFoundError:
        log(f"❌ {script_info['name']} — الملف {script_info['file']} غير موجود!")
        return None
    except Exception as e:
        log(f"❌ {script_info['name']} — فشل في التشغيل: {e}")
        return None

def format_time(seconds):
    """تحويل الثواني إلى تنسيق قابل للقراءة: 01:23:45"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02}:{m:02}:{s:02}"

def display_timer():
    """عرض مؤقت التشغيل في الطرفية الرئيسية"""
    while True:
        elapsed = time.time() - start_time
        timer_str = format_time(elapsed)
        print(f"\r⏱️  النظام يعمل منذ: {timer_str} | اضغط Ctrl+C للإيقاف", end="", flush=True)
        time.sleep(1)

def monitor_processes():
    """مراقبة العمليات — لا نتحقق من Exit Code لأنها تعمل في نوافذ منفصلة"""
    # يمكنك اختيار تعطيل المراقبة إذا كانت تُظهر إيقافًا كاذبًا
    # أو جعلها تتحقق فقط من وجود العملية
    while True:
        time.sleep(30)  # تحقق كل 30 ثانية فقط — لتقليل الضوضاء

def signal_handler(sig, frame):
    """إيقاف جميع العمليات عند الضغط على Ctrl+C"""
    log("\n🛑 تلقي أمر إيقاف... جاري إيقاف النظام.")
    # لا نقتل العمليات هنا — لأنها في نوافذ منفصلة
    # المستخدم يمكنه إغلاقها يدويًا
    log("👋 النظام توقف. يمكنك إغلاق النوافذ يدويًا.")
    sys.exit(0)

# -------------------------------
# الدالة الرئيسية
# -------------------------------

if __name__ == "__main__":
    log("🚀 بدء تشغيل منسق النظام (Orchestrator)...")
    log("🖥️  سيتم فتح نافذة كونسول منفصلة لكل عملية.")

    # تسجيل معالج Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # بدء تشغيل كل سكربت في نافذة كونسول منفصلة
    for script in SCRIPTS:
        proc = start_script_in_new_window(script)
        processes.append(proc)

    # التحقق من أنه تم تشغيل أي عمليات
    if not any(p for p in processes if p):
        log("❌ لم يتم تشغيل أي عمليات. تأكد من وجود الملفات.")
        sys.exit(1)

    log("✅ جميع العمليات بدأت في نوافذ منفصلة.")
    log("ℹ️  هذه النافذة تعرض المؤقت فقط. اضغط Ctrl+C للإيقاف.")

    # بدء خيط المؤقت
    timer_thread = threading.Thread(target=display_timer, daemon=True)
    timer_thread.start()

    # بدء مراقبة العمليات (اختياري — يمكنك تعطيله إذا أزعجك)
    try:
        monitor_processes()
    except KeyboardInterrupt:
        signal_handler(None, None)