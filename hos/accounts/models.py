from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError


from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction


# ============================================
# مدل مجموعه (Collection)
# ============================================

class Collection(models.Model):
    """
    مجموعه اصلی سازمان
    مثال: مجموعه فنی (کد: 1001)، مجموعه مالی (کد: 1002)
    """
    code = models.IntegerField(unique=True, verbose_name="کد مجموعه")  # ✅ عددی
    name = models.CharField(max_length=100, unique=True, verbose_name="نام مجموعه")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "مجموعه"
        verbose_name_plural = "مجموعه‌ها"
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


# ============================================
# مدل زیرمجموعه (SubCollection)
# ============================================

class SubCollection(models.Model):
    """
    زیرمجموعه‌های هر مجموعه
    هر مجموعه زیرمجموعه‌های خودش را دارد که کد آن عددی است
    مثال: مجموعه فنی (1001) -> زیرمجموعه نرم‌افزار (کد: 2001)
    """
    parent_collection = models.ForeignKey(
        Collection,
        on_delete=models.CASCADE,
        related_name='subcollections',
        verbose_name="مجموعه مادر"
    )
    code = models.IntegerField(verbose_name="کد زیرمجموعه")  # ✅ عددی
    name = models.CharField(max_length=100, verbose_name="نام زیرمجموعه")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "زیرمجموعه"
        verbose_name_plural = "زیرمجموعه‌ها"
        ordering = ['parent_collection', 'code']
        unique_together = [['parent_collection', 'code']]  # کلید ترکیبی (مجموعه + کد عددی)
    
    def __str__(self):
        return f"{self.parent_collection.code} - {self.code} - {self.name}"


# ============================================
# مدل نقش (Role)
# ============================================

class Role(models.Model):
    """
    نقش‌های تعریف شده برای هر زیرمجموعه
    هر زیرمجموعه نقش‌های خودش را دارد که کد آن عددی است
    مثال: زیرمجموعه نرم‌افزار (2001) -> نقش توسعه‌دهنده (کد: 3001)
    """
    sub_collection = models.ForeignKey(
        SubCollection,
        on_delete=models.CASCADE,
        related_name='roles',
        verbose_name="زیرمجموعه مربوطه"
    )
    code = models.IntegerField(verbose_name="کد نقش")  # ✅ عددی
    name = models.CharField(max_length=50, verbose_name="نام نقش")
    level = models.PositiveSmallIntegerField(default=1, verbose_name="سطح دسترسی (عدد کمتر = دسترسی بالاتر)")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "نقش"
        verbose_name_plural = "نقش‌ها"
        ordering = ['sub_collection', 'level', 'code']
        unique_together = [['sub_collection', 'code']]  # کلید ترکیبی (زیرمجموعه + کد عددی)
    
    def __str__(self):
        return f"{self.sub_collection} - {self.code} - {self.name}"

# ============================================
# مدل سهمیه زیرمجموعه (SubCollectionQuota)
# ============================================

class SubCollectionQuota(models.Model):
    """
    سهمیه هر زیرمجموعه برای سرویس‌های مختلف
    کاربرانی که به این زیرمجموعه اختصاص می‌یابند، این سهمیه را دریافت می‌کنند
    """
    
    SERVICE_CHOICES = [
        ('instagram', 'اینستاگرام'),
        ('telegram', 'تلگرام'),
    ]
    
    ACTION_CHOICES = [
        ('read_comments', 'خواندن کامنت'),
        ('read_followers', 'مشاهده فالوور'),
        ('read_following', 'مشاهده دنبال‌شوندگان'),
        ('read_messages', 'خواندن پیام گروه'),
    ]
    
    sub_collection = models.ForeignKey(
        SubCollection,
        on_delete=models.CASCADE,
        related_name='quotas',
        verbose_name="زیرمجموعه"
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
    
    total_quota = models.PositiveIntegerField(
        default=0,
        verbose_name="سقف سهمیه",
        help_text="0 به معنی نامحدود"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "سهمیه زیرمجموعه"
        verbose_name_plural = "سهمیه‌های زیرمجموعه‌ها"
        ordering = ['sub_collection', 'service', 'action']
        unique_together = [['sub_collection', 'service', 'action']]
    
    def __str__(self):
        return f"{self.sub_collection} - {self.get_service_display()} - {self.get_action_display()}"
    
    @property
    def is_unlimited(self):
        return self.total_quota == 0


# ============================================
# مدل کاربر سفارشی (User)
# ============================================

class User(AbstractUser):
    """
    مدل کاربر سفارشی با قابلیت تایید توسط ادمین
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
    
    rejected_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ رد"
    )
    
    rejection_reason = models.TextField(
        blank=True,
        verbose_name="دلیل رد درخواست"
    )
    
    # فیلدهای تعیین شده توسط ادمین
    collection = models.ForeignKey(
        Collection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="مجموعه",
        to_field='code'  # استفاده از code به جای id
    )
    
    sub_collection = models.ForeignKey(
        SubCollection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
        verbose_name="زیرمجموعه"
    )
    
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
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
    
    def approve(self, collection_code, sub_collection_id, role_id, access_level=1):
        """
        تایید کاربر توسط ادمین با تعیین مجموعه (با کد)، زیرمجموعه، نقش و سطح دسترسی
        """
        from .models import Collection
        collection = Collection.objects.get(code=collection_code)
        self.collection = collection
        self.sub_collection_id = sub_collection_id
        self.role_id = role_id
        self.access_level = access_level
        self.is_active = True
        self.approved_at = timezone.now()
        self.rejected_at = None
        self.rejection_reason = ""
        self.save()
        
        self._create_quota_usages()
        
        return self
    
    def reject(self, reason=""):
        """
        رد درخواست کاربر توسط ادمین
        """
        self.is_active = False
        self.approved_at = None
        self.rejected_at = timezone.now()
        self.rejection_reason = reason
        self.collection = None
        self.sub_collection = None
        self.role = None
        self.access_level = 1
        self.save()
        
        self.quota_usages.all().delete()
        
        return self
    
    def _create_quota_usages(self):
        """
        ایجاد رکوردهای مصرف سهمیه برای کاربر بر اساس سهمیه‌های زیرمجموعه
        """
        if self.sub_collection:
            quotas = SubCollectionQuota.objects.filter(sub_collection=self.sub_collection)
            for quota in quotas:
                UserQuotaUsage.objects.get_or_create(
                    user=self,
                    sub_collection_quota=quota,
                    defaults={'used_count': 0}
                )
    
    def update_quota_usages(self):
        """
        به‌روزرسانی رکوردهای مصرف سهمیه کاربر
        """
        self.quota_usages.all().delete()
        self._create_quota_usages()
    
    def is_request_pending(self):
        return not self.is_active and self.approved_at is None and self.rejected_at is None
    
    def is_rejected(self):
        return self.rejected_at is not None
    
    def has_organization_info(self):
        return self.collection is not None and self.sub_collection is not None and self.role is not None


# ============================================
# مدل مصرف سهمیه کاربر (UserQuotaUsage)
# ============================================

class UserQuotaUsage(models.Model):
    """
    ثبت مصرف سهمیه کاربر
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='quota_usages',
        verbose_name="کاربر"
    )
    
    sub_collection_quota = models.ForeignKey(
        SubCollectionQuota,
        on_delete=models.CASCADE,
        related_name='usages',
        verbose_name="سهمیه زیرمجموعه"
    )
    
    used_count = models.PositiveIntegerField(
        default=0,
        verbose_name="مقدار استفاده شده"
    )
    
    last_used_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین زمان استفاده"
    )
    
    class Meta:
        verbose_name = "مصرف سهمیه کاربر"
        verbose_name_plural = "مصرف سهمیه‌های کاربران"
        ordering = ['-last_used_at']
        unique_together = [['user', 'sub_collection_quota']]
    
    def __str__(self):
        return f"{self.user.username} - {self.sub_collection_quota}"
    
    @property
    def total_quota(self):
        return self.sub_collection_quota.total_quota
    
    @property
    def remaining_quota(self):
        if self.total_quota == 0:
            return "نامحدود"
        remaining = self.total_quota - self.used_count
        return max(remaining, 0)
    
    @property
    def usage_percentage(self):
        if self.total_quota == 0:
            return None
        percentage = (self.used_count / self.total_quota) * 100
        return min(int(percentage), 100)
    
    @property
    def service(self):
        return self.sub_collection_quota.service
    
    @property
    def action(self):
        return self.sub_collection_quota.action
    
    @property
    def service_display(self):
        return self.sub_collection_quota.get_service_display()
    
    @property
    def action_display(self):
        return self.sub_collection_quota.get_action_display()
    
    def can_use(self, count=1):
        if self.total_quota == 0:
            return True
        return self.used_count + count <= self.total_quota
    
# accounts/models.py - در کلاس UserQuotaUsage


    def use(self, count=1):
        """استفاده از سهمیه با قفل رکورد"""
        with transaction.atomic():
            # قفل کردن رکورد برای جلوگیری از همزمانی
            locked_usage = UserQuotaUsage.objects.select_for_update().get(pk=self.pk)
        
            if not locked_usage.can_use(count):
                raise ValidationError(
                    f"سهمیه {self.action_display} در {self.service_display} تمام شده است. "
                    f"(مصرف: {locked_usage.used_count} از {locked_usage.total_quota})"
                )
        
            locked_usage.used_count += count
            locked_usage.save()
        
            # به‌روزرسانی شیء فعلی
            self.used_count = locked_usage.used_count
        
        return self.remaining_quota    
    def reset_usage(self):
        self.used_count = 0
        self.save()
        return self
    
    def use_quota(self, count=1, save=True):
        """
     مصرف سهمیه (داخل تراکنش استفاده شود)
        """
        if not self.can_use(count):
            raise ValidationError(
                f"سهمیه {self.action_display} در {self.service_display} تمام شده است."
            )
    
        self.used_count += count
        if save:
            self.save()
        return self.remaining_quota
    

