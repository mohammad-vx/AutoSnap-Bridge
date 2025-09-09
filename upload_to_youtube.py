# upload_to_youtube.py - نسخة محسنة: يفحص دورياً + يسجل النجاح فقط بعد اكتمال الرفع

import os
import json
import time
from datetime import datetime
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from tqdm import tqdm

# الصلاحيات المطلوبة للرفع
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

# -------------------------------
# 1. إدارة بيانات الرفع (JSON)
# -------------------------------

def load_uploaded_videos():
    """تحميل قائمة الفيديوهات التي تم رفعها مسبقًا من uploaded_videos.json"""
    if os.path.exists("uploaded_videos.json"):
        try:
            with open("uploaded_videos.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            print("⚠️  ملف uploaded_videos.json تالف. سيتم إنشاء جديد.")
            return []
    return []

def save_uploaded_video(video_info):
    """حفظ معلومات فيديو بعد محاولة الرفع (ناجح أو فاشل)"""
    videos = load_uploaded_videos()
    videos.append(video_info)
    with open("uploaded_videos.json", "w", encoding="utf-8") as f:
        json.dump(videos, f, indent=4, ensure_ascii=False, default=str)
    print(f"💾 تم حفظ حالة الرفع لـ {video_info['file_name']} في uploaded_videos.json")

# -------------------------------
# 2. الحصول على بيانات الاعتماد (OAuth2)
# -------------------------------

def get_credentials():
    """الحصول على بيانات اعتماد جوجل — ينشئ token.json تلقائيًا"""
    creds = None
    if os.path.exists("token.json"):
        try:
            creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        except Exception:
            print("⚠️  ملف token.json غير صالح. سيتم إنشاء جديد.")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                print("♻️  تم تجديد رمز الوصول.")
            except Exception:
                print("❌ فشل تجديد الرمز. سيتم المصادقة من جديد.")
                creds = None

        if not creds:
            if not os.path.exists("client_secret.json"):
                raise FileNotFoundError("❌ لم يتم العثور على ملف client_secret.json. يرجى إضافته أولاً.")
            flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
            creds = flow.run_local_server(port=0)
            print("✅ تم المصادقة بنجاح.")

        # حفظ الرمز الجديد
        with open("token.json", "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())
        print("🔐 تم حفظ رمز الوصول في token.json")

    return creds

# -------------------------------
# 3. استخراج الفيديوهات غير المرفوعة
# -------------------------------

def get_pending_videos(output_folder="output"):
    """إرجاع قائمة بمسارات الفيديوهات في output/ التي لم تُرفع بعد بنجاح"""
    uploaded = load_uploaded_videos()
    # فقط الفيديوهات التي رُفعت بنجاح لا نعيد رفعها
    uploaded_files = {v["file_name"] for v in uploaded if v.get("status") == "success"}

    pending = []
    if not os.path.exists(output_folder):
        print(f"📁 مجلد {output_folder} غير موجود. سيتم إنشاؤه.")
        os.makedirs(output_folder, exist_ok=True)
        return pending

    for file_name in os.listdir(output_folder):
        if file_name.lower().endswith(".mp4") and file_name not in uploaded_files:
            pending.append(os.path.join(output_folder, file_name))

    return pending

# -------------------------------
# 4. توليد عنوان ووصف تلقائي من اسم الملف
# -------------------------------

def generate_video_title_and_description(file_name):
    """
    استخراج اسم المستخدم والتاريخ من اسم الملف لتوليد عنوان ووصف.
    مثال: output_user1_2025-04-05.mp4
    """
    base = os.path.splitext(file_name)[0]  # إزالة .mp4
    parts = base.split("_")
    username = "غير معروف"
    date_str = "غير مؤرخ"

    try:
        if len(parts) >= 3:
            username = parts[1]
            date_str = "_".join(parts[2:])  # دمج بقية الأجزاء كتاريخ
    except Exception:
        pass

    title = f"سنابات {username} بتاريخ {date_str.replace('_', '-')}"
    description = f"""سنابات تيما عمر
                    سناب مشاهير 
                    سناب شات 
                    تيما عمر 
                    وليد عمر 
                    عمر الذيب 
                    عائلة الذيب
                    ضحك
                    ورد الطيراوي
                    سناب {username}
                    سنابات ورد"""

    return title, description

# -------------------------------
# 5. رفع فيديو واحد مع تتبع التقدم والتسجيل — بعد اكتمال الرفع فقط!
# -------------------------------

def upload_video_with_tracking(file_path):
    """رفع فيديو واحد إلى يوتيوب + تسجيل النتيجة في uploaded_videos.json — فقط بعد اكتمال الرفع"""
    file_name = os.path.basename(file_path)
    title, description = generate_video_title_and_description(file_name)

    print(f"\n🎬 بدء رفع: {file_name}")
    print(f"📌 العنوان المقترح: {title}")

    try:
        creds = get_credentials()
        youtube = build("youtube", "v3", credentials=creds)

        # تحضير رفع الملف
        media = MediaFileUpload(file_path, chunksize=1024*1024*5, resumable=True)  # 5MB chunks
        total_size = os.path.getsize(file_path)

        request_body = {
            "snippet": {
                "title": title,
                "description": description,
                "tags": ["سنابات", "تلقائي", "Python", "تجميع"],
                "categoryId": "22"  # People & Blogs
            },
            "status": {
                "privacyStatus": "unlisted",  # يمكنك تغييرها لـ "public" أو "unlisted"
                "selfDeclaredMadeForKids": False
            }
        }

        request = youtube.videos().insert(
            part="snippet,status",
            body=request_body,
            media_body=media
        )

        # شريط تقدم
        progress_bar = tqdm(total=total_size, unit="B", unit_scale=True, desc=f"⬆️ {file_name[:20]}...")

        response = None
        while response is None:
            try:
                status, response = request.next_chunk()
                if status:
                    progress_bar.update(status.resumable_progress - progress_bar.n)
            except Exception as e:
                progress_bar.close()
                print(f"⚠️  حدث خطأ أثناء الرفع: {e}")
                print("⏳ جاري محاولة استكمال الرفع...")
                progress_bar = tqdm(total=total_size, unit="B", unit_scale=True, desc=f"⬆️ {file_name[:20]}...")
                continue  # يحاول استكمال الرفع تلقائيًا

        progress_bar.close()

        # ✅ التحقق من أن الرفع اكتمل بنجاح وحصلنا على ID
        if response and "id" in response:
            video_id = response["id"]
            youtube_url = f"https://youtu.be/{video_id}"
            print(f"✅ نجاح! رابط الفيديو: {youtube_url}")

            # 🚨 نسجله كـ "ناجح" فقط هنا — بعد التأكد من وجود ID
            save_uploaded_video({
                "file_name": file_name,
                "youtube_url": youtube_url,
                "upload_time": datetime.now(),
                "status": "success",
                "title": title
            })
            return True
        else:
            raise Exception("لم يتم استلام معرف الفيديو بعد الرفع.")

    except Exception as e:
        print(f"❌ فشل نهائي في رفع {file_name}: {str(e)}")

        # 🚨 نسجله كـ "فشل" فقط إذا فشل الرفع
        save_uploaded_video({
            "file_name": file_name,
            "youtube_url": "",
            "upload_time": datetime.now(),
            "status": "failed",
            "error": str(e),
            "title": title
        })
        return False

# -------------------------------
# 6. الدالة الرئيسية — تفحص دورياً كل 5 دقائق
# -------------------------------

def main():
    print("🚀 بدء عملية رفع الفيديوهات إلى يوتيوب...")
    print("=" * 50)

    CHECK_INTERVAL = 600  # 5 دقائق — يمكنك تغييرها

    while True:
        pending_videos = get_pending_videos("output")

        if not pending_videos:
            print("✅ لا توجد فيديوهات جديدة في مجلد 'output' للرفع.")
        else:
            print(f"📤 وُجد {len(pending_videos)} فيديو جديد:")
            for i, video in enumerate(pending_videos, 1):
                print(f"  {i}. {os.path.basename(video)}")

            print("\n" + "=" * 50)

            success_count = 0
            fail_count = 0

            for video_path in pending_videos:
                if upload_video_with_tracking(video_path):
                    success_count += 1
                else:
                    fail_count += 1
                print("-" * 50)  # فاصل بين الفيديوهات

            print(f"\n🎉 اكتملت عملية الرفع:")
            print(f"   ✅ ناجحة: {success_count}")
            print(f"   ❌ فاشلة: {fail_count}")
            print(f"   📁 المجلد: output/")
            print(f"   📄 السجل: uploaded_videos.json")

        print(f"\n⏳ الانتظار {CHECK_INTERVAL//60} دقائق قبل الفحص التالي...")
        time.sleep(CHECK_INTERVAL)  # انتظر 5 دقائق ثم كرر

if __name__ == "__main__":
    main()