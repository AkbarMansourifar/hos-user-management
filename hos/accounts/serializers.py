from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.validators import MinLengthValidator
from .models import *
from django.utils import timezone


# سریالایزر مرحله اول: ثبت‌نام (ثبت درخواست)
class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'} #برای فرانت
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
    
    def create(self, validate_data):
        user = User.objects.create_user(
            username=validate_data['username'],
            phone=validate_data['phone'],
            email=validate_data['email'],
            password=validate_data['password'],
            is_active=False #کاربر غیرفعال ساخته میشه

        )
        return user

 # سریالایزر برای نمایش اطلاعات کاربر (برای ادمین)   
class UserListSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id', 'username', 'phone', 'email',
            'is_active', 'requested_at', 'approved_at',
            'date_joined', 'status'
        )



    def get_status(self, obj):

        """
        وضعیت کاربر رو به صورت متن برمیگردونه
        SerializerMethodField یه متد get_<field_name> صدا میزنه
        """
         
        if obj.is_active:
            return "تایید شده"
        elif obj.approved_at is None:
            return "در انتظار تایید"
        else:
            return  "رد شده"
        
  # سریالایزر برای تایید کاربر توسط ادمین  
class UserApproveSerializer(serializers.Serializer):
    """
    این یه Serializer ساده (نه ModelSerializer) برای تایید کاربر هست
    چون به مدل خاصی متصل نیست
    
    ورودی: user_id و is_approved
    """
    
    user_id = serializers.IntegerField()
    is_approved = serializers.BooleanField(default=True)
    
    def validate_user_id(self, value):
        """
        بررسی می‌کنیم کاربر با این ID وجود داشته باشه
        """
        try:
            user = User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
        
        # ذخیره user در self برای استفاده در متد save
        self.user = user
        return value
    
    def save(self):
        """
        تایید یا رد کاربر بر اساس is_approved
        """
        user = self.user
        is_approved = self.validated_data['is_approved']
        
        if is_approved:
            # تایید کاربر
            user.is_active = True
            user.approved_at = timezone.now()
            user.save()
        else:
            # رد کاربر: می‌تونیم حذفش کنیم یا یه فیلد rejected بذاریم
            # اینجا فقط غیرفعال می‌کنیم
            user.is_active = False
            user.save()
        
        return user


# سریالایزر برای تغییر وضعیت فعال/غیرفعال

class UserStatusSerializer(serializers.ModelSerializer):
    """
    برای فعال/غیرفعال کردن کاربر توسط ادمین
    """
    
    class Meta:
        model = User
        fields = ('id', 'is_active')
    
    def update(self, instance, validated_data):
        """
        override متد update برای ثبت زمان تایید
        """
        old_status = instance.is_active
        new_status = validated_data.get('is_active', old_status)
        
        # اگر از غیرفعال به فعال تغییر کرد، زمان تایید رو ثبت کن
        if not old_status and new_status:
            validated_data['approved_at'] = timezone.now()
        
        return super().update(instance, validated_data)
    

# ============================================
# سریالایزر تایید کاربر با نقش و سهمیه
# ============================================

class UserApproveWithRoleSerializer(serializers.Serializer):
    """
    تایید کاربر با تعیین مجموعه، زیرمجموعه، نقش و سهمیه‌ها
    """
    
    # اطلاعات پایه
    user_id = serializers.IntegerField()
    collection_id = serializers.IntegerField()
    sub_collection_id = serializers.IntegerField()
    role_id = serializers.IntegerField()
    is_approved = serializers.BooleanField(default=True)
    
      # سهمیه اینستاگرام (فقط مورد نیاز)
    insta_read_comments = serializers.IntegerField(default=0, help_text="تعداد کامنت قابل خواندن")
    insta_read_followers = serializers.IntegerField(default=0, help_text="تعداد فالوور قابل مشاهده")
    insta_read_following = serializers.IntegerField(default=0, help_text="تعداد دنبال‌شونده قابل مشاهده")
    
    # سهمیه تلگرام (فقط مورد نیاز)
    tg_read_messages = serializers.IntegerField(default=0, help_text="تعداد پیام قابل خواندن")
    def validate_user_id(self, value):
        from .models import User
        try:
            user = User.objects.get(id=value)
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate_collection_id(self, value):
        from .models import Collection
        try:
            return Collection.objects.get(id=value)
        except Collection.DoesNotExist:
            raise serializers.ValidationError("مجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_sub_collection_id(self, value):
        from .models import SubCollection
        try:
            return SubCollection.objects.get(id=value)
        except SubCollection.DoesNotExist:
            raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_role_id(self, value):
        from .models import Role
        try:
            return Role.objects.get(id=value)
        except Role.DoesNotExist:
            raise serializers.ValidationError("نقشی با این شناسه وجود ندارد")
    
    def validate(self, data):
        # بررسی کن که زیرمجموعه متعلق به مجموعه انتخاب شده باشد
        if data['sub_collection_id'].parent_collection != data['collection_id']:
            raise serializers.ValidationError(
                "زیرمجموعه انتخاب شده به مجموعه مادر مشخص شده تعلق ندارد"
            )
        
        # بررسی کن که نقش متعلق به زیرمجموعه انتخاب شده باشد
        if data['role_id'].sub_collection != data['sub_collection_id']:
            raise serializers.ValidationError(
                "نقش انتخاب شده به زیرمجموعه مشخص شده تعلق ندارد"
            )
        
        return data
    
    def save(self):
        from .models import UserQuota
        from django.utils import timezone
    
        user = self.user
        user.collection = self.validated_data['collection_id']
        user.sub_collection = self.validated_data['sub_collection_id']
        user.role = self.validated_data['role_id']
    
        if self.validated_data['is_approved']:
            user.is_active = True
            user.approved_at = timezone.now()
    
        user.save()
        # ========================================
        # ایجاد سهمیه برای کاربر بر اساس مقادیر وارد شده
        # ========================================
        
        # سهمیه‌های اینستاگرام
        insta_quotas = [
            ('instagram', 'read_comments', self.validated_data.get('insta_read_comments', 0)),
            ('instagram', 'read_followers', self.validated_data.get('insta_read_followers', 0)),
            ('instagram', 'read_following', self.validated_data.get('insta_read_following', 0)),
        ]
        
        # سهمیه‌های تلگرام
        tg_quotas = [
            ('telegram', 'read_messages', self.validated_data.get('tg_read_messages', 0)),
        ]
        
        # ذخیره سهمیه‌ها
        all_quotas = insta_quotas + tg_quotas
        
        for service, action, total_quota in all_quotas:
            if total_quota > 0:  # فقط اگه مقدار مثبت داره، سهمیه ایجاد کن
                UserQuota.objects.update_or_create(
                    user=user,
                    service=service,
                    action=action,
                    defaults={
                        'total_quota': total_quota,
                        'used_quota': 0
                    }
                )
        
        return user


# ============================================
# سریالایزر تغییر رمز عبور
# ============================================

class ChangePasswordSerializer(serializers.Serializer):
    """
    سریالایزر برای تغییر رمز عبور کاربر
    
    ورودی:
    - old_password: رمز فعلی
    - new_password: رمز جدید
    - confirm_password: تکرار رمز جدید
    """
    
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)
    
    def validate_old_password(self, value):
        """بررسی رمز فعلی کاربر"""
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("رمز عبور فعلی اشتباه است")
        return value
    
    def validate(self, data):
        """بررسی مطابقت رمز جدید و تکرار آن"""
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "رمز عبور جدید و تکرار آن مطابقت ندارند"})
        
        # جلوگیری از تنظیم رمز تکراری با رمز قبلی
        if data['new_password'] == data['old_password']:
            raise serializers.ValidationError({"new_password": "رمز عبور جدید نمی‌تواند با رمز قبلی یکسان باشد"})
        
        return data
    
    def save(self):
        """تغییر رمز عبور کاربر"""
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user
    
# ============================================
# سریالایزر تغییر رمز عبور توسط ادمین
# ============================================

class AdminChangePasswordSerializer(serializers.Serializer):
    """
    سریالایزر برای تغییر رمز عبور کاربر توسط ادمین
    
    ورودی:
    - user_id: شناسه کاربر
    - new_password: رمز جدید
    - confirm_password: تکرار رمز جدید
    """
    
    user_id = serializers.IntegerField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True, required=True)
    
    def validate_user_id(self, value):
        """بررسی وجود کاربر"""
        try:
            user = User.objects.get(id=value)
            self.target_user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate(self, data):
        """بررسی مطابقت رمز جدید و تکرار آن"""
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({"confirm_password": "رمز عبور جدید و تکرار آن مطابقت ندارند"})
        return data
    
    def save(self):
        """تغییر رمز عبور کاربر هدف"""
        user = self.target_user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user
    

# ============================================
# سریالایزر رد درخواست کاربر
# ============================================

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
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def save(self):
        user = self.user
        user.is_active = False
        user.approved_at = None
        # می‌توانید یک فیلد rejected_at و rejection_reason هم اضافه کنید
        user.save()
        return user
    

# ============================================
# سریالایزر لیست کاربران در انتظار تایید
# ============================================

class PendingUserSerializer(serializers.ModelSerializer):
    """
    نمایش اطلاعات کاربران در انتظار تایید
    """
    class Meta:
        model = User
        fields = ('id', 'username', 'phone', 'email', 'requested_at', 'date_joined')



# ============================================
# سریالایزر تغییر نقش کاربر
# ============================================

class AssignRoleSerializer(serializers.Serializer):
    """
    تغییر مجموعه، زیرمجموعه و نقش کاربر توسط ادمین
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
        from .models import Collection
        if value:
            try:
                return Collection.objects.get(id=value)
            except Collection.DoesNotExist:
                raise serializers.ValidationError("مجموعه‌ای با این شناسه وجود ندارد")
        return None
    
    def validate_sub_collection_id(self, value):
        from .models import SubCollection
        if value:
            try:
                return SubCollection.objects.get(id=value)
            except SubCollection.DoesNotExist:
                raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
        return None
    
    def validate_role_id(self, value):
        from .models import Role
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
        
        if 'collection_id' in self.validated_data:
            user.collection = self.validated_data['collection_id']
        
        if 'sub_collection_id' in self.validated_data:
            user.sub_collection = self.validated_data['sub_collection_id']
        
        if 'role_id' in self.validated_data:
            user.role = self.validated_data['role_id']
        
        user.save()
        return user
    

# ============================================
# سریالایزر سهمیه کاربر
# ============================================

class UserQuotaSerializer(serializers.ModelSerializer):
    service_display = serializers.CharField(source='get_service_display', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    class Meta:
        from .models import UserQuota
        model = UserQuota
        fields = (
            'id', 'service', 'service_display', 
            'action', 'action_display', 
            'total_quota', 'used_quota', 'remaining_quota', 
            'usage_percentage'
        )


# ============================================
# سریالایزرهای مجموعه (Collection) - کامل
# ============================================

class CollectionSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و لیست مجموعه‌ها
    """
    subcollections_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        from .models import Collection
        model = Collection
        fields = ('id', 'name', 'code', 'description', 'created_at', 
                  'subcollections_count', 'users_count')
        read_only_fields = ('id', 'created_at')
    
    def get_subcollections_count(self, obj):
        return obj.subcollections.count()
    
    def get_users_count(self, obj):
        return obj.users.count()


class CollectionCreateUpdateSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و ویرایش مجموعه
    """
    class Meta:
        from .models import Collection
        model = Collection
        fields = ('name', 'code', 'description')
    
    def validate_name(self, value):
        if Collection.objects.filter(name=value).exists():
            raise serializers.ValidationError("مجموعه‌ای با این نام قبلاً ثبت شده است")
        return value
    
    def validate_code(self, value):
        if Collection.objects.filter(code=value).exists():
            raise serializers.ValidationError("مجموعه‌ای با این کد قبلاً ثبت شده است")
        return value


class CollectionDetailSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای جزئیات کامل یک مجموعه (با زیرمجموعه‌ها و کاربران)
    """
    subcollections = serializers.SerializerMethodField()
    users = serializers.SerializerMethodField()
    
    class Meta:
        from .models import Collection
        model = Collection
        fields = ('id', 'name', 'code', 'description', 'created_at', 
                  'subcollections', 'users')
    
    def get_subcollections(self, obj):
        from .models import SubCollection
        subcollections = SubCollection.objects.filter(parent_collection=obj)
        return SubCollectionSimpleSerializer(subcollections, many=True).data
    
    def get_users(self, obj):
        from .models import User
        users = User.objects.filter(collection=obj)
        return UserSimpleSerializer(users, many=True).data


class SubCollectionSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای زیرمجموعه"""
    class Meta:
        from .models import SubCollection
        model = SubCollection
        fields = ('id', 'name', 'code')


class UserSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای کاربر"""
    class Meta:
        from .models import User
        model = User
        fields = ('id', 'username', 'phone', 'email', 'is_active')


# ============================================
# سریالایزرهای زیرمجموعه (SubCollection) - کامل
# ============================================

class SubCollectionSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای لیست زیرمجموعه‌ها
    """
    parent_collection_name = serializers.CharField(source='parent_collection.name', read_only=True)
    roles_count = serializers.SerializerMethodField()
    users_count = serializers.SerializerMethodField()
    
    class Meta:
        from .models import SubCollection
        model = SubCollection
        fields = ('id', 'name', 'code', 'parent_collection', 'parent_collection_name', 
                  'description', 'created_at', 'roles_count', 'users_count')
        read_only_fields = ('id', 'created_at')
    
    def get_roles_count(self, obj):
        return obj.roles.count()
    
    def get_users_count(self, obj):
        return obj.users.count()


class SubCollectionCreateUpdateSerializer(serializers.ModelSerializer):
    """
    سریالایزر برای ایجاد و ویرایش زیرمجموعه
    """
    class Meta:
        from .models import SubCollection
        model = SubCollection
        fields = ('name', 'code', 'parent_collection', 'description')
    
    def validate(self, data):
        from .models import SubCollection
        # بررسی کن کد زیرمجموعه در همان مجموعه تکراری نباشد
        if SubCollection.objects.filter(
            code=data['code'], 
            parent_collection=data['parent_collection']
        ).exists():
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
    سریالایزر برای جزئیات کامل یک زیرمجموعه (با نقش‌ها و کاربران)
    """
    parent_collection_name = serializers.CharField(source='parent_collection.name', read_only=True)
    parent_collection_code = serializers.CharField(source='parent_collection.code', read_only=True)
    roles = serializers.SerializerMethodField()
    users = serializers.SerializerMethodField()
    
    class Meta:
        from .models import SubCollection
        model = SubCollection
        fields = ('id', 'name', 'code', 'parent_collection', 'parent_collection_name',
                  'parent_collection_code', 'description', 'created_at', 'roles', 'users')
    
    def get_roles(self, obj):
        from .models import Role
        roles = Role.objects.filter(sub_collection=obj)
        return RoleSimpleSerializer(roles, many=True).data
    
    def get_users(self, obj):
        from .models import User
        users = User.objects.filter(sub_collection=obj)
        return UserSimpleSerializer(users, many=True).data


class RoleSimpleSerializer(serializers.ModelSerializer):
    """سریالایزر ساده برای نقش"""
    class Meta:
        from .models import Role
        model = Role
        fields = ('id', 'name', 'code', 'level')

# ============================================
# سریالایزر اختصاص کاربر به زیرمجموعه با سهمیه
# ============================================

class AssignUserToSubCollectionSerializer(serializers.Serializer):
    """
    اختصاص کاربر به زیرمجموعه با تعیین سهمیه
    
    ورودی:
    - user_id: شناسه کاربر
    - sub_collection_id: شناسه زیرمجموعه
    - role_id: شناسه نقش
    - سهمیه‌های اینستاگرام (اختیاری)
    - سهمیه‌های تلگرام (اختیاری)
    """
    
    # اطلاعات پایه
    user_id = serializers.IntegerField()
    sub_collection_id = serializers.IntegerField()
    role_id = serializers.IntegerField()
    
    # سهمیه اینستاگرام (اختیاری)
    insta_read_comments = serializers.IntegerField(default=0, required=False)
    insta_read_followers = serializers.IntegerField(default=0, required=False)
    insta_read_following = serializers.IntegerField(default=0, required=False)
    
    # سهمیه تلگرام (اختیاری)
    tg_read_messages = serializers.IntegerField(default=0, required=False)
    
    def validate_user_id(self, value):
        from .models import User
        try:
            user = User.objects.get(id=value)
            self.user = user
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("کاربری با این شناسه وجود ندارد")
    
    def validate_sub_collection_id(self, value):
        from .models import SubCollection
        try:
            sub_collection = SubCollection.objects.get(id=value)
            self.sub_collection = sub_collection
            return value
        except SubCollection.DoesNotExist:
            raise serializers.ValidationError("زیرمجموعه‌ای با این شناسه وجود ندارد")
    
    def validate_role_id(self, value):
        from .models import Role
        try:
            role = Role.objects.get(id=value)
            # بررسی کن نقش به زیرمجموعه انتخاب شده تعلق دارد
            if role.sub_collection_id != self.sub_collection.id:
                raise serializers.ValidationError(
                    f"نقش '{role.name}' به این زیرمجموعه تعلق ندارد"
                )
            self.role = role
            return value
        except Role.DoesNotExist:
            raise serializers.ValidationError("نقشی با این شناسه وجود ندارد")
    
    def validate(self, data):
        # بررسی کن حداقل یکی از سهمیه‌ها تعیین شده باشد
        quotas = [
            data.get('insta_read_comments', 0),
            data.get('insta_read_followers', 0),
            data.get('insta_read_following', 0),
            data.get('tg_read_messages', 0),
        ]
        
        if sum(quotas) == 0:
            raise serializers.ValidationError(
                "حداقل یکی از سهمیه‌ها باید تعیین شود"
            )
        
        return data
    
    def save(self):
        from .models import UserQuota
        from django.utils import timezone
        
        user = self.user
        
        # به‌روزرسانی اطلاعات کاربر
        user.collection = self.sub_collection.parent_collection
        user.sub_collection = self.sub_collection
        user.role = self.role
        user.is_active = True
        user.approved_at = timezone.now()
        user.save()
        
        # حذف سهمیه‌های قبلی (اگه وجود داشته)
        UserQuota.objects.filter(user=user).delete()
        
        # ایجاد سهمیه‌های جدید
        quotas = [
            ('instagram', 'read_comments', self.validated_data.get('insta_read_comments', 0)),
            ('instagram', 'read_followers', self.validated_data.get('insta_read_followers', 0)),
            ('instagram', 'read_following', self.validated_data.get('insta_read_following', 0)),
            ('telegram', 'read_messages', self.validated_data.get('tg_read_messages', 0)),
        ]
        
        created_quotas = []
        for service, action, total_quota in quotas:
            if total_quota > 0:
                quota = UserQuota.objects.create(
                    user=user,
                    service=service,
                    action=action,
                    total_quota=total_quota,
                    used_quota=0
                )
                created_quotas.append({
                    'service': quota.get_service_display(),
                    'action': quota.get_action_display(),
                    'total_quota': quota.total_quota
                })
        
        return user, created_quotas
    
