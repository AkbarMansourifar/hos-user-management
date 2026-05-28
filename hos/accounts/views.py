from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import *
from .serializers import *



# ویو ثبت‌نام کاربر (مرحله اول)

class RegisterView(generics.CreateAPIView):
    """
    ثبت‌نام کاربر جدید
    
    POST /api/register/
    
    """
    
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]  # هرکسی می‌تونه ثبت‌نام کنه
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            
            return Response({
                "message": "درخواست ثبت‌نام شما با موفقیت ثبت شد. پس از تایید ادمین می‌توانید وارد شوید.",
                "user": {
                    "username": user.username,
                    "phone": user.phone,
                    "email": user.email,
                }
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ویو ورود کاربر (Login) و دریافت توکن

class LoginView(APIView):
    """
    ورود کاربر و دریافت توکن JWT
    
    POST /api/login/
    
    """
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        # اول بررسی می‌کنیم کاربر وجود داره و فعال هست؟
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({
                "error": "نام کاربری یا رمز عبور اشتباه است"
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        # بررسی می‌کنیم کاربر تایید شده یا نه
        if not user.is_active:
            return Response({
                "error": "حساب کاربری شما هنوز توسط ادمین تایید نشده است"
            }, status=status.HTTP_403_FORBIDDEN)
        
        # احراز هویت با username و password
        user = authenticate(username=username, password=password)
        
        if user is not None:
            # ساخت توکن JWT
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "error": "نام کاربری یا رمز عبور اشتباه است"
            }, status=status.HTTP_401_UNAUTHORIZED)


# ویو لیست کاربران (فقط ادمین)

class UserListView(generics.ListAPIView):
    """
    نمایش لیست تمام کاربران (فقط ادمین)
    
    GET /api/users/
    
    خروجی: لیست کاربران با اطلاعات کامل
    """
    
    queryset = User.objects.all().order_by('-requested_at')
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAdminUser]  # فقط ادمین


# ویو تایید کاربر (فقط ادمین)

class UserApproveView(APIView):
    """
    تایید یا رد کاربر توسط ادمین
    
    POST /api/users/approve/
    
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = UserApproveSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            
            status_text = "تایید" if user.is_active else "رد"
            return Response({
                "message": f"کاربر {user.username} با موفقیت {status_text} شد",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "is_active": user.is_active
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ویو جزئیات کاربر (پروفایل خود کاربر)

class UserDetailView(generics.RetrieveUpdateAPIView):
    """
    مشاهده و ویرایش پروفایل کاربر
    
    GET /api/users/me/   -> اطلاعات خود کاربر
    PUT /api/users/me/   -> ویرایش اطلاعات خود کاربر
    """
    
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAuthenticated]  # هر کاربر لاگین شده
    
    def get_object(self):
        """اطلاعات خود کاربر رو برگردون"""
        return self.request.user
    

class UserApproveWithRoleView(APIView):
    """
    تایید کاربر توسط ادمین با تعیین مجموعه، زیرمجموعه و نقش
    
    POST /api/users/approve-with-role/
    
    ورودی:
    {
        "user_id": 1,
        "collection_id": 1,
        "sub_collection_id": 1,
        "role_id": 1,
        "is_approved": true
    }
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = UserApproveWithRoleSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            
            return Response({
                "message": f"کاربر {user.username} با موفقیت تایید شد",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "is_active": user.is_active,
                    "collection": user.collection.name if user.collection else None,
                    "sub_collection": user.sub_collection.name if user.sub_collection else None,
                    "role": user.role.name if user.role else None,
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class CollectionListView(generics.ListAPIView):
    """لیست همه مجموعه‌ها"""
    queryset = Collection.objects.all()
    serializer_class = serializers.ModelSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_serializer_class(self):
        from .models import Collection
        class SimpleCollectionSerializer(serializers.ModelSerializer):
            class Meta:
                model = Collection
                fields = ['id', 'name', 'code']
        return SimpleCollectionSerializer


class SubCollectionListView(generics.ListAPIView):
    """لیست زیرمجموعه‌های یک مجموعه"""
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        collection_id = self.request.query_params.get('collection_id')
        if collection_id:
            return SubCollection.objects.filter(parent_collection_id=collection_id)
        return SubCollection.objects.all()
    
    def get_serializer_class(self):
        from .models import SubCollection
        class SimpleSubCollectionSerializer(serializers.ModelSerializer):
            class Meta:
                model = SubCollection
                fields = ['id', 'name', 'code', 'parent_collection']
        return SimpleSubCollectionSerializer


class RoleListView(generics.ListAPIView):
    """لیست نقش‌های یک زیرمجموعه"""
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        sub_collection_id = self.request.query_params.get('sub_collection_id')
        if sub_collection_id:
            return Role.objects.filter(sub_collection_id=sub_collection_id)
        return Role.objects.all()
    
    def get_serializer_class(self):
        from .models import Role
        class SimpleRoleSerializer(serializers.ModelSerializer):
            sub_collection_name = serializers.CharField(source='sub_collection.name', read_only=True)
            class Meta:
                model = Role
                fields = ['id', 'name', 'code', 'level', 'sub_collection', 'sub_collection_name']
        return SimpleRoleSerializer
    
# ============================================
# ویو تغییر رمز عبور
# ============================================

class ChangePasswordView(APIView):
    """
    تغییر رمز عبور کاربر احراز هویت شده
    
    POST /api/change-password/
    
    Header:
        Authorization: Bearer <access_token>
    
    Body:
    {
        "old_password": "OldPass@123",
        "new_password": "NewPass@456",
        "confirm_password": "NewPass@456"
    }
    
    Response:
    {
        "message": "رمز عبور با موفقیت تغییر کرد"
    }
    """
    
    permission_classes = [permissions.IsAuthenticated]  # فقط کاربران لاگین شده
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "رمز عبور با موفقیت تغییر کرد"
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

# ============================================
# ویو تغییر رمز عبور توسط ادمین
# ============================================

class AdminChangePasswordView(APIView):
    """
    تغییر رمز عبور کاربر توسط ادمین (بدون نیاز به رمز قبلی)
    
    POST /api/admin/change-password/
    
    Headers:
        Authorization: Bearer <admin_access_token>
    
    Body:
    {
        "user_id": 2,
        "new_password": "NewPass@123",
        "confirm_password": "NewPass@123"
    }
    
    Response:
    {
        "message": "رمز عبور کاربر username با موفقیت تغییر کرد",
        "user": {
            "id": 2,
            "username": "saeed"
        }
    }
    """
    
    permission_classes = [permissions.IsAdminUser]  # فقط ادمین
    
    def post(self, request):
        serializer = AdminChangePasswordSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "message": f"رمز عبور کاربر {user.username} با موفقیت تغییر کرد",
                "user": {
                    "id": user.id,
                    "username": user.username
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============================================
# ویو رد درخواست کاربر
# ============================================

class RejectUserView(APIView):
    """
    رد درخواست کاربر توسط ادمین
    
    POST /api/users/reject/
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = RejectUserSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "message": f"درخواست کاربر {user.username} رد شد",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "is_active": user.is_active
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============================================
# ویو لیست کاربران در انتظار تایید
# ============================================

class PendingUserListView(generics.ListAPIView):
    """
    نمایش لیست کاربرانی که هنوز تایید نشده‌اند
    
    GET /api/users/pending/
    """
    
    serializer_class = PendingUserSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return User.objects.filter(is_active=False, approved_at__isnull=True)
    

# ============================================
# ویو تغییر نقش کاربر
# ============================================

class AssignRoleView(APIView):
    """
    تغییر مجموعه، زیرمجموعه و نقش کاربر توسط ادمین
    
    POST /api/users/assign-role/
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = AssignRoleSerializer(data=request.data)
        
        if serializer.is_valid():
            user = serializer.save()
            return Response({
                "message": f"نقش کاربر {user.username} با موفقیت تغییر کرد",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "collection": user.collection.name if user.collection else None,
                    "sub_collection": user.sub_collection.name if user.sub_collection else None,
                    "role": user.role.name if user.role else None,
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

# ============================================
# ویو مشاهده نقش کاربر
# ============================================

class UserRoleView(APIView):
    """
    مشاهده نقش و اطلاعات سازمانی یک کاربر
    
    GET /api/users/role/?user_id=2
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def get(self, request):
        user_id = request.query_params.get('user_id')
        
        if not user_id:
            return Response({"error": "user_id الزامی است"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "کاربری با این شناسه وجود ندارد"}, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            "user": {
                "id": user.id,
                "username": user.username,
                "phone": user.phone,
                "email": user.email,
                "is_active": user.is_active,
                "collection": {
                    "id": user.collection.id if user.collection else None,
                    "name": user.collection.name if user.collection else None,
                    "code": user.collection.code if user.collection else None,
                } if user.collection else None,
                "sub_collection": {
                    "id": user.sub_collection.id if user.sub_collection else None,
                    "name": user.sub_collection.name if user.sub_collection else None,
                    "code": user.sub_collection.code if user.sub_collection else None,
                } if user.sub_collection else None,
                "role": {
                    "id": user.role.id if user.role else None,
                    "name": user.role.name if user.role else None,
                    "level": user.role.level if user.role else None,
                } if user.role else None,
                "requested_at": user.requested_at,
                "approved_at": user.approved_at,
            }

        })
    

# ============================================
# ویوهای مربوط به سهمیه (Quota)
# ============================================

class MyQuotaListView(generics.ListAPIView):
    """
    نمایش تمام سهمیه‌های کاربر جاری
    
    GET /api/my-quotas/
    """
    
    serializer_class = UserQuotaSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        from .models import UserQuota
        return UserQuota.objects.filter(user=self.request.user)


class UseQuotaView(APIView):
    """
    مصرف سهمیه برای یک عملیات
    
    POST /api/use-quota/
    Body: {"service": "instagram", "action": "read_comments", "count": 5}
    """
    
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        from .models import UserQuota
        
        service = request.data.get('service')
        action = request.data.get('action')
        count = request.data.get('count', 1)
        
        if not service or not action:
            return Response({
                "error": "service و action الزامی هستند"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            quota = UserQuota.objects.get(
                user=request.user,
                service=service,
                action=action
            )
        except UserQuota.DoesNotExist:
            return Response({
                "error": f"سهمیه‌ای برای {service} - {action} تعریف نشده است"
            }, status=status.HTTP_404_NOT_FOUND)
        
        # بررسی و مصرف
        if not quota.can_use(count):
            return Response({
                "success": False,
                "error": f"سهمیه {quota.get_action_display()} در {quota.get_service_display()} تمام شده است",
                "remaining": quota.remaining_quota,
                "total_quota": quota.total_quota,
                "used_quota": quota.used_quota
            }, status=status.HTTP_403_FORBIDDEN)
        
        remaining = quota.use(count)
        
        return Response({
            "success": True,
            "message": f"{count} بار از سهمیه {quota.get_action_display()} استفاده شد",
            "service": service,
            "action": action,
            "count_used": count,
            "total_quota": quota.total_quota,
            "used_quota": quota.used_quota,
            "remaining": remaining,
            "usage_percentage": quota.usage_percentage
        }, status=status.HTTP_200_OK)


class UserQuotaListView(generics.ListAPIView):
    """
    نمایش سهمیه‌های یک کاربر خاص (فقط ادمین)
    
    GET /api/admin/users/quota/?user_id=2
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        from .models import UserQuota
        user_id = self.request.query_params.get('user_id')
        if user_id:
            return UserQuota.objects.filter(user_id=user_id)
        return UserQuota.objects.all()
    
    def get_serializer_class(self):
        return UserQuotaSerializer


class SetUserQuotaView(APIView):
    """
    تنظیم سهمیه برای یک کاربر (فقط ادمین)
    
    POST /api/admin/users/set-quota/
    Body:
    {
        "user_id": 2,
        "service": "instagram",
        "action": "read_comments",
        "total_quota": 1000
    }
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        from .models import User, UserQuota
        
        user_id = request.data.get('user_id')
        service = request.data.get('service')
        action = request.data.get('action')
        total_quota = request.data.get('total_quota', 0)
        
        if not user_id or not service or not action:
            return Response({
                "error": "user_id, service, action الزامی هستند"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "کاربر یافت نشد"}, status=status.HTTP_404_NOT_FOUND)
        
        quota, created = UserQuota.objects.update_or_create(
            user=user,
            service=service,
            action=action,
            defaults={'total_quota': total_quota, 'used_quota': 0}
        )
        
        return Response({
            "message": "سهمیه با موفقیت تنظیم شد" if not created else "سهمیه جدید ایجاد شد",
            "quota": {
                "id": quota.id,
                "service": quota.service,
                "action": quota.action,
                "total_quota": quota.total_quota,
                "used_quota": quota.used_quota,
                "remaining_quota": quota.remaining_quota
            }
        }, status=status.HTTP_200_OK)
    

# ============================================
# ویوهای مجموعه (Collection) - کامل
# ============================================

class CollectionListView(generics.ListAPIView):
    """
    GET: لیست همه مجموعه‌ها (فقط ادمین)
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = CollectionSerializer
    
    def get_queryset(self):
        from .models import Collection
        return Collection.objects.all()


class CollectionCreateView(generics.CreateAPIView):
    """
    POST: ایجاد مجموعه جدید (فقط ادمین)
    
    Body:
    {
        "name": "مجموعه جدید",
        "code": "NEW_CODE",
        "description": "توضیحات"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = CollectionCreateUpdateSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        collection = serializer.save()
        
        return Response({
            "message": f"مجموعه {collection.name} با موفقیت ایجاد شد",
            "collection": CollectionSerializer(collection).data
        }, status=status.HTTP_201_CREATED)


class CollectionDetailView(generics.RetrieveAPIView):
    """
    GET: دریافت جزئیات یک مجموعه (فقط ادمین)
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = CollectionDetailSerializer
    
    def get_queryset(self):
        from .models import Collection
        return Collection.objects.all()


class CollectionUpdateView(generics.UpdateAPIView):
    """
    PUT/PATCH: ویرایش مجموعه (فقط ادمین)
    
    Body:
    {
        "name": "نام جدید",
        "code": "کد جدید",
        "description": "توضیحات جدید"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = CollectionCreateUpdateSerializer
    
    def get_queryset(self):
        from .models import Collection
        return Collection.objects.all()
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        collection = serializer.save()
        
        return Response({
            "message": f"مجموعه {collection.name} با موفقیت ویرایش شد",
            "collection": CollectionSerializer(collection).data
        }, status=status.HTTP_200_OK)


class CollectionDeleteView(generics.DestroyAPIView):
    """
    DELETE: حذف مجموعه (فقط ادمین)
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        from .models import Collection
        return Collection.objects.all()
    
    def destroy(self, request, *args, **kwargs):
        collection = self.get_object()
        collection_name = collection.name
        collection.delete()
        
        return Response({
            "message": f"مجموعه {collection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)
    
# ============================================
# ویوهای زیرمجموعه (SubCollection) - کامل
# ============================================

class SubCollectionListView(generics.ListAPIView):
    """
    GET: لیست همه زیرمجموعه‌ها (فقط ادمین)
    قابل فیلتر با collection_id
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = SubCollectionSerializer
    
    def get_queryset(self):
        from .models import SubCollection
        queryset = SubCollection.objects.all()
        collection_id = self.request.query_params.get('collection_id')
        if collection_id:
            queryset = queryset.filter(parent_collection_id=collection_id)
        return queryset


class SubCollectionCreateView(generics.CreateAPIView):
    """
    POST: ایجاد زیرمجموعه جدید (فقط ادمین)
    
    Body:
    {
        "name": "زیرمجموعه جدید",
        "code": "SUB_CODE",
        "parent_collection": 1,
        "description": "توضیحات"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = SubCollectionCreateUpdateSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subcollection = serializer.save()
        
        return Response({
            "message": f"زیرمجموعه {subcollection.name} با موفقیت ایجاد شد",
            "subcollection": SubCollectionSerializer(subcollection).data
        }, status=status.HTTP_201_CREATED)


class SubCollectionDetailView(generics.RetrieveAPIView):
    """
    GET: دریافت جزئیات یک زیرمجموعه (فقط ادمین)
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = SubCollectionDetailSerializer
    
    def get_queryset(self):
        from .models import SubCollection
        return SubCollection.objects.all()


class SubCollectionUpdateView(generics.UpdateAPIView):
    """
    PUT/PATCH: ویرایش زیرمجموعه (فقط ادمین)
    
    Body:
    {
        "name": "نام جدید",
        "code": "کد جدید",
        "parent_collection": 1,
        "description": "توضیحات جدید"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    serializer_class = SubCollectionCreateUpdateSerializer
    
    def get_queryset(self):
        from .models import SubCollection
        return SubCollection.objects.all()
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        subcollection = serializer.save()
        
        return Response({
            "message": f"زیرمجموعه {subcollection.name} با موفقیت ویرایش شد",
            "subcollection": SubCollectionSerializer(subcollection).data
        }, status=status.HTTP_200_OK)


class SubCollectionDeleteView(generics.DestroyAPIView):
    """
    DELETE: حذف زیرمجموعه (فقط ادمین)
    
    توجه: اگر زیرمجموعه دارای نقش یا کاربر باشد، حذف نمی‌شود
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        from .models import SubCollection
        return SubCollection.objects.all()
    
    def destroy(self, request, *args, **kwargs):
        subcollection = self.get_object()
        subcollection_name = subcollection.name
        
        # بررسی کن زیرمجموعه دارای نقش یا کاربر نباشد
        if subcollection.roles.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای نقش می‌باشد. ابتدا نقش‌ها را حذف کنید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if subcollection.users.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای کاربر می‌باشد. ابتدا کاربران را انتقال دهید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        subcollection.delete()
        
        return Response({
            "message": f"زیرمجموعه {subcollection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)
    

# ============================================
# ویو اختصاص کاربر به زیرمجموعه با سهمیه
# ============================================

class AssignUserToSubCollectionView(APIView):
    """
    اختصاص کاربر به زیرمجموعه با تعیین سهمیه (فقط ادمین)
    
    POST /api/subcollections/assign-user/
    
    Body:
    {
        "user_id": 5,
        "sub_collection_id": 1,
        "role_id": 3,
        "insta_read_comments": 500,
        "insta_read_followers": 200,
        "insta_read_following": 100,
        "tg_read_messages": 1000
    }
    
    Response:
    {
        "message": "کاربر sara با موفقیت به زیرمجموعه توسعه نرم‌افزار اختصاص یافت",
        "user": {
            "id": 5,
            "username": "sara",
            "collection": "فنی و مهندسی",
            "sub_collection": "توسعه نرم‌افزار",
            "role": "توسعه‌دهنده",
            "is_active": true
        },
        "quotas": [
            {"service": "اینستاگرام", "action": "خواندن کامنت", "total_quota": 500},
            {"service": "اینستاگرام", "action": "مشاهده فالوور", "total_quota": 200},
            ...
        ]
    }
    """
    
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = AssignUserToSubCollectionSerializer(data=request.data)
        
        if serializer.is_valid():
            user, created_quotas = serializer.save()
            
            return Response({
                "message": f"کاربر {user.username} با موفقیت به زیرمجموعه {user.sub_collection.name} اختصاص یافت",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "collection": user.collection.name if user.collection else None,
                    "sub_collection": user.sub_collection.name if user.sub_collection else None,
                    "role": user.role.name if user.role else None,
                    "is_active": user.is_active
                },
                "quotas": created_quotas
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    