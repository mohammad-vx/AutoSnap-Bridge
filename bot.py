# bot.py - نسخة مع LOG مفصل لكل زر وحدث — لمعرفة سبب عدم العمل
from main import check_available_snaps
import os
import json
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# 🎯 ضع هنا توكن البوت من @BotFather
TELEGRAM_BOT_TOKEN = "8167641963:AAGO7AJFzpedPuEp8EcY5l3jbLGA0EKGrCQ"
# 🎯 ضع هنا معرفك (USER ID) لتلقي الإشعارات — احصل عليه من @userinfobot
YOUR_TELEGRAM_ID = 1265605828  # ⚠️ استبدل هذا برقمك الحقيقي

# ✅ تفعيل التسجيل للتصحيح — مستوى DEBUG لمزيد من التفاصيل
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.DEBUG  # <-- جعلناه DEBUG لمزيد من التفاصيل
)
logger = logging.getLogger(__name__)

# -------------------------------
# أدوات JSON — قراءة وكتابة آمنة مع إصلاح تلقائي
# -------------------------------

def load_json_file(filename, default=None):
    """تحميل ملف JSON بأمان — إذا لم يوجد أو تالف، يرجع القيمة الافتراضية وينشئ ملف جديد"""
    if default is None:
        default = []
    if not os.path.exists(filename):
        save_json_file(filename, default)
        return default
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"❌ فشل قراءة {filename}: {e}. سيتم استبداله بملف فارغ.")
        save_json_file(filename, default)
        return default

def save_json_file(filename, data):
    """حفظ بيانات في ملف JSON"""
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        logger.info(f"✅ تم حفظ {filename}")
        return True
    except Exception as e:
        logger.error(f"❌ فشل حفظ {filename}: {e}")
        return False
# -------------------------------
# أدوات مساعدة: عرض القائمة الرئيسية
# -------------------------------

async def show_main_menu(update, is_callback=False):
    logger.info("🛠️ عرض القائمة الرئيسية...")
    
    keyboard = [
        [InlineKeyboardButton("➕ إضافة رابط", callback_data="add_url"),
         InlineKeyboardButton("🗑️ حذف رابط", callback_data="delete_url")],
        [InlineKeyboardButton("📋 عرض الروابط", callback_data="list_urls"),
         InlineKeyboardButton("🔍 فحص فوري", callback_data="start_check")],
        [InlineKeyboardButton("📊 فحص الروابط (بدون تنزيل)", callback_data="check_urls_only"),
         InlineKeyboardButton("📊 حالة النظام", callback_data="system_status")],
        [InlineKeyboardButton("📤 عرض المرفوعة", callback_data="uploaded_videos")],
    ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)  # ← الآن في المستوى الصحيح
    text = "👋 مرحباً! أنا بوتك للتحكم في نظام تنزيل ورفع السنابات.\nاختر من القائمة أدناه:"

    try:
        if is_callback:
            await update.callback_query.edit_message_text(text=text, reply_markup=reply_markup)
            logger.info("✅ تم عرض القائمة الرئيسية عبر callback.")
        else:
            await update.message.reply_text(text=text, reply_markup=reply_markup)
            logger.info("✅ تم عرض القائمة الرئيسية عبر رسالة جديدة.")
    except Exception as e:
        logger.error(f"❌ فشل عرض القائمة: {e}")
# -------------------------------
# أوامر البوت
# -------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استقبال أمر /start")
    await show_main_menu(update)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استقبال أمر /cancel")
    context.user_data.clear()
    await update.message.reply_text("✅ تم الإلغاء.")
    await show_main_menu(update)

# -------------------------------
# عرض قائمة الروابط
# -------------------------------

async def list_urls(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة list_urls")
    try:
        urls = load_json_file("saved_urls.json", [])
        if not urls:
            text = "📭 لا توجد روابط محفوظة."
        else:
            lines = []
            for i, url in enumerate(urls, 1):
                display = (url[:40] + '...') if len(url) > 40 else url
                lines.append(f"{i}. {display}")
            text = "📋 الروابط المحفوظة:\n\n" + "\n".join(lines)
        
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text=text, reply_markup=back_button())
        logger.info("✅ تم عرض قائمة الروابط بنجاح.")
    except Exception as e:
        logger.error(f"❌ فشل في list_urls: {e}")
        await update.callback_query.edit_message_text("❌ حدث خطأ أثناء عرض الروابط.")

# -------------------------------
# إضافة رابط
# -------------------------------

async def add_url_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة add_url_prompt")
    try:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "📩 أرسل لي رابط السناب الجديد لإضافته.\n"
            "أو اكتب /cancel للإلغاء."
        )
        context.user_data["awaiting_url_add"] = True
        logger.info("✅ تم تفعيل وضع انتظار إدخال رابط جديد.")
    except Exception as e:
        logger.error(f"❌ فشل في add_url_prompt: {e}")

async def handle_new_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استقبال رسالة نصية جديدة (ربما رابط)")
    if context.user_data.get("awaiting_url_add"):
        url = update.message.text.strip()
        logger.info(f"📩 الرابط المستلم: {url}")
        if not url.startswith(("http://", "https://")):
            await update.message.reply_text("❌ الرجاء إرسال رابط صحيح يبدأ بـ http:// أو https://")
            logger.warning("❌ الرابط لا يبدأ بـ http/https")
            return

        urls = load_json_file("saved_urls.json", [])
        if url in urls:
            await update.message.reply_text("⚠️ هذا الرابط موجود مسبقاً.")
            logger.info("⚠️ الرابط موجود مسبقاً")
        else:
            urls.append(url)
            if save_json_file("saved_urls.json", urls):
                await update.message.reply_text(f"✅ تمت إضافة الرابط:\n{url}")
                logger.info("✅ تم حفظ الرابط الجديد بنجاح.")
            else:
                await update.message.reply_text("❌ فشل في حفظ الرابط.")
                logger.error("❌ فشل في حفظ الرابط في الملف.")
        context.user_data["awaiting_url_add"] = False
        await show_main_menu(update.message)
    else:
        logger.info("📩 رسالة عادية — لا يوجد طلب إدخال نشط.")

# -------------------------------
# حذف رابط
# -------------------------------

async def delete_url_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة delete_url_prompt")
    try:
        urls = load_json_file("saved_urls.json", [])
        if not urls:
            await update.callback_query.answer()
            await update.callback_query.edit_message_text("📭 لا توجد روابط لحذفها.")
            logger.info("📭 لا توجد روابط للحذف.")
            return

        keyboard = []
        for i, url in enumerate(urls):
            display = (url[:30] + '...') if len(url) > 30 else url
            keyboard.append([InlineKeyboardButton(f"❌ {i+1}. {display}", callback_data=f"del_{i}")])
        keyboard.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])

        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "اختر الرابط الذي تريد حذفه:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        logger.info(f"✅ تم عرض {len(urls)} رابط للحذف.")
    except Exception as e:
        logger.error(f"❌ فشل في delete_url_prompt: {e}")

async def delete_url_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة delete_url_handler")
    try:
        query = update.callback_query
        await query.answer()
        data = query.data
        logger.info(f"🔘 تم الضغط على زر بـ callback_data: {data}")

        if data.startswith("del_"):
            index = int(data.split("_")[1])
            urls = load_json_file("saved_urls.json", [])
            if 0 <= index < len(urls):
                removed = urls.pop(index)
                if save_json_file("saved_urls.json", urls):
                    await query.edit_message_text(f"✅ تم حذف الرابط:\n{removed}")
                    logger.info(f"✅ تم حذف الرابط: {removed}")
                else:
                    await query.edit_message_text("❌ فشل في حفظ التغييرات.")
                    logger.error("❌ فشل في حفظ التغييرات بعد الحذف.")
            else:
                await query.edit_message_text("❌ خطأ: الرابط غير موجود.")
                logger.error(f"❌ محاولة حذف رابط بمؤشر غير صالح: {index}")
        elif data == "back":
            await show_main_menu(update, is_callback=True)
            logger.info("✅ العودة إلى القائمة الرئيسية من حذف الرابط.")
        else:
            logger.warning(f"⚠️ callback_data غير معروف: {data}")
    except Exception as e:
        logger.error(f"❌ فشل في delete_url_handler: {e}")
        await update.callback_query.edit_message_text("❌ حدث خطأ أثناء الحذف.")

# -------------------------------
# بدء فحص فوري
# -------------------------------

async def start_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة start_check")
    try:
        with open("trigger.txt", "w", encoding="utf-8") as f:
            f.write("")
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("✅ تم إنشاء ملف trigger.txt — سيبدأ الفحص قريباً!")
        logger.info("✅ تم إنشاء trigger.txt بنجاح.")
    except Exception as e:
        await update.callback_query.edit_message_text(f"❌ فشل إنشاء الملف: {str(e)}")
        logger.error(f"❌ فشل إنشاء trigger.txt: {e}")

# -------------------------------
# عرض حالة النظام
# -------------------------------
# -------------------------------
# فحص الروابط فقط — بدون تنزيل
# -------------------------------

import requests
import re
import json

def check_available_snaps_only(url):
    """فحص عدد السنابات المتاحة — بدون تنزيل (نسخة مبسطة)"""
    HEADERS_PAGE = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
        "Accept": "text/html"
    }

    try:
        res = requests.get(url, headers=HEADERS_PAGE, allow_redirects=True, timeout=10)
        html = res.text

        matches = re.findall(r'<script id="__NEXT_DATA__" type="application/json">(.+?)</script>', html)
        if not matches:
            return {"error": f"❌ No JSON data found for {url}."}

        data = json.loads(matches[0])
        pageProps = data.get("props", {}).get("pageProps", {})

        # استخراج snapList
        snapList = None
        if "highlight" in pageProps and "snapList" in pageProps["highlight"]:
            snapList = pageProps["highlight"]["snapList"]
        elif "story" in pageProps and isinstance(pageProps["story"], dict) and "snapList" in pageProps["story"]:
            snapList = pageProps["story"]["snapList"]
        else:
            for key in ["snapList"]:
                if key in pageProps and isinstance(pageProps[key], list):
                    snapList = pageProps[key]
                    break

        if not snapList:
            return {"error": f"❌ No snapList found for {url}."}

        total_snaps = len(snapList)
        last_snaps = load_json_file("last_snap.json", {})
        last_timestamp = last_snaps.get(url, 0)

        downloaded_snaps_list = [snap for snap in snapList if int(snap.get("timestampInSec", {}).get("value", 0)) <= last_timestamp]
        new_snaps_list = [snap for snap in snapList if int(snap.get("timestampInSec", {}).get("value", 0)) > last_timestamp]

        jpg_count = len([snap for snap in new_snaps_list if snap.get("snapMediaType", 2) == 2])
        mp4_count = len([snap for snap in new_snaps_list if snap.get("snapMediaType", 2) == 1])

        return {
            "url": url,
            "total": total_snaps,
            "downloaded": len(downloaded_snaps_list),
            "new": len(new_snaps_list),
            "jpg": jpg_count,
            "mp4": mp4_count
        }

    except Exception as e:
        return {"error": f"⚠️ Error checking {url}: {str(e)}"}


async def check_urls_only(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """فحص جميع الروابط المحفوظة باستخدام دالة main.py — بدون تنزيل"""
    await update.callback_query.answer()
    await update.callback_query.edit_message_text("🔍 جاري فحص الروابط...")

    urls = load_json_file("saved_urls.json", [])
    if not urls:
        await update.callback_query.edit_message_text("📭 لا توجد روابط للتحقق منها.")
        return

    full_report = "📋 *نتيجة فحص الروابط (بدون تنزيل)*\n" + "="*40 + "\n\n"

    for url in urls:
        try:
            result = check_available_snaps(url)  # ← نستخدم الدالة الأصلية من main.py
            if result is None:
                full_report += f"❌ {url}\n   لم يتم العثور على بيانات.\n\n"
            else:
                full_report += (
                    f"✅ {url}\n"
                    f"   - الإجمالي: {result['total']}\n"
                    f"   - المُنزّل: {result['downloaded']}\n"
                    f"   - الجديد: {result['new']}\n"
                    f"   - JPG: {result['jpg']}, MP4: {result['mp4']}\n\n"
                )
        except Exception as e:
            full_report += f"⚠️ {url}\n   خطأ: {str(e)}\n\n"

    if len(full_report) > 4000:
        full_report = full_report[:4000] + "\n\n... (النتيجة مقطوعة)"

    await update.callback_query.edit_message_text(text=full_report)


async def system_status(update: Update, context: ContextTypes.DEFAULT_TYPE):


    logger.info("🛠️ استدعاء دالة system_status")
    try:
        urls = load_json_file("saved_urls.json", [])
        downloads = load_json_file("download_results.json", [])
        uploads = load_json_file("uploaded_videos.json", [])
        checks = load_json_file("snap_check_results.json", [])

        last_download = downloads[-1] if downloads else None
        last_upload = uploads[-1] if uploads else None
        total_new_snaps = sum(c.get("new", 0) for c in checks) if checks else 0

        text = (
            f"📊 حالة النظام\n"
            f"==================\n"
            f"🔗 الروابط المحفوظة: {len(urls)}\n"
            f"📥 آخر تنزيل: {last_download['download_time'] if last_download else 'لا يوجد'}\n"
            f"📤 آخر رفع: {last_upload['upload_time'] if last_upload else 'لا يوجد'}\n"
            f"🆕 إجمالي السنابات الجديدة المكتشفة: {total_new_snaps}\n"
        )

        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text=text, reply_markup=back_button())
        logger.info("✅ تم عرض حالة النظام بنجاح.")
    except Exception as e:
        logger.error(f"❌ فشل في system_status: {e}")
        await update.callback_query.edit_message_text("❌ حدث خطأ أثناء عرض حالة النظام.")

# -------------------------------
# عرض الفيديوهات المرفوعة
# -------------------------------

async def show_uploaded_videos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ استدعاء دالة show_uploaded_videos")
    try:
        uploads = load_json_file("uploaded_videos.json", [])
        if not uploads:
            text = "📭 لا توجد فيديوهات مرفوعة بعد."
        else:
            lines = []
            for u in uploads[-5:]:
                status = "✅ ناجح" if u.get("status") == "success" else "❌ فشل"
                url = u.get("youtube_url", "غير متوفر")
                time_str = u.get("upload_time", "غير معروف")
                lines.append(f"{status}\nالملف: {u['file_name']}\nالرابط: {url}\nالوقت: {time_str}\n---")
            text = "📤 الفيديوهات المرفوعة (آخر 5):\n\n" + "\n".join(lines)

        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text=text, reply_markup=back_button())
        logger.info("✅ تم عرض الفيديوهات المرفوعة بنجاح.")
    except Exception as e:
        logger.error(f"❌ فشل في show_uploaded_videos: {e}")
        await update.callback_query.edit_message_text("❌ حدث خطأ أثناء عرض الفيديوهات.")

# -------------------------------
# زر الرجوع
# -------------------------------

def back_button():
    logger.debug("🛠️ إنشاء زر الرجوع...")
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الرجوع للقائمة", callback_data="back")]])

# -------------------------------
# معالج الأزرار (الأهم!)
# -------------------------------

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.info("🛠️ ============ بدء معالجة ضغطة زر ============")
    try:
        query = update.callback_query
        if not query:
            logger.error("❌ لا يوجد callback_query!")
            return

        data = query.data
        logger.info(f"🔘 تم استقبال callback_data: '{data}'")

        handlers = {
            "back": lambda u, c: show_main_menu(u, is_callback=True),
            "list_urls": list_urls,
            "add_url": add_url_prompt,
            "delete_url": delete_url_prompt,
            "start_check": start_check,
            "check_urls_only": check_urls_only,
            "system_status": system_status,
            "uploaded_videos": show_uploaded_videos,
        }

        if data in handlers:
            logger.info(f"✅ تم العثور على معالج للـ '{data}' — سيتم تنفيذه الآن.")
            await handlers[data](update, context)
        elif data.startswith("del_"):
            logger.info(f"✅ الزر يبدأ بـ 'del_' — سيتم معالجته كحذف رابط.")
            await delete_url_handler(update, context)
        else:
            logger.warning(f"⚠️ لا يوجد معالج للـ callback_data: '{data}'")
            await query.answer("⚠️ أمر غير معروف.")
            await show_main_menu(update, is_callback=True)

        logger.info("✅ ============ انتهاء معالجة ضغطة الزر ============")

    except Exception as e:
        logger.error(f"❌ فشل عام في button_handler: {e}")
        try:
            await update.callback_query.answer("❌ حدث خطأ داخلي.")
        except:
            pass

# -------------------------------
# إرسال إشعارات تلقائية (نص عادي فقط)
# -------------------------------

async def send_notification(context: ContextTypes.DEFAULT_TYPE, text: str):
    """إرسال إشعار نصي عادي (بدون تنسيق) للمستخدم المحدد"""
    try:
        await context.bot.send_message(chat_id=YOUR_TELEGRAM_ID, text=text)
        logger.info("✅ تم إرسال إشعار")
    except Exception as e:
        logger.error(f"❌ فشل إرسال إشعار: {e}")

# -------------------------------
# مراقبة ملفات JSON للإشعارات التلقائية
# -------------------------------

last_download_time = None
last_upload_time = None

async def monitor_files(context: ContextTypes.DEFAULT_TYPE):
    """مراقبة ملفات JSON لإرسال إشعارات عند التحديث"""
    global last_download_time, last_upload_time

    logger.debug("🛠️ مراقبة الملفات للإشعارات...")

    # مراقبة download_results.json
    downloads = load_json_file("download_results.json", [])
    if downloads:
        latest = downloads[-1]
        if last_download_time != latest.get("download_time"):
            last_download_time = latest.get("download_time")
            text = (
                f"📥 تم تنزيل فيديو جديد!\n"
                f"👤 المستخدم: {latest.get('username', 'غير معروف')}\n"
                f"📁 الملف: {latest.get('output_file', 'غير معروف')}\n"
                f"⏱️ المدة: {latest.get('duration_seconds', 0)} ثانية\n"
                f"📅 الوقت: {last_download_time}"
            )
            await send_notification(context, text)

    # مراقبة uploaded_videos.json
    uploads = load_json_file("uploaded_videos.json", [])
    if uploads:
        latest = uploads[-1]
        if last_upload_time != latest.get("upload_time"):
            last_upload_time = latest.get("upload_time")
            if latest.get("status") == "success":
                text = (
                    f"📤 تم رفع فيديو جديد على يوتيوب!\n"
                    f"🎬 العنوان: {latest.get('title', 'بدون عنوان')}\n"
                    f"🔗 الرابط: {latest.get('youtube_url', 'غير متوفر')}\n"
                    f"🕒 الوقت: {last_upload_time}"
                )
                await send_notification(context, text)

# -------------------------------
# الدالة الرئيسية
# -------------------------------

def main():
    logger.info("🚀 بدء تشغيل البوت...")
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # تسجيل المعالجات
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_new_url))
    application.add_handler(CallbackQueryHandler(button_handler))

    # مراقبة الملفات كل 30 ثانية
    application.job_queue.run_repeating(monitor_files, interval=30, first=10)

    logger.info("✅ البوت جاهز للعمل — بدء polling...")
    # 👇👇👇 التعديل هنا 👇👇👇
    application.run_polling(allowed_updates=["message", "callback_query"])
if __name__ == "__main__":
    main()