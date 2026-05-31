from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404

# همه ایمپورت‌ها در بالای فایل
from .models import (
    Collection, SubCollection, Role, 
    SubCollectionQuota, User, UserQuotaUsage
)
from .serializers import *


# ============================================
# ویوهای احراز هویت و ثبت‌نام
# ============================================

class RegisterView(generics.CreateAPIView):
    """
    ثبت‌نام کاربر جدید
    
    POST /api/register/
    
    Body:
    {
        "username": "alireza",
        "phone": "09123456789",
        "email": "alireza@example.com",
        "password": "StrongPass@123"
    }
    """
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    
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


class LoginView(APIView):
    """
    ورود کاربر و دریافت توکن JWT به همراه اطلاعات دسترسی‌ها
    
    POST /api/login/
    
    Body:
    {
        "username": "alireza",
        "password": "StrongPass@123"
    }
    
    Response:
    {
        "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
        "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
        "user": {
            "id": 1,
            "username": "alireza",
            "phone": "09123456789",
            "email": "alireza@example.com",
            "collection_name": "فنی و مهندسی",
            "sub_collection_name": "توسعه نرم‌افزار",
            "role_name": "توسعه‌دهنده ارشد",
            "role_level": 1,
            "quotas": [...]
        }
    }
    """
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response({
                "error": "نام کاربری و رمز عبور الزامی است"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({
                "error": "نام کاربری یا رمز عبور اشتباه است"
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        if not user.is_active:
            if user.rejected_at:
                return Response({
                    "error": "حساب کاربری شما رد شده است",
                    "reason": user.rejection_reason
                }, status=status.HTTP_403_FORBIDDEN)
            return Response({
                "error": "حساب کاربری شما هنوز توسط ادمین تایید نشده است"
            }, status=status.HTTP_403_FORBIDDEN)
        
        user = authenticate(username=username, password=password)
        
        if user is not None:
            refresh = RefreshToken.for_user(user)
            
            # اضافه کردن اطلاعات دسترسی‌های کاربر
            permissions_serializer = UserPermissionsSerializer(user)
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': permissions_serializer.data
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "error": "نام کاربری یا رمز عبور اشتباه است"
            }, status=status.HTTP_401_UNAUTHORIZED)


# ============================================
# ویوهای مدیریت کاربران (فقط ادمین)
# ============================================

class UserListView(generics.ListAPIView):
    """
    نمایش لیست تمام کاربران (فقط ادمین)
    
    GET /api/users/
    """
    queryset = User.objects.all().order_by('-requested_at')
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAdminUser]


class PendingUserListView(generics.ListAPIView):
    """
    نمایش لیست کاربرانی که در انتظار تایید هستند (فقط ادمین)
    
    GET /api/users/pending/
    """
    serializer_class = PendingUserSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return User.objects.filter(is_active=False, approved_at__isnull=True, rejected_at__isnull=True)


class UserApproveWithRoleView(APIView):
    """
    تایید کاربر توسط ادمین با تعیین مجموعه، زیرمجموعه و نقش
    (سهمیه به صورت خودکار از زیرمجموعه گرفته می‌شود)
    
    POST /api/users/approve-with-role/
    
    Body:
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


class RejectUserView(APIView):
    """
    رد درخواست کاربر توسط ادمین
    
    POST /api/users/reject/
    
    Body:
    {
        "user_id": 1,
        "reason": "مدارک ناقص است"
    }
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
                    "is_active": user.is_active,
                    "rejected_at": user.rejected_at,
                    "reason": user.rejection_reason
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AssignRoleView(APIView):
    """
    تغییر مجموعه، زیرمجموعه و نقش کاربر توسط ادمین
    
    POST /api/users/assign-role/
    
    Body:
    {
        "user_id": 1,
        "collection_id": 1,
        "sub_collection_id": 1,
        "role_id": 1
    }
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


class UserRoleView(APIView):
    """
    مشاهده نقش و اطلاعات سازمانی یک کاربر (فقط ادمین)
    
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
                "is_rejected": user.is_rejected(),
                "rejection_reason": user.rejection_reason,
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
                "rejected_at": user.rejected_at,
            }
        })


# ============================================
# ویوهای پروفایل کاربر (خود کاربر)
# ============================================

class UserDetailView(generics.RetrieveUpdateAPIView):
    """
    مشاهده و ویرایش پروفایل کاربر خود
    
    GET /api/users/me/
    PUT /api/users/me/
    """
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user


# ============================================
# ویوهای تغییر رمز عبور
# ============================================

class ChangePasswordView(APIView):
    """
    تغییر رمز عبور کاربر خود (با رمز قبلی)
    
    POST /api/change-password/
    
    Body:
    {
        "old_password": "OldPass@123",
        "new_password": "NewPass@456",
        "confirm_password": "NewPass@456"
    }
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "رمز عبور با موفقیت تغییر کرد"
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminChangePasswordView(APIView):
    """
    تغییر رمز عبور کاربر توسط ادمین (بدون نیاز به رمز قبلی)
    
    POST /api/admin/change-password/
    
    Body:
    {
        "user_id": 2,
        "new_password": "NewPass@123",
        "confirm_password": "NewPass@123"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    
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
# ویوهای سهمیه (Quota)
# ============================================

class MyQuotaListView(generics.ListAPIView):
    """
    نمایش تمام سهمیه‌های کاربر جاری
    
    GET /api/my-quotas/
    """
    serializer_class = UserQuotaUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return UserQuotaUsage.objects.filter(user=self.request.user)


class UseQuotaView(APIView):
    """
    مصرف سهمیه برای یک عملیات
    
    POST /api/use-quota/
    
    Body:
    {
        "service": "instagram",
        "action": "read_comments",
        "count": 5
    }
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = UseQuotaSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        service = serializer.validated_data['service']
        action = serializer.validated_data['action']
        count = serializer.validated_data['count']
        
        # بررسی اینکه کاربر زیرمجموعه دارد
        if not request.user.sub_collection:
            return Response({
                "error": "شما به هیچ زیرمجموعه‌ای اختصاص داده نشده‌اید"
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            # پیدا کردن سهمیه مربوطه در زیرمجموعه کاربر
            sub_collection_quota = SubCollectionQuota.objects.get(
                sub_collection=request.user.sub_collection,
                service=service,
                action=action
            )
            
            # پیدا کردن یا ایجاد رکورد مصرف کاربر
            usage, created = UserQuotaUsage.objects.get_or_create(
                user=request.user,
                sub_collection_quota=sub_collection_quota,
                defaults={'used_count': 0}
            )
            
            # بررسی و مصرف
            if not usage.can_use(count):
                return Response({
                    "success": False,
                    "error": f"سهمیه {usage.action_display} در {usage.service_display} تمام شده است",
                    "total_quota": usage.total_quota,
                    "used_quota": usage.used_count,
                    "remaining": usage.remaining_quota
                }, status=status.HTTP_403_FORBIDDEN)
            
            remaining = usage.use(count)
            
            return Response({
                "success": True,
                "message": f"{count} بار از سهمیه {usage.action_display} استفاده شد",
                "service": service,
                "action": action,
                "count_used": count,
                "total_quota": usage.total_quota,
                "used_quota": usage.used_count,
                "remaining": remaining,
                "usage_percentage": usage.usage_percentage
            }, status=status.HTTP_200_OK)
            
        except SubCollectionQuota.DoesNotExist:
            return Response({
                "error": f"سهمیه‌ای برای {service} - {action} در زیرمجموعه شما تعریف نشده است"
            }, status=status.HTTP_404_NOT_FOUND)


# ============================================
# ویوهای مدیریت سهمیه زیرمجموعه (فقط ادمین)
# ============================================

class SubCollectionQuotaListView(generics.ListAPIView):
    """
    نمایش سهمیه‌های یک زیرمجموعه (فقط ادمین)
    
    GET /api/admin/subcollections/<pk>/quotas/
    """
    serializer_class = SubCollectionQuotaSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        sub_collection_id = self.kwargs.get('pk')
        return SubCollectionQuota.objects.filter(sub_collection_id=sub_collection_id)


class SetSubCollectionQuotaView(APIView):
    """
    تنظیم سهمیه برای یک زیرمجموعه (فقط ادمین)
    
    POST /api/admin/subcollections/quotas/set/
    
    Body:
    {
        "sub_collection_id": 1,
        "service": "instagram",
        "action": "read_comments",
        "total_quota": 1000
    }
    """
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        serializer = SetSubCollectionQuotaSerializer(data=request.data)
        
        if serializer.is_valid():
            quota, created = serializer.save()
            
            return Response({
                "message": "سهمیه با موفقیت تنظیم شد" if not created else "سهمیه جدید ایجاد شد",
                "quota": SubCollectionQuotaSerializer(quota).data
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ResetUserQuotaUsageView(APIView):
    """
    بازنشانی مصرف سهمیه یک کاربر (فقط ادمین)
    
    POST /api/admin/users/reset-quota/
    
    Body:
    {
        "user_id": 2,
        "service": "instagram",
        "action": "read_comments"
    }
    """
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request):
        user_id = request.data.get('user_id')
        service = request.data.get('service')
        action = request.data.get('action')
        
        if not user_id or not service or not action:
            return Response({
                "error": "user_id, service, action الزامی هستند"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({"error": "کاربر یافت نشد"}, status=status.HTTP_404_NOT_FOUND)
        
        try:
            sub_collection_quota = SubCollectionQuota.objects.get(
                sub_collection=user.sub_collection,
                service=service,
                action=action
            )
            
            usage = UserQuotaUsage.objects.get(
                user=user,
                sub_collection_quota=sub_collection_quota
            )
            
            usage.reset_usage()
            
            return Response({
                "message": f"مصرف سهمیه کاربر {user.username} با موفقیت بازنشانی شد",
                "quota": UserQuotaUsageSerializer(usage).data
            }, status=status.HTTP_200_OK)
            
        except SubCollectionQuota.DoesNotExist:
            return Response({"error": "سهمیه مورد نظر یافت نشد"}, status=status.HTTP_404_NOT_FOUND)
        except UserQuotaUsage.DoesNotExist:
            return Response({"error": "رکورد مصرفی برای این کاربر یافت نشد"}, status=status.HTTP_404_NOT_FOUND)


# ============================================
# ویوهای مدیریت مجموعه (Collection) - CRUD کامل
# ============================================

class CollectionListView(generics.ListAPIView):
    """لیست همه مجموعه‌ها (فقط ادمین)"""
    queryset = Collection.objects.all()
    serializer_class = CollectionSerializer
    permission_classes = [permissions.IsAdminUser]


class CollectionCreateView(generics.CreateAPIView):
    """ایجاد مجموعه جدید (فقط ادمین)"""
    queryset = Collection.objects.all()
    serializer_class = CollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        collection = serializer.save()
        
        return Response({
            "message": f"مجموعه {collection.name} با موفقیت ایجاد شد",
            "collection": CollectionSerializer(collection).data
        }, status=status.HTTP_201_CREATED)


class CollectionDetailView(generics.RetrieveAPIView):
    """جزئیات یک مجموعه (فقط ادمین)"""
    queryset = Collection.objects.all()
    serializer_class = CollectionDetailSerializer
    permission_classes = [permissions.IsAdminUser]


class CollectionUpdateView(generics.UpdateAPIView):
    """ویرایش مجموعه (فقط ادمین)"""
    queryset = Collection.objects.all()
    serializer_class = CollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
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
    """حذف مجموعه (فقط ادمین)"""
    queryset = Collection.objects.all()
    permission_classes = [permissions.IsAdminUser]
    
    def destroy(self, request, *args, **kwargs):
        collection = self.get_object()
        collection_name = collection.name
        
        # بررسی وجود زیرمجموعه
        if collection.subcollections.exists():
            return Response({
                "error": f"مجموعه {collection_name} دارای زیرمجموعه می‌باشد. ابتدا زیرمجموعه‌ها را حذف کنید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        collection.delete()
        
        return Response({
            "message": f"مجموعه {collection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)


# ============================================
# ویوهای مدیریت زیرمجموعه (SubCollection) - CRUD کامل
# ============================================

class SubCollectionListView(generics.ListAPIView):
    """لیست زیرمجموعه‌ها (فقط ادمین) - قابل فیلتر با collection_id"""
    serializer_class = SubCollectionSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        queryset = SubCollection.objects.all()
        collection_id = self.request.query_params.get('collection_id')
        if collection_id:
            queryset = queryset.filter(parent_collection_id=collection_id)
        return queryset


class SubCollectionCreateView(generics.CreateAPIView):
    """ایجاد زیرمجموعه جدید (فقط ادمین)"""
    queryset = SubCollection.objects.all()
    serializer_class = SubCollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subcollection = serializer.save()
        
        return Response({
            "message": f"زیرمجموعه {subcollection.name} با موفقیت ایجاد شد",
            "subcollection": SubCollectionSerializer(subcollection).data
        }, status=status.HTTP_201_CREATED)


class SubCollectionDetailView(generics.RetrieveAPIView):
    """جزئیات یک زیرمجموعه (فقط ادمین)"""
    queryset = SubCollection.objects.all()
    serializer_class = SubCollectionDetailSerializer
    permission_classes = [permissions.IsAdminUser]


class SubCollectionUpdateView(generics.UpdateAPIView):
    """ویرایش زیرمجموعه (فقط ادمین)"""
    queryset = SubCollection.objects.all()
    serializer_class = SubCollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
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
    """حذف زیرمجموعه (فقط ادمین)"""
    queryset = SubCollection.objects.all()
    permission_classes = [permissions.IsAdminUser]
    
    def destroy(self, request, *args, **kwargs):
        subcollection = self.get_object()
        subcollection_name = subcollection.name
        
        # بررسی وجود نقش
        if subcollection.roles.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای نقش می‌باشد. ابتدا نقش‌ها را حذف کنید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # بررسی وجود کاربر
        if subcollection.users.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای کاربر می‌باشد. ابتدا کاربران را انتقال دهید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # حذف سهمیه‌های زیرمجموعه
        subcollection.quotas.all().delete()
        
        subcollection.delete()
        
        return Response({
            "message": f"زیرمجموعه {subcollection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)


# ============================================
# ویو اختصاص کاربر به زیرمجموعه (بدون سهمیه - سهمیه از زیرمجموعه گرفته می‌شود)
# ============================================

class AssignUserToSubCollectionView(APIView):
    """
    اختصاص کاربر به زیرمجموعه (فقط ادمین)
    سهمیه کاربر به صورت خودکار از سهمیه‌های زیرمجموعه گرفته می‌شود
    
    POST /api/subcollections/assign-user/
    
    Body:
    {
        "user_id": 5,
        "sub_collection_id": 1,
        "role_id": 3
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
    
# ============================================
# ویوهای مدیریت نقش (Role) - CRUD کامل
# ============================================

class RoleListView(generics.ListAPIView):
    """
    لیست همه نقش‌ها (فقط ادمین)
    قابل فیلتر با sub_collection_id
    
    GET /api/admin/roles/?sub_collection_id=1
    """
    serializer_class = RoleSimpleSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        queryset = Role.objects.all()
        sub_collection_id = self.request.query_params.get('sub_collection_id')
        if sub_collection_id:
            queryset = queryset.filter(sub_collection_id=sub_collection_id)
        return queryset


class RoleCreateView(generics.CreateAPIView):
    """
    ایجاد نقش جدید (فقط ادمین)
    
    POST /api/admin/roles/create/
    
    Body:
    {
        "name": "توسعه‌دهنده ارشد",
        "code": "SENIOR_DEV",
        "sub_collection": 1,
        "level": 1,
        "description": "توسعه‌دهنده با 5 سال سابقه"
    }
    """
    queryset = Role.objects.all()
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        
        return Response({
            "message": f"نقش {role.name} با موفقیت ایجاد شد",
            "role": RoleSimpleSerializer(role).data
        }, status=status.HTTP_201_CREATED)


class RoleDetailView(generics.RetrieveAPIView):
    """
    جزئیات یک نقش (فقط ادمین)
    
    GET /api/admin/roles/<id>/
    """
    queryset = Role.objects.all()
    serializer_class = RoleDetailSerializer
    permission_classes = [permissions.IsAdminUser]


class RoleUpdateView(generics.UpdateAPIView):
    """
    ویرایش نقش (فقط ادمین)
    
    PUT /api/admin/roles/<id>/update/
    
    Body:
    {
        "name": "نام جدید",
        "code": "CODE_NEW",
        "level": 2,
        "description": "توضیحات جدید"
    }
    """
    queryset = Role.objects.all()
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        
        return Response({
            "message": f"نقش {role.name} با موفقیت ویرایش شد",
            "role": RoleSimpleSerializer(role).data
        }, status=status.HTTP_200_OK)


class RoleDeleteView(generics.DestroyAPIView):
    """
    حذف نقش (فقط ادمین)
    
    DELETE /api/admin/roles/<id>/delete/
    """
    queryset = Role.objects.all()
    permission_classes = [permissions.IsAdminUser]
    
    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        role_name = role.name
        
        # بررسی اینکه کاربری با این نقش وجود نداشته باشد
        if role.users.exists():
            return Response({
                "error": f"نقش {role_name} به کاربر(انی) اختصاص دارد. ابتدا نقش کاربران را تغییر دهید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        role.delete()
        
        return Response({
            "message": f"نقش {role_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)