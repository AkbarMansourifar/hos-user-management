# accounts/services.py

from django.db import transaction
from django.core.exceptions import ValidationError
from .models import User, SubCollectionQuota, UserQuotaUsage


class QuotaService:
    """
    سرویس مدیریت سهمیه - مصرف خودکار با تراکنش atomic
    """
    
    @staticmethod
    @transaction.atomic
    def use_quota(user: User, service: str, action: str, count: int = 1):
        """
        مصرف سهمیه به صورت اتمیک (در داخل تراکنش)
        
        Args:
            user: کاربر درخواست‌دهنده
            service: سرویس (instagram, telegram)
            action: عملیات (read_comments, read_followers, ...)
            count: تعداد دفعات مصرف
        
        Returns:
            dict: اطلاعات مصرف شامل باقیمانده و ...
        
        Raises:
            ValidationError: اگر سهمیه کافی نباشد یا کاربر زیرمجموعه نداشته باشد
        """
        if not user.sub_collection:
            raise ValidationError("شما به هیچ زیرمجموعه‌ای اختصاص داده نشده‌اید")
        
        try:
            sub_collection_quota = SubCollectionQuota.objects.get(
                sub_collection=user.sub_collection,
                service=service,
                action=action
            )
        except SubCollectionQuota.DoesNotExist:
            raise ValidationError(
                f"سهمیه‌ای برای {service} - {action} در زیرمجموعه شما تعریف نشده است"
            )
        
        # select_for_update() برای قفل کردن رکورد و جلوگیری از race condition
        usage, created = UserQuotaUsage.objects.select_for_update().get_or_create(
            user=user,
            sub_collection_quota=sub_collection_quota,
            defaults={'used_count': 0}
        )
        
        if not usage.can_use(count):
            raise ValidationError(
                f"سهمیه {usage.action_display} در {usage.service_display} تمام شده است. "
                f"(مصرف: {usage.used_count} از {usage.total_quota})"
            )
        
        usage.used_count += count
        usage.save()
        
        return {
            'success': True,
            'service': service,
            'action': action,
            'count_used': count,
            'total_quota': usage.total_quota,
            'used_quota': usage.used_count,
            'remaining': usage.remaining_quota,
            'usage_percentage': usage.usage_percentage
        }