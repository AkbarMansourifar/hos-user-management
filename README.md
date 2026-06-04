v1.0.2 - HOS Project API Documentation

================================================================================
                           پروژه HOS
            سیستم مدیریت کاربران سازمانی با سهمیه‌بندی سرویس‌ها
================================================================================

📌 معرفی پروژه
================================================================================

HOS یک سیستم مدیریت دسترسی سازمانی است که برای شرکت‌ها و سازمان‌هایی طراحی شده 
که نیاز به مدیریت کاربران، سطوح دسترسی و سهمیه‌بندی سرویس‌های اینستاگرام و تلگرام دارند.

🎯 ویژگی‌های اصلی پروژه
================================================================================

✅ مدیریت کاربران با ساختار سلسله‌مراتبی (مجموعه → زیرمجموعه → نقش)
✅ ثبت‌نام کاربر و تایید توسط ادمین
✅ احراز هویت با JWT و توکن
✅ سهمیه‌بندی سرویس‌ها (اینستاگرام و تلگرام)
✅ تغییر رمز عبور توسط کاربر (با رمز قبلی)
✅ تغییر رمز عبور توسط ادمین (بدون نیاز به رمز قبلی)
✅ مدیریت کامل مجموعه‌ها، زیرمجموعه‌ها و نقش‌ها
✅ ساختار سلسله‌مراتبی در APIها
✅ استفاده از کدهای عددی به جای کدهای کلمه‌ای
✅ مصرف خودکار سهمیه (بدون نیاز به فراخوانی جداگانه)

🛠 تکنولوژی‌های استفاده شده
================================================================================

Django 5.2.14          - فریمورک اصلی
Django REST Framework   - ساخت API
Simple JWT              - احراز هویت با توکن
PostgreSQL              - دیتابیس
Python 3.11             - زبان برنامه‌نویسی

================================================================================
                           نصب و راه‌اندازی
================================================================================

1. کلون کردن پروژه:
--------------------------------------------------------------------------------
git clone https://github.com/AkbarMansourifar/hos-user-management.git
cd hos-user-management

2. ساخت محیط مجازی:
--------------------------------------------------------------------------------
python -m venv venv
source venv/bin/activate  # در لینوکس/مک
venv\Scripts\activate     # در ویندوز

3. نصب وابستگی‌ها:
--------------------------------------------------------------------------------
pip install -r requirements.txt

4. تنظیم دیتابیس PostgreSQL:
--------------------------------------------------------------------------------
sudo -u postgres psql
CREATE DATABASE hos_db OWNER hos_user;
GRANT ALL PRIVILEGES ON DATABASE hos_db TO hos_user;
\q

5. اعمال migrations:
--------------------------------------------------------------------------------
python manage.py makemigrations
python manage.py migrate

6. ساخت ادمین:
--------------------------------------------------------------------------------
python manage.py createsuperuser

7. اجرای سرور:
--------------------------------------------------------------------------------
python manage.py runserver

سرور روی آدرس http://localhost:8000 اجرا می‌شود.

================================================================================
                           احراز هویت (Authentication)
================================================================================

تمام APIهای پروژه (به جز ثبت‌نام و ورود) نیاز به توکن JWT دارند.

نحوه ارسال توکن در هدر درخواست:
--------------------------------------------------------------------------------
Authorization: Bearer <your_access_token>

کدهای وضعیت (Status Codes):
--------------------------------------------------------------------------------
200 OK          - درخواست با موفقیت انجام شد
201 Created     - منبع با موفقیت ایجاد شد
400 Bad Request - داده‌های ارسالی نامعتبر است
401 Unauthorized - توکن معتبر نیست یا ارسال نشده
403 Forbidden   - دسترسی ندارید (ادمین نیستید یا تایید نشدید)
404 Not Found   - منبع مورد نظر یافت نشد

================================================================================
                           ساختار داده‌ها (Data Models)
================================================================================

ساختار سلسله‌مراتبی:
--------------------------------------------------------------------------------
مجموعه (Collection)
    └── زیرمجموعه (SubCollection)
           └── نقش (Role)
                  └── کاربر (User)
                         └── مصرف سهمیه (UserQuotaUsage)

کدها (Codes):
--------------------------------------------------------------------------------
کد مجموعه، زیرمجموعه و نقش از نوع عددی (IntegerField) هستند:
- مجموعه: 1001, 1002, ...
- زیرمجموعه: 2001, 2002, ...
- نقش: 3001, 3002, ...

این کدها توسط ادمین هنگام ایجاد وارد می‌شوند.

================================================================================
                           لیست کامل APIها
================================================================================

🔓 APIهای عمومی (بدون نیاز به توکن)
--------------------------------------------------------------------------------

1. ثبت‌نام کاربر جدید
   متد: POST
   آدرس: /api/register/
   Body:
   {
       "username": "rezamohammadi",
       "phone": "09123456789",
       "email": "reza@example.com",
       "password": "Reza@123456"
   }
   
   Response (201):
   {
       "message": "درخواست ثبت‌نام شما با موفقیت ثبت شد. پس از تایید ادمین می‌توانید وارد شوید.",
       "user": {
           "username": "rezamohammadi",
           "phone": "09123456789",
           "email": "reza@example.com"
       }
   }

2. ورود به سیستم (دریافت توکن + دسترسی‌ها)
   متد: POST
   آدرس: /api/login/
   Body:
   {
       "username": "rezamohammadi",
       "password": "Reza@123456"
   }
   
   Response (200):
   {
       "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
       "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
       "user": {
           "id": 2,
           "username": "rezamohammadi",
           "phone": "09123456789",
           "email": "reza@example.com",
           "collection_code": 1001,
           "collection_name": "فنی و مهندسی",
           "sub_collection_code": 2001,
           "sub_collection_name": "توسعه نرم‌افزار",
           "role_code": 3001,
           "role_name": "توسعه‌دهنده ارشد",
           "role_level": 1,
           "quotas": [...]
       }
   }

================================================================================

👤 APIهای کاربر عادی (نیاز به توکن)
--------------------------------------------------------------------------------

3. مشاهده پروفایل خود
   متد: GET
   آدرس: /api/users/me/
   Headers: Authorization: Bearer <token>

4. ویرایش پروفایل خود
   متد: PUT
   آدرس: /api/users/me/
   Headers: Authorization: Bearer <token>
   Body:
   {
       "email": "reza.new@example.com"
   }
   
   فیلدهای قابل ویرایش: email, first_name, last_name, phone

5. تغییر رمز عبور (با رمز قبلی)
   متد: POST
   آدرس: /api/change-password/
   Headers: Authorization: Bearer <token>
   Body:
   {
       "old_password": "Reza@123456",
       "new_password": "RezaNew@789",
       "confirm_password": "RezaNew@789"
   }

6. مشاهده سهمیه‌های خود
   متد: GET
   آدرس: /api/my-quotas/
   Headers: Authorization: Bearer <token>

================================================================================

👑 APIهای ادمین (نیاز به توکن + is_staff=True)
--------------------------------------------------------------------------------

مدیریت کاربران:
--------------------------------------------------------------------------------

7. لیست همه کاربران
   متد: GET
   آدرس: /api/admin/users/
   Headers: Authorization: Bearer <admin_token>

8. لیست کاربران در انتظار تایید
   متد: GET
   آدرس: /api/admin/users/pending/
   Headers: Authorization: Bearer <admin_token>

9. تایید کاربر با تعیین نقش
   متد: POST
   آدرس: /api/admin/users/approve-with-role/
   Headers: Authorization: Bearer <admin_token>
   Body:
   {
       "user_id": 2,
       "collection_code": 1001,
       "sub_collection_id": 2001,
       "role_id": 3001,
       "is_approved": true
   }

10. رد درخواست کاربر
    متد: POST
    آدرس: /api/admin/users/reject/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "user_id": 2,
        "reason": "مدارک ناقص است"
    }

11. تغییر رمز عبور توسط ادمین (بدون رمز قبلی)
    متد: POST
    آدرس: /api/admin/users/change-password/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "user_id": 2,
        "new_password": "AdminReset@123",
        "confirm_password": "AdminReset@123"
    }

12. مشاهده نقش یک کاربر
    متد: GET
    آدرس: /api/admin/users/role/?user_id=2
    Headers: Authorization: Bearer <admin_token>

13. تغییر نقش کاربر
    متد: POST
    آدرس: /api/admin/users/assign-role/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "user_id": 2,
        "collection_code": 1001,
        "sub_collection_id": 2001,
        "role_id": 3001
    }

14. بازنشانی مصرف سهمیه کاربر
    متد: POST
    آدرس: /api/admin/users/reset-quota/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "user_id": 2,
        "service": "instagram",
        "action": "read_comments"
    }

================================================================================

مدیریت مجموعه‌ها (Collection):
--------------------------------------------------------------------------------

15. لیست همه مجموعه‌ها
    متد: GET
    آدرس: /api/admin/collections/
    Headers: Authorization: Bearer <admin_token>

16. ایجاد مجموعه جدید
    متد: POST
    آدرس: /api/admin/collections/create/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 1001,
        "name": "فنی و مهندسی",
        "description": "مجموعه فنی و مهندسی شرکت"
    }

17. جزئیات یک مجموعه (با کد)
    متد: GET
    آدرس: /api/admin/collections/1001/
    Headers: Authorization: Bearer <admin_token>

18. ویرایش مجموعه
    متد: PUT
    آدرس: /api/admin/collections/1001/update/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 1001,
        "name": "فنی و مهندسی پیشرفته",
        "description": "توضیحات جدید"
    }

19. حذف مجموعه
    متد: DELETE
    آدرس: /api/admin/collections/1002/delete/
    Headers: Authorization: Bearer <admin_token>

================================================================================

مدیریت زیرمجموعه‌ها (SubCollection) - ساختار سلسله‌مراتبی:
--------------------------------------------------------------------------------

20. لیست زیرمجموعه‌های یک مجموعه
    متد: GET
    آدرس: /api/admin/collections/1001/subcollections/
    Headers: Authorization: Bearer <admin_token>

21. ایجاد زیرمجموعه جدید
    متد: POST
    آدرس: /api/admin/collections/1001/subcollections/create/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 2001,
        "name": "توسعه نرم‌افزار",
        "description": "زیرمجموعه توسعه نرم‌افزار"
    }

22. جزئیات یک زیرمجموعه
    متد: GET
    آدرس: /api/admin/collections/1001/subcollections/2001/
    Headers: Authorization: Bearer <admin_token>

23. ویرایش زیرمجموعه
    متد: PUT
    آدرس: /api/admin/collections/1001/subcollections/2001/update/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 2001,
        "name": "توسعه نرم‌افزار پیشرفته",
        "description": "توضیحات جدید"
    }

24. حذف زیرمجموعه
    متد: DELETE
    آدرس: /api/admin/collections/1001/subcollections/2001/delete/
    Headers: Authorization: Bearer <admin_token>

================================================================================

مدیریت نقش‌ها (Role) - ساختار سلسله‌مراتبی:
--------------------------------------------------------------------------------

25. لیست نقش‌های یک زیرمجموعه
    متد: GET
    آدرس: /api/admin/collections/1001/subcollections/2001/roles/
    Headers: Authorization: Bearer <admin_token>

26. ایجاد نقش جدید
    متد: POST
    آدرس: /api/admin/collections/1001/subcollections/2001/roles/create/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 3001,
        "name": "توسعه‌دهنده ارشد",
        "level": 1,
        "description": "توسعه‌دهنده با 5 سال سابقه"
    }
    
    Response:
    {
        "message": "نقش توسعه‌دهنده ارشد با موفقیت ایجاد شد",
        "role": {
            "code": 3001,
            "name": "توسعه‌دهنده ارشد",
            "level": 1,
            "sub_collection_code": 2001,
            "sub_collection_name": "توسعه نرم‌افزار",
            "collection_code": 1001,
            "collection_name": "فنی و مهندسی"
        }
    }

27. جزئیات یک نقش
    متد: GET
    آدرس: /api/admin/collections/1001/subcollections/2001/roles/3001/
    Headers: Authorization: Bearer <admin_token>

28. ویرایش نقش
    متد: PUT
    آدرس: /api/admin/collections/1001/subcollections/2001/roles/3001/update/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "code": 3001,
        "name": "توسعه‌دهنده حرفه‌ای",
        "level": 1,
        "description": "توسعه‌دهنده حرفه‌ای"
    }

29. حذف نقش
    متد: DELETE
    آدرس: /api/admin/collections/1001/subcollections/2001/roles/3001/delete/
    Headers: Authorization: Bearer <admin_token>

================================================================================

مدیریت سهمیه زیرمجموعه - ساختار سلسله‌مراتبی:
--------------------------------------------------------------------------------

30. لیست سهمیه‌های یک زیرمجموعه
    متد: GET
    آدرس: /api/admin/collections/1001/subcollections/2001/quotas/
    Headers: Authorization: Bearer <admin_token>

31. تنظیم سهمیه برای زیرمجموعه
    متد: POST
    آدرس: /api/admin/collections/1001/subcollections/2001/quotas/set/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "service": "instagram",
        "action": "read_comments",
        "total_quota": 100
    }

================================================================================

اختصاص کاربر به زیرمجموعه:
--------------------------------------------------------------------------------

32. اختصاص کاربر به زیرمجموعه (تایید نهایی)
    متد: POST
    آدرس: /api/admin/subcollections/assign-user/
    Headers: Authorization: Bearer <admin_token>
    Body:
    {
        "user_id": 2,
        "collection_code": 1001,
        "sub_collection_code": 2001,
        "role_code": 3001
    }
    
    Response:
    {
        "message": "کاربر rezamohammadi با موفقیت به زیرمجموعه توسعه نرم‌افزار اختصاص یافت",
        "user": {
            "id": 2,
            "username": "rezamohammadi",
            "collection_code": 1001,
            "collection_name": "فنی و مهندسی",
            "sub_collection_code": 2001,
            "sub_collection_name": "توسعه نرم‌افزار",
            "role_code": 3001,
            "role_name": "توسعه‌دهنده ارشد",
            "is_active": true
        },
        "quotas": [...]
    }

================================================================================

سرویس‌های اینستاگرام (با مصرف خودکار سهمیه):
--------------------------------------------------------------------------------

33. دریافت کامنت‌های اینستاگرام
    متد: POST
    آدرس: /api/instagram/comments/
    Headers: Authorization: Bearer <token>
    Body:
    {
        "post_id": "123456789",
        "count": 5
    }
    
    Response:
    {
        "message": "کامنت‌ها با موفقیت دریافت شدند",
        "post_id": "123456789",
        "comments": [],
        "quota": {
            "success": true,
            "service": "instagram",
            "action": "read_comments",
            "count_used": 5,
            "total_quota": 100,
            "used_quota": 5,
            "remaining": 95,
            "usage_percentage": 5
        }
    }

================================================================================
                           جدول خلاصه APIها
================================================================================

ردیف | متد | آدرس | توضیح
-----|-----|------|-------
1 | POST | /api/register/ | ثبت‌نام کاربر
2 | POST | /api/login/ | ورود + دریافت توکن و دسترسی‌ها
3 | GET | /api/users/me/ | مشاهده پروفایل خود
4 | PUT | /api/users/me/ | ویرایش پروفایل خود
5 | POST | /api/change-password/ | تغییر رمز توسط کاربر
6 | GET | /api/my-quotas/ | مشاهده سهمیه‌های خود
7 | GET | /api/admin/users/ | لیست همه کاربران
8 | GET | /api/admin/users/pending/ | کاربران در انتظار تایید
9 | POST | /api/admin/users/approve-with-role/ | تایید کاربر با نقش
10 | POST | /api/admin/users/reject/ | رد درخواست کاربر
11 | POST | /api/admin/users/change-password/ | تغییر رمز توسط ادمین
12 | GET | /api/admin/users/role/ | مشاهده نقش کاربر
13 | POST | /api/admin/users/assign-role/ | تغییر نقش کاربر
14 | POST | /api/admin/users/reset-quota/ | بازنشانی سهمیه کاربر
15 | GET | /api/admin/collections/ | لیست مجموعه‌ها
16 | POST | /api/admin/collections/create/ | ایجاد مجموعه
17 | GET | /api/admin/collections/{code}/ | جزئیات مجموعه
18 | PUT | /api/admin/collections/{code}/update/ | ویرایش مجموعه
19 | DELETE | /api/admin/collections/{code}/delete/ | حذف مجموعه
20 | GET | /api/admin/collections/{code}/subcollections/ | لیست زیرمجموعه‌ها
21 | POST | /api/admin/collections/{code}/subcollections/create/ | ایجاد زیرمجموعه
22 | GET | /api/admin/collections/{code}/subcollections/{sub}/ | جزئیات زیرمجموعه
23 | PUT | /api/admin/collections/{code}/subcollections/{sub}/update/ | ویرایش زیرمجموعه
24 | DELETE | /api/admin/collections/{code}/subcollections/{sub}/delete/ | حذف زیرمجموعه
25 | GET | /api/admin/collections/{code}/subcollections/{sub}/roles/ | لیست نقش‌ها
26 | POST | /api/admin/collections/{code}/subcollections/{sub}/roles/create/ | ایجاد نقش
27 | GET | /api/admin/collections/{code}/subcollections/{sub}/roles/{role}/ | جزئیات نقش
28 | PUT | /api/admin/collections/{code}/subcollections/{sub}/roles/{role}/update/ | ویرایش نقش
29 | DELETE | /api/admin/collections/{code}/subcollections/{sub}/roles/{role}/delete/ | حذف نقش
30 | GET | /api/admin/collections/{code}/subcollections/{sub}/quotas/ | لیست سهمیه‌ها
31 | POST | /api/admin/collections/{code}/subcollections/{sub}/quotas/set/ | تنظیم سهمیه
32 | POST | /api/admin/subcollections/assign-user/ | اختصاص کاربر
33 | POST | /api/instagram/comments/ | مصرف خودکار سهمیه (اینستاگرام)

================================================================================
                           سناریوی کامل استفاده (از صفر تا صد)
================================================================================

مرحله 1: ثبت‌نام کاربر
--------------------------------------------------------------------------------
POST /api/register/
→ کاربر ثبت‌نام می‌کند و در وضعیت "در انتظار تایید" قرار می‌گیرد

مرحله 2: ورود ادمین
--------------------------------------------------------------------------------
POST /api/login/
→ ادمین وارد می‌شود و توکن دریافت می‌کند

مرحله 3: مشاهده کاربران در انتظار تایید
--------------------------------------------------------------------------------
GET /api/admin/users/pending/
→ ادمین لیست کاربران ثبت‌نام شده را می‌بیند

مرحله 4: ایجاد مجموعه
--------------------------------------------------------------------------------
POST /api/admin/collections/create/
→ ادمین مجموعه جدید با کد عددی ایجاد می‌کند

مرحله 5: ایجاد زیرمجموعه
--------------------------------------------------------------------------------
POST /api/admin/collections/1001/subcollections/create/
→ ادمین زیرمجموعه با کد عددی در آن مجموعه ایجاد می‌کند

مرحله 6: ایجاد نقش
--------------------------------------------------------------------------------
POST /api/admin/collections/1001/subcollections/2001/roles/create/
→ ادمین نقش با کد عددی در آن زیرمجموعه ایجاد می‌کند

مرحله 7: تنظیم سهمیه برای زیرمجموعه
--------------------------------------------------------------------------------
POST /api/admin/collections/1001/subcollections/2001/quotas/set/
→ ادمین سهمیه (اینستاگرام و تلگرام) را برای زیرمجموعه تعریف می‌کند

مرحله 8: اختصاص کاربر به زیرمجموعه (تایید نهایی)
--------------------------------------------------------------------------------
POST /api/admin/subcollections/assign-user/
→ ادمین کاربر را به زیرمجموعه اختصاص می‌دهد
→ کاربر فعال می‌شود و سهمیه را از زیرمجموعه ارث‌بری می‌کند

مرحله 9: ورود کاربر عادی
--------------------------------------------------------------------------------
POST /api/login/
→ کاربر وارد می‌شود و توکن + اطلاعات دسترسی‌ها را دریافت می‌کند

مرحله 10: مصرف خودکار سهمیه (دریافت کامنت اینستاگرام)
--------------------------------------------------------------------------------
POST /api/instagram/comments/
→ کاربر درخواست می‌دهد و سهمیه به صورت خودکار کم می‌شود

================================================================================
                           راهنمای فرانت‌اند (Frontend Guide)
================================================================================

مدیریت توکن:
--------------------------------------------------------------------------------
1. پس از لاگین موفق، access token و refresh token دریافت می‌شود
2. access token را در localStorage یا sessionStorage ذخیره کنید
3. refresh token را در HttpOnly Cookie ذخیره کنید (امن‌تر)

نحوه ارسال درخواست:
--------------------------------------------------------------------------------
headers: {
    'Authorization': `Bearer ${accessToken}`,
    'Content-Type': 'application/json'
}

مدیریت انقضای توکن:
--------------------------------------------------------------------------------
وقتی access token منقضی شد (خطای 401):
1. با refresh token به /api/login/ درخواست بزنید
2. توکن جدید دریافت کنید
3. درخواست قبلی را با توکن جدید تکرار کنید

ساختار پاسخ لاگین:
--------------------------------------------------------------------------------
{
    "refresh": "...",
    "access": "...",
    "user": {
        "id": 2,
        "username": "rezamohammadi",
        "phone": "09123456789",
        "email": "reza@example.com",
        "collection_code": 1001,
        "collection_name": "فنی و مهندسی",
        "sub_collection_code": 2001,
        "sub_collection_name": "توسعه نرم‌افزار",
        "role_code": 3001,
        "role_name": "توسعه‌دهنده ارشد",
        "role_level": 1,
        "quotas": [...]
    }
}

ساختار خطاها:
--------------------------------------------------------------------------------
{
    "error": "پیام خطا",
    "reason": "دلیل خطا (در صورت وجود)"
}

نمایش سهمیه در فرانت‌اند:
--------------------------------------------------------------------------------
برای هر سهمیه:
- total_quota: سقف مجاز
- used_quota: مقدار مصرف شده
- remaining: مقدار باقیمانده
- usage_percentage: درصد مصرف شده (برای نمایش نوار پیشرفت)

کدهای عددی (Codes):
--------------------------------------------------------------------------------
کد مجموعه، زیرمجموعه و نقش از نوع عددی هستند که توسط ادمین هنگام ایجاد وارد می‌شود:
- مجموعه: 1001, 1002, ...
- زیرمجموعه: 2001, 2002, ...
- نقش: 3001, 3002, ...

================================================================================
                           عیب‌یابی مشکلات رایج
================================================================================

مشکل: 401 Unauthorized
--------------------------------------------------------------------------------
راه حل: توکن خود را بررسی کنید. توکن باید در هدر Authorization به صورت 
Bearer <token> ارسال شود. توکن ممکن است منقضی شده باشد.

مشکل: 403 Forbidden
--------------------------------------------------------------------------------
راه حل: مطمئن شوید:
1. کاربر ادمین است (is_staff=True) برای APIهای ادمین
2. حساب کاربری تایید شده است (is_active=True)

مشکل: 404 Not Found
--------------------------------------------------------------------------------
راه حل: بررسی کنید:
1. کد مجموعه، زیرمجموعه یا نقش وجود دارد
2. از کدهای صحیح استفاده می‌کنید

مشکل: خطای اعتبارسنجی در اختصاص کاربر
--------------------------------------------------------------------------------
راه حل: ترتیب انتخاب را رعایت کنید:
1. ابتدا مجموعه را انتخاب کنید
2. سپس زیرمجموعه (که به آن مجموعه تعلق دارد)
3. سپس نقش (که به آن زیرمجموعه تعلق دارد)

مشکل: نمی‌توان مجموعه را حذف کرد
--------------------------------------------------------------------------------
راه حل: با تنظیم on_delete=models.SET_NULL، با حذف مجموعه، 
مجموعه کاربران null می‌شود و حذف انجام می‌شود.

================================================================================
                           تماس و پشتیبانی
================================================================================

برای گزارش مشکلات یا درخواست ویژگی‌های جدید، لطفاً با تیم توسعه تماس بگیرید.

توسعه داده شده توسط AkbarMansourifar
نسخه: 1.0.2
تاریخ آخرین بروزرسانی: ژوئن 2026
================================================================================
