from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.exceptions import ValidationError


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
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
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
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "زیرمجموعه"
        verbose_name_plural = "زیرمجموعه‌ها"
        ordering = ['parent_collection', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['code', 'parent_collection'],
                name='unique_subcollection_code_per_parent'
            )
        ]
    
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
    level = models.PositiveSmallIntegerField(default=1, verbose_name="سطح دسترسی (عدد کمتر = دسترسی بالاتر)")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاریخ ویرایش")
    
    class Meta:
        verbose_name = "نقش"
        verbose_name_plural = "نقش‌ها"
        ordering = ['sub_collection', 'level', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['code', 'sub_collection'],
                name='unique_role_code_per_subcollection'
            )
        ]
    
    def __str__(self):
        return f"{self.sub_collection} - {self.name}"


# ============================================
# مدل سهمیه زیرمجموعه (SubCollectionQuota)
# ============================================

class SubCollectionQuota(models.Model):
    """
    سهمیه هر زیرمجموعه برای سرویس‌های مختلف
    کاربرانی که به این زیرمجموعه اختصاص می‌یابند، این سهمیه را دریافت می‌کنند
    
    نکته مهم: اگر سهمیه یک زیرمجموعه تغییر کند، همه کاربران آن زیرمجموعه
    به صورت خودکار از سهمیه جدید استفاده می‌کنند (از طریق relation در UserQuotaUsage)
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
        constraints = [
            models.UniqueConstraint(
                fields=['sub_collection', 'service', 'action'],
                name='unique_quota_per_subcollection'
            )
        ]
    
    def __str__(self):
        return f"{self.sub_collection.name} - {self.get_service_display()} - {self.get_action_display()}"
    
    @property
    def is_unlimited(self):
        """آیا سهمیه نامحدود است؟"""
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
        on_delete=models.PROTECT,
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
        self.rejected_at = None
        self.rejection_reason = ""
        self.save()
        
        # ایجاد رکوردهای مصرف سهمیه برای کاربر بر اساس سهمیه‌های زیرمجموعه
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
        self.save()
        
        # حذف رکوردهای مصرف سهمیه (اگر وجود داشته)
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
        به‌روزرسانی رکوردهای مصرف سهمیه کاربر (زمانی که زیرمجموعه کاربر تغییر می‌کند)
        """
        # حذف سهمیه‌های قبلی
        self.quota_usages.all().delete()
        
        # ایجاد سهمیه‌های جدید بر اساس زیرمجموعه جدید
        self._create_quota_usages()
    
    def is_request_pending(self):
        """آیا درخواست کاربر هنوز در انتظار تعیین مجموعه و نقش است؟"""
        return not self.is_active and self.approved_at is None and self.rejected_at is None
    
    def is_rejected(self):
        """آیا درخواست کاربر رد شده است؟"""
        return self.rejected_at is not None
    
    def has_organization_info(self):
        """آیا اطلاعات مجموعه، زیرمجموعه و نقش برای کاربر تعیین شده؟"""
        return self.collection is not None and self.sub_collection is not None and self.role is not None
    
    def get_user_permissions_info(self):
        """
        دریافت اطلاعات دسترسی‌های کاربر برای نمایش در فرانت‌اند
        """
        from .serializers import UserPermissionsSerializer
        return UserPermissionsSerializer(self).data


# ============================================
# مدل مصرف سهمیه کاربر (UserQuotaUsage)
# ============================================

class UserQuotaUsage(models.Model):
    """
    ثبت مصرف سهمیه کاربر
    این مدل به SubCollectionQuota اشاره می‌کند، بنابراین هر کاربر
    سهمیه خود را از زیرمجموعه‌ای که در آن قرار دارد ارث‌بری می‌کند
    
    اگر total_quota در SubCollectionQuota تغییر کند، کاربر به صورت خودکار
    از سهمیه جدید استفاده می‌کند (چون اینجا فقط مقدار مصرف شده را نگه می‌داریم)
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
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'sub_collection_quota'],
                name='unique_user_quota_usage'
            )
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.sub_collection_quota}"
    
    @property
    def total_quota(self):
        """سقف سهمیه از زیرمجموعه گرفته می‌شود"""
        return self.sub_collection_quota.total_quota
    
    @property
    def remaining_quota(self):
        """مقدار سهمیه باقیمانده"""
        if self.total_quota == 0:
            return "نامحدود"
        remaining = self.total_quota - self.used_count
        return max(remaining, 0)
    
    @property
    def usage_percentage(self):
        """درصد استفاده شده"""
        if self.total_quota == 0:
            return None  # برای حالت نامحدود
        if self.total_quota == 0:
            return 0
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
        """آیا می‌تواند تعداد count بار استفاده کند؟"""
        if self.total_quota == 0:
            return True
        return self.used_count + count <= self.total_quota
    
    def use(self, count=1):
        """استفاده از سهمیه"""
        if not self.can_use(count):
            raise ValidationError(
                f"سهمیه {self.action_display} در {self.service_display} تمام شده است. "
                f"(مصرف: {self.used_count} از {self.total_quota})"
            )
        
        self.used_count += count
        self.save()
        return self.remaining_quota
    
    def reset_usage(self):
        """بازنشانی مصرف سهمیه (توسط ادمین)"""
        self.used_count = 0
        self.save()
        return self