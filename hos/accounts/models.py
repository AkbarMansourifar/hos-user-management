from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone

# ============================================
# مدل مجموعه (Collection)
# ============================================

class Collection(models.Model):
    """
    مجموعه اصلی سازمان
    مثال: مجموعه فنی، مجموعه مالی، مجموعه منابع انسانی
    """
    name = models.CharField(max_length=100, unique=True, verbose_name="نام مجموعه")
    code = models.CharField(max_length=20, unique=True, verbose_name="کد مجموعه")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "مجموعه"
        verbose_name_plural = "مجموعه‌ها"
        ordering = ['name']
    
    def __str__(self):
        return self.name


# ============================================
# مدل زیرمجموعه (SubCollection)
# ============================================

class SubCollection(models.Model):
    """
    زیرمجموعه‌های هر مجموعه
    مثال: زیرمجموعه نرم‌افزار (در مجموعه فنی)، زیرمجموعه حسابداری (در مجموعه مالی)
    """
    name = models.CharField(max_length=100, verbose_name="نام زیرمجموعه")
    code = models.CharField(max_length=20, verbose_name="کد زیرمجموعه")
    parent_collection = models.ForeignKey(
        Collection,
        on_delete=models.CASCADE,
        related_name='subcollections',
        verbose_name="مجموعه مادر"
    )
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "زیرمجموعه"
        verbose_name_plural = "زیرمجموعه‌ها"
        unique_together = ['code', 'parent_collection']
        ordering = ['parent_collection', 'name']
    
    def __str__(self):
        return f"{self.parent_collection.name} - {self.name}"


# ============================================
# مدل نقش (Role)
# ============================================

class Role(models.Model):
    """
    نقش‌های تعریف شده برای هر زیرمجموعه
    مثال: مدیر زیرمجموعه، کارشناس ارشد، کارشناس، کارآموز
    """
    name = models.CharField(max_length=50, verbose_name="نام نقش")
    code = models.CharField(max_length=20, verbose_name="کد نقش")
    sub_collection = models.ForeignKey(
        SubCollection,
        on_delete=models.CASCADE,
        related_name='roles',
        verbose_name="زیرمجموعه مربوطه"
    )
    level = models.PositiveSmallIntegerField(default=1, verbose_name="سطح دسترسی")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "نقش"
        verbose_name_plural = "نقش‌ها"
        unique_together = ['code', 'sub_collection']
        ordering = ['sub_collection', 'level', 'name']
    
    def __str__(self):
        return f"{self.sub_collection} - {self.name}"


# ============================================
# مدل کاربر سفارشی
# ============================================

class User(AbstractUser):
    """
    مدل کاربر سفارشی
    """
    
    phone_regex = RegexValidator(
        regex=r'^09\d{9}$',
        message="شماره تلفن باید با 09 شروع شود و 11 رقم باشد"
    )
    
    # فیلدهای پایه
    phone = models.CharField(
        validators=[phone_regex],
        max_length=11,
        unique=True,
        verbose_name="شماره تلفن"
    )
    
    email = models.EmailField(
        unique=True,
        verbose_name="ایمیل"
    )
    
    # وضعیت فعال بودن (توسط ادمین)
    is_active = models.BooleanField(
        default=False,
        verbose_name="فعال/غیرفعال",
        help_text="کاربر پس از تعیین مجموعه، زیرمجموعه و نقش توسط ادمین فعال می‌شود"
    )
    
    # تاریخ‌ها
    requested_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ درخواست"
    )
    
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تایید"
    )
    
    # ========================================
    # فیلدهای تعیین شده توسط ادمین
    # ========================================
    
    collection = models.ForeignKey(
        Collection,
        on_delete=models.PROTECT,  # جلوگیری از حذف مجموعه‌ای که کاربر دارد
        null=True,
        blank=True,
        related_name='users',
        verbose_name="مجموعه"
    )
    
    sub_collection = models.ForeignKey(
        SubCollection,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="زیرمجموعه"
    )
    
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="نقش"
    )
    
    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.username} - {self.phone}"
    
    def approve(self, collection_id, sub_collection_id, role_id):
        """
        تایید کاربر توسط ادمین با تعیین مجموعه، زیرمجموعه و نقش
        """
        self.collection_id = collection_id
        self.sub_collection_id = sub_collection_id
        self.role_id = role_id
        self.is_active = True
        self.approved_at = timezone.now()
        self.save()
        return self
    
    def is_request_pending(self):
        """آیا درخواست کاربر هنوز در انتظار تعیین مجموعه و نقش است؟"""
        return not self.is_active and self.approved_at is None
    
    def has_organization_info(self):
        """آیا اطلاعات مجموعه، زیرمجموعه و نقش برای کاربر تعیین شده؟"""
        return self.collection is not None and self.sub_collection is not None and self.role is not None
    

# ============================================
# مدل سهمیه کاربر (User Quota)
# ============================================

class UserQuota(models.Model):
    """
    سهمیه هر کاربر برای سرویس‌های مختلف
    """
    
    SERVICE_CHOICES = [
        ('instagram', 'اینستاگرام'),
        ('telegram', 'تلگرام'),
    ]
    
    ACTION_CHOICES = [
         # اینستاگرام
        ('read_comments', 'خواندن کامنت'),
        ('read_followers', 'مشاهده فالوور'),
        ('read_following', 'مشاهده دنبال‌شوندگان'),
          # تلگرام
        ('read_messages', 'خواندن پیام گروه'),
    ]
    
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='quotas',
        verbose_name="کاربر"
    )
    
    service = models.CharField(
        max_length=20, 
        choices=SERVICE_CHOICES, 
        verbose_name="سرویس"
    )
    
    action = models.CharField(
        max_length=30, 
        choices=ACTION_CHOICES, 
        verbose_name="عملیات"
    )
    
    # سقف سهمیه (محدودیت)
    total_quota = models.PositiveIntegerField(
        default=0, 
        verbose_name="سقف سهمیه",
        help_text="0 به معنی نامحدود"
    )
    
    # مقدار استفاده شده
    used_quota = models.PositiveIntegerField(
        default=0, 
        verbose_name="مقدار استفاده شده"
    )
    
    # تاریخ تنظیم سهمیه
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ تنظیم")
    
    # تاریخ انقضا (اختیاری)
    expires_at = models.DateTimeField(
        null=True, 
        blank=True, 
        verbose_name="تاریخ انقضا"
    )
    
    class Meta:
        verbose_name = "سهمیه کاربر"
        verbose_name_plural = "سهمیه‌های کاربران"
        unique_together = ['user', 'service', 'action']  # هر کاربر برای هر سرویس و عملیات فقط یک سهمیه دارد
    
    def __str__(self):
        return f"{self.user.username} - {self.get_service_display()} - {self.get_action_display()}"
    
    @property
    def remaining_quota(self):
        """مقدار سهمیه باقیمانده"""
        if self.total_quota == 0:
            return "نامحدود"
        return self.total_quota - self.used_quota
    
    @property
    def usage_percentage(self):
        """درصد استفاده شده"""
        if self.total_quota == 0:
            return 0
        return int((self.used_quota / self.total_quota) * 100)
    
    def can_use(self, count=1):
        """آیا می‌تواند تعداد count بار استفاده کند؟"""
        if self.total_quota == 0:
            return True
        return self.used_quota + count <= self.total_quota
    
    def use(self, count=1):
        """استفاده از سهمیه"""
        if not self.can_use(count):
            raise Exception(f"سهمیه {self.get_action_display()} در {self.get_service_display()} تمام شده است")
        
        self.used_quota += count
        self.save()
        return self.remaining_quota
    