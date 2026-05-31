from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError

# همه ایمپورت‌ها در بالای فایل (طبق اصول تمیز کدنویسی)
from .models import (
    Collection, SubCollection, Role, 
    SubCollectionQuota, User, UserQuotaUsage
)


# ============================================
# سریالایزرهای ساده برای استفاده در سایر سریالایزرها
# ============================================

class CollectionSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای مجموعه"""
    class Meta:
        model = Collection
        fields = ('id', 'name', 'code')


class SubCollectionSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای زیرمجموعه"""
    parent_collection_name = serializers.CharField(source='parent_collection.name', read_only=True)
    
    class Meta:
        model = SubCollection
        fields = ('id', 'name', 'code', 'parent_collection', 'parent_collection_name')


class RoleSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای نقش"""
    class Meta:
        model = Role
        fields = ('id', 'name', 'code', 'level')


class UserSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای کاربر"""
    class Meta:
        model = User
        fields = ('id', 'username', 'phone', 'email', 'is_active')


# ============================================
# سریالایزرهای مربوط به کاربر (User)
# ============================================

class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    سریالایزر مرحله اول: ثبت‌نام کاربر (ثبت درخواست)
    """
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )

    class Meta:
        model = User
        fields = ('username', 'phone', 'email', 'password')
    
    def validate_username(self, value):
        if len(value) < 4:
            raise serializers.ValidationError("نام کاربری باید حداقل ۴ کاراکتر باشد")
        return value
    
    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("این شماره تلفن قبلاً ثبت شده است")
        return value
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("این ایمیل قبلاً ثبت شده است")
        return value
    
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            phone=validated_data['phone'],
            email=validated_data['email'],
            password=validated_data['password'],
            is_active=False
        )
        return user


class UserListSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش اطلاعات کاربران (برای ادمین)
    حالا با فیلدهای سازمانی کامل
    """
    status = serializers.SerializerMethodField()
    collection_name = serializers.CharField(source='collection.name', read_only=True)
    sub_collection_name = serializers.CharField(source='sub_collection.name', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    rejection_reason = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = (
            'id', 'username', 'phone', 'email',
            'is_active', 'requested_at', 'approved_at', 'rejected_at', 'rejection_reason',
            'date_joined', 'status',
            'collection', 'collection_name',
            'sub_collection', 'sub_collection_name',
            'role', 'role_name'
        )

    def get_status(self, obj):
        if obj.is_active:
            return "تایید شده"
        elif obj.rejected_at is not None:
            return "رد شده"
        elif obj.approved_at is None:
            return "در انتظار تایید"
        else:
            return "نامشخص"


class PendingUserSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش کاربران در انتظار تایید
    """
    class Meta:
        model = User
        fields = ('id', 'username', 'phone', 'email', 'requested_at', 'date_joined')


class UserApproveWithRoleSerializer(serializers.Serializer):
    """
    تایید کاربر توسط ادمین با تعیین مجموعه، زیرمجموعه و نقش
    (سهمیه به صورت خودکار از زیرمجموعه گرفته می‌شود)
    """
    user_id = serializers.IntegerField()
    collection_id = serializers.IntegerField()
    sub_collection_id = serializers.IntegerField()
    role_id = serializers.IntegerField()
    is_approved = serializers.BooleanField(default=True)
    
    def validate_user_id(self, value):
        try:
            user = User.objects.get(id=value)
            if user.is_active:
                raise serializers.ValidationError("این کاربر قبلاً تایید شده است")
            if user.rejected_at is not None:
                raise serializers.ValidationError("این کاربر قبلاً رد شده است")
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate_collection_id(self, value):
        try:
            return Collection.objects.get(id=value)
        except Collection.DoesNotExist:
            raise serializers.ValidationError("مجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_sub_collection_id(self, value):
        try:
            return SubCollection.objects.get(id=value)
        except SubCollection.DoesNotExist:
            raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_role_id(self, value):
        try:
            return Role.objects.get(id=value)
        except Role.DoesNotExist:
            raise serializers.ValidationError("نقشی با این شناسه وجود ندارد")
    
    def validate(self, data):
        # بررسی تعلق زیرمجموعه به مجموعه
        if data['sub_collection_id'].parent_collection != data['collection_id']:
            raise serializers.ValidationError(
                "زیرمجموعه انتخاب شده به مجموعه مادر مشخص شده تعلق ندارد"
            )
        
        # بررسی تعلق نقش به زیرمجموعه
        if data['role_id'].sub_collection != data['sub_collection_id']:
            raise serializers.ValidationError(
                "نقش انتخاب شده به زیرمجموعه مشخص شده تعلق ندارد"
            )
        
        return data
    
    def save(self):
        user = self.user
        collection = self.validated_data['collection_id']
        sub_collection = self.validated_data['sub_collection_id']
        role = self.validated_data['role_id']
        
        user.approve(collection.id, sub_collection.id, role.id)
        
        return user


class RejectUserSerializer(serializers.Serializer):
    """
    رد درخواست کاربر توسط ادمین
    """
    user_id = serializers.IntegerField()
    reason = serializers.CharField(required=False, allow_blank=True, help_text="دلیل رد درخواست")
    
    def validate_user_id(self, value):
        try:
            user = User.objects.get(id=value)
            if user.is_active:
                raise serializers.ValidationError("این کاربر قبلاً تایید شده است")
            if user.rejected_at is not None:
                raise serializers.ValidationError("این کاربر قبلاً رد شده است")
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def save(self):
        user = self.user
        reason = self.validated_data.get('reason', '')
        user.reject(reason)
        return user


class AssignRoleSerializer(serializers.Serializer):
    """
    تغییر مجموعه، زیرمجموعه و نقش کاربر توسط ادمین
    (سهمیه کاربر به صورت خودکار بر اساس زیرمجموعه جدید به‌روز می‌شود)
    """
    user_id = serializers.IntegerField()
    collection_id = serializers.IntegerField(required=False, allow_null=True)
    sub_collection_id = serializers.IntegerField(required=False, allow_null=True)
    role_id = serializers.IntegerField(required=False, allow_null=True)
    
    def validate_user_id(self, value):
        try:
            self.target_user = User.objects.get(id=value)
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate_collection_id(self, value):
        if value:
            try:
                return Collection.objects.get(id=value)
            except Collection.DoesNotExist:
                raise serializers.ValidationError("مجموعه‌ای با این شناسه وجود ندارد")
        return None
    
    def validate_sub_collection_id(self, value):
        if value:
            try:
                return SubCollection.objects.get(id=value)
            except SubCollection.DoesNotExist:
                raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
        return None
    
    def validate_role_id(self, value):
        if value:
            try:
                return Role.objects.get(id=value)
            except Role.DoesNotExist:
                raise serializers.ValidationError("نقشی با این شناسه وجود ندارد")
        return None
    
    def validate(self, data):
        # اگر زیرمجموعه ارسال شده، بررسی کن به مجموعه مرتبط باشد
        if data.get('sub_collection_id') and data.get('collection_id'):
            if data['sub_collection_id'].parent_collection != data['collection_id']:
                raise serializers.ValidationError(
                    "زیرمجموعه انتخاب شده به مجموعه مادر مشخص شده تعلق ندارد"
                )
        
        # اگر نقش ارسال شده، بررسی کن به زیرمجموعه مرتبط باشد
        if data.get('role_id') and data.get('sub_collection_id'):
            if data['role_id'].sub_collection != data['sub_collection_id']:
                raise serializers.ValidationError(
                    "نقش انتخاب شده به زیرمجموعه مشخص شده تعلق ندارد"
                )
        
        return data
    
    def save(self):
        user = self.target_user
        old_sub_collection = user.sub_collection
        
        if 'collection_id' in self.validated_data:
            user.collection = self.validated_data['collection_id']
        
        if 'sub_collection_id' in self.validated_data:
            user.sub_collection = self.validated_data['sub_collection_id']
        
        if 'role_id' in self.validated_data:
            user.role = self.validated_data['role_id']
        
        user.save()
        
        # اگر زیرمجموعه تغییر کرده، سهمیه کاربر را به‌روز کن
        if old_sub_collection != user.sub_collection:
            user.update_quota_usages()
        
        return user


class UserRoleViewSerializer(serializers.Serializer):
    """
    سریالایزر برای نمایش نقش و اطلاعات سازمانی کاربر
    """
    user_id = serializers.IntegerField()
    
    def validate_user_id(self, value):
        try:
            self.user = User.objects.get(id=value)
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")


class UserPermissionsSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای برگرداندن دسترسی‌های کاربر هنگام لاگین
    """
    collection_name = serializers.CharField(source='collection.name', read_only=True)
    collection_code = serializers.CharField(source='collection.code', read_only=True)
    sub_collection_name = serializers.CharField(source='sub_collection.name', read_only=True)
    sub_collection_code = serializers.CharField(source='sub_collection.code', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    role_code = serializers.CharField(source='role.code', read_only=True)
    role_level = serializers.IntegerField(source='role.level', read_only=True)
    quotas = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = (
            'id', 'username', 'phone', 'email',
            'collection_name', 'collection_code',
            'sub_collection_name', 'sub_collection_code',
            'role_name', 'role_code', 'role_level',
            'quotas'
        )
    
    def get_quotas(self, obj):
        usages = UserQuotaUsage.objects.filter(user=obj).select_related('sub_collection_quota')
        return [
            {
                'service': usage.service,
                'service_display': usage.service_display,
                'action': usage.action,
                'action_display': usage.action_display,
                'total_quota': usage.total_quota,
                'used_quota': usage.used_count,
                'remaining': usage.remaining_quota,
                'usage_percentage': usage.usage_percentage,
                'is_unlimited': usage.total_quota == 0
            }
            for usage in usages
        ]


# ============================================
# سریالایزرهای تغییر رمز عبور
# ============================================

class ChangePasswordSerializer(serializers.Serializer):
    """
    سریالایزر برای تغییر رمز عبور توسط خود کاربر
    """
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("رمز عبور فعلی اشتباه است")
        return value
    
    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "رمز عبور جدید و تکرار آن مطابقت ندارند"})
        
        if data['new_password'] == data['old_password']:
            raise serializers.ValidationError({"new_password": "رمز عبور جدید نمی‌تواند با رمز قبلی یکسان باشد"})
        
        return data
    
    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


class AdminChangePasswordSerializer(serializers.Serializer):
    """
    سریالایزر برای تغییر رمز عبور کاربر توسط ادمین
    """
    user_id = serializers.IntegerField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)
    
    def validate_user_id(self, value):
        try:
            self.target_user = User.objects.get(id=value)
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "رمز عبور جدید و تکرار آن مطابقت ندارند"})
        return data
    
    def save(self):
        user = self.target_user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user


# ============================================
# سریالایزرهای سهمیه زیرمجموعه (SubCollectionQuota)
# ============================================

class SubCollectionQuotaSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش سهمیه زیرمجموعه
    """
    service_display = serializers.CharField(source='get_service_display', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    class Meta:
        model = SubCollectionQuota
        fields = ('id', 'service', 'service_display', 'action', 'action_display', 'total_quota')


class SetSubCollectionQuotaSerializer(serializers.Serializer):
    """
    سریالایزر برای تنظیم سهمیه زیرمجموعه توسط ادمین
    """
    sub_collection_id = serializers.IntegerField()
    service = serializers.ChoiceField(choices=SubCollectionQuota.SERVICE_CHOICES)
    action = serializers.ChoiceField(choices=SubCollectionQuota.ACTION_CHOICES)
    total_quota = serializers.IntegerField(min_value=0, default=0)
    
    def validate_sub_collection_id(self, value):
        try:
            self.sub_collection = SubCollection.objects.get(id=value)
            return value
        except SubCollection.DoesNotExist:
            raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
    
    def save(self):
        quota, created = SubCollectionQuota.objects.update_or_create(
            sub_collection=self.sub_collection,
            service=self.validated_data['service'],
            action=self.validated_data['action'],
            defaults={'total_quota': self.validated_data['total_quota']}
        )
        
        # به‌روزرسانی سهمیه کاربران این زیرمجموعه
        self._update_users_quotas()
        
        return quota, created
    
    def _update_users_quotas(self):
        """به‌روزرسانی رکوردهای مصرف برای کاربرانی که در این زیرمجموعه هستند"""
        users = User.objects.filter(sub_collection=self.sub_collection, is_active=True)
        for user in users:
            user.update_quota_usages()


# ============================================
# سریالایزرهای مصرف سهمیه کاربر (UserQuotaUsage)
# ============================================

class UserQuotaUsageSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش مصرف سهمیه کاربر
    """
    service = serializers.CharField(source='service', read_only=True)
    service_display = serializers.CharField(source='service_display', read_only=True)
    action = serializers.CharField(source='action', read_only=True)
    action_display = serializers.CharField(source='action_display', read_only=True)
    total_quota = serializers.IntegerField(source='total_quota', read_only=True)
    remaining = serializers.SerializerMethodField()
    usage_percentage = serializers.IntegerField(source='usage_percentage', read_only=True)
    
    class Meta:
        model = UserQuotaUsage
        fields = (
            'id', 'service', 'service_display', 'action', 'action_display',
            'total_quota', 'used_count', 'remaining', 'usage_percentage',
            'last_used_at'
        )
    
    def get_remaining(self, obj):
        return obj.remaining_quota


class UseQuotaSerializer(serializers.Serializer):
    """
    سریالایزر برای مصرف سهمیه
    """
    service = serializers.ChoiceField(choices=SubCollectionQuota.SERVICE_CHOICES)
    action = serializers.ChoiceField(choices=SubCollectionQuota.ACTION_CHOICES)
    count = serializers.IntegerField(min_value=1, default=1)


# ============================================
# سریالایزرهای مجموعه (Collection)
# ============================================

class CollectionSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش مجموعه
    """
    subcollections_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Collection
        fields = ('id', 'name', 'code', 'description', 'created_at', 'updated_at',
                  'subcollections_count', 'users_count')
        read_only_fields = ('id', 'created_at', 'updated_at')
    
    def get_subcollections_count(self, obj):
        return obj.subcollections.count()
    
    def get_users_count(self, obj):
        return obj.users.count()


class CollectionCreateUpdateSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و ویرایش مجموعه
    """
    class Meta:
        model = Collection
        fields = ('name', 'code', 'description')
    
    def validate_name(self, value):
        instance = getattr(self, 'instance', None)
        if instance and instance.name == value:
            return value
        if Collection.objects.filter(name=value).exists():
            raise serializers.ValidationError("مجموعه‌ای با این نام قبلاً ثبت شده است")
        return value
    
    def validate_code(self, value):
        instance = getattr(self, 'instance', None)
        if instance and instance.code == value:
            return value
        if Collection.objects.filter(code=value).exists():
            raise serializers.ValidationError("مجموعه‌ای با این کد قبلاً ثبت شده است")
        return value


class CollectionDetailSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای جزئیات کامل یک مجموعه (با زیرمجموعه‌ها و کاربران)
    """
    subcollections = SubCollectionSimpleSerializer(many=True, read_only=True)
    users = UserSimpleSerializer(many=True, read_only=True)
    
    class Meta:
        model = Collection
        fields = ('id', 'name', 'code', 'description', 'created_at', 'updated_at',
                  'subcollections', 'users')


# ============================================
# سریالایزرهای زیرمجموعه (SubCollection)
# ============================================

class SubCollectionSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای نمایش زیرمجموعه
    """
    parent_collection_name = serializers.CharField(source='parent_collection.name', read_only=True)
    parent_collection_code = serializers.CharField(source='parent_collection.code', read_only=True)
    roles_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    quotas = SubCollectionQuotaSerializer(many=True, read_only=True)
    
    class Meta:
        model = SubCollection
        fields = ('id', 'name', 'code', 'parent_collection', 'parent_collection_name',
                  'parent_collection_code', 'description', 'created_at', 'updated_at',
                  'roles_count', 'users_count', 'quotas')
        read_only_fields = ('id', 'created_at', 'updated_at')
    
    def get_roles_count(self, obj):
        return obj.roles.count()
    
    def get_users_count(self, obj):
        return obj.users.count()


class SubCollectionCreateUpdateSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و ویرایش زیرمجموعه
    """
    class Meta:
        model = SubCollection
        fields = ('name', 'code', 'parent_collection', 'description')
    
    def validate(self, data):
        instance = getattr(self, 'instance', None)
        queryset = SubCollection.objects.filter(
            code=data['code'],
            parent_collection=data['parent_collection']
        )
        
        if instance:
            queryset = queryset.exclude(id=instance.id)
        
        if queryset.exists():
            raise serializers.ValidationError(
                {"code": "این کد قبلاً برای زیرمجموعه‌ای در این مجموعه ثبت شده است"}
            )
        return data
    
    def validate_name(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("نام زیرمجموعه باید حداقل ۳ کاراکتر باشد")
        return value
    
    def validate_code(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("کد زیرمجموعه باید حداقل ۲ کاراکتر باشد")
        return value


class SubCollectionDetailSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای جزئیات کامل یک زیرمجموعه (با نقش‌ها، کاربران و سهمیه‌ها)
    """
    parent_collection_name = serializers.CharField(source='parent_collection.name', read_only=True)
    parent_collection_code = serializers.CharField(source='parent_collection.code', read_only=True)
    roles = RoleSimpleSerializer(many=True, read_only=True)
    users = UserSimpleSerializer(many=True, read_only=True)
    quotas = SubCollectionQuotaSerializer(many=True, read_only=True)
    
    class Meta:
        model = SubCollection
        fields = ('id', 'name', 'code', 'parent_collection', 'parent_collection_name',
                  'parent_collection_code', 'description', 'created_at', 'updated_at',
                  'roles', 'users', 'quotas')


# ============================================
# سریالایزر اختصاص کاربر به زیرمجموعه (بدون سهمیه - سهمیه از زیرمجموعه گرفته می‌شود)
# ============================================

class AssignUserToSubCollectionSerializer(serializers.Serializer):
    """
    اختصاص کاربر به زیرمجموعه با تعیین مجموعه، زیرمجموعه و نقش
    
    ورودی:
    - user_id: شناسه کاربر
    - collection_id: شناسه مجموعه
    - sub_collection_id: شناسه زیرمجموعه
    - role_id: شناسه نقش
    """
    user_id = serializers.IntegerField()
    collection_id = serializers.IntegerField()  # اضافه شد
    sub_collection_id = serializers.IntegerField()
    role_id = serializers.IntegerField()
    
    def validate_user_id(self, value):
        try:
            user = User.objects.get(id=value)
            if user.is_active:
                raise serializers.ValidationError("این کاربر قبلاً فعال شده است")
            if user.rejected_at is not None:
                raise serializers.ValidationError("این کاربر قبلاً رد شده است")
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate_collection_id(self, value):
        try:
            collection = Collection.objects.get(id=value)
            self.collection = collection
            return value
        except Collection.DoesNotExist:
            raise serializers.ValidationError("مجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_sub_collection_id(self, value):
        try:
            sub_collection = SubCollection.objects.get(id=value)
            self.sub_collection = sub_collection
            return value
        except SubCollection.DoesNotExist:
            raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_role_id(self, value):
        try:
            role = Role.objects.get(id=value)
            self.role = role
            return value
        except Role.DoesNotExist:
            raise serializers.ValidationError("نقشی با این شناسه وجود ندارد")
    
    def validate(self, data):
        """
        اعتبارسنجی سلسله‌مراتبی:
        1. زیرمجموعه باید به مجموعه انتخاب شده تعلق داشته باشد
        2. نقش باید به زیرمجموعه انتخاب شده تعلق داشته باشد
        """
        collection = self.collection
        sub_collection = self.sub_collection
        role = self.role
        
        # بررسی تعلق زیرمجموعه به مجموعه
        if sub_collection.parent_collection != collection:
            raise serializers.ValidationError(
                f"زیرمجموعه '{sub_collection.name}' به مجموعه '{collection.name}' تعلق ندارد. "
                f"این زیرمجموعه متعلق به مجموعه '{sub_collection.parent_collection.name}' است."
            )
        
        # بررسی تعلق نقش به زیرمجموعه
        if role.sub_collection != sub_collection:
            raise serializers.ValidationError(
                f"نقش '{role.name}' به زیرمجموعه '{sub_collection.name}' تعلق ندارد. "
                f"این نقش متعلق به زیرمجموعه '{role.sub_collection.name}' است."
            )
        
        return data
    
    def save(self):
        user = self.user
        
        # اختصاص اطلاعات به کاربر
        user.collection = self.collection
        user.sub_collection = self.sub_collection
        user.role = self.role
        user.is_active = True
        user.approved_at = timezone.now()
        user.rejected_at = None
        user.rejection_reason = ""
        user.save()
        
        # حذف سهمیه‌های قبلی (اگر وجود داشته)
        UserQuotaUsage.objects.filter(user=user).delete()
        
        # ایجاد رکوردهای مصرف سهمیه برای کاربر بر اساس سهمیه‌های زیرمجموعه
        created_quotas = []
        quotas = SubCollectionQuota.objects.filter(sub_collection=self.sub_collection)
        
        for quota in quotas:
            usage = UserQuotaUsage.objects.create(
                user=user,
                sub_collection_quota=quota,
                used_count=0
            )
            created_quotas.append({
                'service': usage.service_display,
                'action': usage.action_display,
                'total_quota': usage.total_quota
            })
        
        return user, created_quotas


# سریالایزرهای نقش (Role) - کامل
# ============================================

class RoleCreateUpdateSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و ویرایش نقش
    """
    class Meta:
        model = Role
        fields = ('name', 'code', 'sub_collection', 'level', 'description')
    
    def validate(self, data):
        instance = getattr(self, 'instance', None)
        queryset = Role.objects.filter(
            code=data['code'],
            sub_collection=data['sub_collection']
        )
        
        if instance:
            queryset = queryset.exclude(id=instance.id)
        
        if queryset.exists():
            raise serializers.ValidationError(
                {"code": "این کد قبلاً برای نقشی در این زیرمجموعه ثبت شده است"}
            )
        return data
    
    def validate_name(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("نام نقش باید حداقل ۳ کاراکتر باشد")
        return value
    
    def validate_code(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("کد نقش باید حداقل ۲ کاراکتر باشد")
        return value
    
    def validate_level(self, value):
        if value < 1:
            raise serializers.ValidationError("سطح دسترسی باید حداقل ۱ باشد")
        return value


class RoleDetailSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای جزئیات کامل یک نقش (با کاربران)
    """
    sub_collection_name = serializers.CharField(source='sub_collection.name', read_only=True)
    sub_collection_code = serializers.CharField(source='sub_collection.code', read_only=True)
    users = UserSimpleSerializer(many=True, read_only=True)
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Role
        fields = ('id', 'name', 'code', 'sub_collection', 'sub_collection_name',
                  'sub_collection_code', 'level', 'description', 'created_at', 
                  'updated_at', 'users', 'users_count')
    
    def get_users_count(self, obj):
        return obj.users.count()