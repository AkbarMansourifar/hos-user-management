# HOS - سیستم مدیریت کاربران سازمانی

## 📌 توضیحات پروژه
سیستم مدیریت کاربران سازمانی با قابلیت تعیین مجموعه، زیرمجموعه، نقش و سیستم سهمیه (Quota) برای اینستاگرام و تلگرام.

## 🛠 تکنولوژی‌ها
- Python 3.11
- Django 4.2.7
- Django REST Framework 3.14.0
- Simple JWT
- PostgreSQL

## 📊 ویژگی‌ها
- ثبت‌نام و احراز هویت با JWT
- تایید کاربر توسط ادمین
- مدیریت مجموعه، زیرمجموعه و نقش
- سیستم سهمیه برای اینستاگرام و تلگرام
- 32+ API RESTful

## 🚀 نصب و اجرا

```bash
# clone پروژه
git clone <your-repo-url>
cd hos

# ایجاد محیط مجازی
python -m venv venv
source venv/bin/activate  # برای لینوکس/مک

# نصب پکیج‌ها
pip install -r requirements.txt

# تنظیمات PostgreSQL
# ابتدا دیتابیس و کاربر را در PostgreSQL ایجاد کنید

# اعمال migration‌ها
python manage.py migrate

# اجرای سرور
python manage.py runserver
