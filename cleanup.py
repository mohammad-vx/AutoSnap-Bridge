# cleanup.py
# نظّف الملفات والمجلدات المؤقتة كل 6 ساعات

import os
import json
import time
import shutil
from datetime import datetime

def load_uploaded_videos():
    """تحميل قائمة الفيديوهات التي رُفعت بنجاح"""
    if os.path.exists("uploaded_videos.json"):
        try:
            with open("uploaded_videos.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def clean_uploaded_videos():
    """حذف الفيديوهات من output/ التي رُفعت بنجاح"""
    uploaded = load_uploaded_videos()
    success_files = {v["file_name"] for v in uploaded if v.get("status") == "success"}

    output_folder = "output"
    if not os.path.exists(output_folder):
        print("📁 مجلد output غير موجود.")
        return 0

    deleted = 0
    for file_name in os.listdir(output_folder):
        if file_name in success_files and file_name.lower().endswith(".mp4"):
            file_path = os.path.join(output_folder, file_name)
            try:
                os.remove(file_path)
                print(f"🗑️ تم حذف: {file_name}")
                deleted += 1
            except Exception as e:
                print(f"❌ فشل حذف {file_name}: {e}")

    print(f"✅ تم حذف {deleted} فيديو من مجلد output.")
    return deleted

def clean_temp_folders():
    """حذف المجلدات المؤقتة"""
    temp_folders = ["temp_videos"]  # أضف أي مجلدات مؤقتة أخرى هنا

    for folder in temp_folders:
        if os.path.exists(folder):
            try:
                shutil.rmtree(folder)
                print(f"🗑️ تم حذف المجلد المؤقت: {folder}")
            except Exception as e:
                print(f"❌ فشل حذف {folder}: {e}")

def clean_trigger_files():
    """حذف ملفات trigger بعد الاستخدام"""
    trigger_files = ["trigger.txt", "check_all_trigger.txt", "restart_trigger.txt"]

    for file in trigger_files:
        if os.path.exists(file):
            try:
                os.remove(file)
                print(f"🗑️ تم حذف ملف: {file}")
            except Exception as e:
                print(f"❌ فشل حذف {file}: {e}")

def main():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 🧹 بدء عملية التنظيف...")
    print("="*50)

    # 1. حذف الفيديوهات المرفوعة
    clean_uploaded_videos()

    # 2. حذف المجلدات المؤقتة
    clean_temp_folders()

    # 3. حذف ملفات trigger
    clean_trigger_files()

    print("="*50)
    print("✅ اكتملت عملية التنظيف.")

    # انتظر 6 ساعات ثم كرر
    print("⏳ الانتظار 6 ساعات قبل التنظيف التالي...")
    time.sleep(6 * 60 * 60)  # 6 ساعات

if __name__ == "__main__":
    while True:
        main()