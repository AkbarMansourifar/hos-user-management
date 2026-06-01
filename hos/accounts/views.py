from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from django.http import Http404
from rest_framework.exceptions import PermissionDenied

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
    """لیست تمام کاربران (فقط ادمین)"""
    queryset = User.objects.all().order_by('-requested_at')
    serializer_class = UserListSerializer
    permission_classes = [permissions.IsAdminUser]


class PendingUserListView(generics.ListAPIView):
    """لیست کاربران در انتظار تایید (فقط ادمین)"""
    serializer_class = PendingUserSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        return User.objects.filter(is_active=False, approved_at__isnull=True, rejected_at__isnull=True)


class UserApproveWithRoleView(APIView):
    """
    تایید کاربر توسط ادمین با تعیین مجموعه (با کد)، زیرمجموعه، نقش و سطح دسترسی
    
    POST /api/admin/users/approve-with-role/
    
    Body:
    {
        "user_id": 1,
        "collection_code": "FANNY",
        "sub_collection_id": 1,
        "role_id": 1,
        "access_level": 3,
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
                    "collection_code": user.collection.code if user.collection else None,
                    "collection_name": user.collection.name if user.collection else None,
                    "sub_collection_code": user.sub_collection.code if user.sub_collection else None,
                    "sub_collection_name": user.sub_collection.name if user.sub_collection else None,
                    "role_code": user.role.code if user.role else None,
                    "role_name": user.role.name if user.role else None,
                    "access_level": user.access_level,
                    "access_level_display": dict(User.ACCESS_LEVEL_CHOICES).get(user.access_level, "نامشخص")
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RejectUserView(APIView):
    """
    رد درخواست کاربر توسط ادمین
    
    POST /api/admin/users/reject/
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
    تغییر مجموعه، زیرمجموعه، نقش و سطح دسترسی کاربر توسط ادمین
    
    POST /api/admin/users/assign-role/
    
    Body:
    {
        "user_id": 1,
        "collection_code": "FANNY",
        "sub_collection_id": 1,
        "role_id": 1,
        "access_level": 4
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
                    "collection_code": user.collection.code if user.collection else None,
                    "collection_name": user.collection.name if user.collection else None,
                    "sub_collection_code": user.sub_collection.code if user.sub_collection else None,
                    "sub_collection_name": user.sub_collection.name if user.sub_collection else None,
                    "role_code": user.role.code if user.role else None,
                    "role_name": user.role.name if user.role else None,
                    "access_level": user.access_level,
                    "access_level_display": dict(User.ACCESS_LEVEL_CHOICES).get(user.access_level, "نامشخص")
                }
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserRoleView(APIView):
    """
    مشاهده نقش و اطلاعات سازمانی یک کاربر (فقط ادمین)
    
    GET /api/admin/users/role/?user_id=2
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
                "access_level": user.access_level,
                "access_level_display": dict(User.ACCESS_LEVEL_CHOICES).get(user.access_level, "نامشخص"),
                "collection": {
                    "code": user.collection.code if user.collection else None,
                    "name": user.collection.name if user.collection else None,
                } if user.collection else None,
                "sub_collection": {
                    "code": user.sub_collection.code if user.sub_collection else None,
                    "name": user.sub_collection.name if user.sub_collection else None,
                } if user.sub_collection else None,
                "role": {
                    "code": user.role.code if user.role else None,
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
    """
    serializer_class = UserQuotaUsageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return UserQuotaUsage.objects.filter(user=self.request.user)


class UseQuotaView(APIView):
    """
    مصرف سهمیه برای یک عملیات
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = UseQuotaSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        service = serializer.validated_data['service']
        action = serializer.validated_data['action']
        count = serializer.validated_data['count']
        
        if not request.user.sub_collection:
            return Response({
                "error": "شما به هیچ زیرمجموعه‌ای اختصاص داده نشده‌اید"
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            sub_collection_quota = SubCollectionQuota.objects.get(
                sub_collection=request.user.sub_collection,
                service=service,
                action=action
            )
            
            usage, created = UserQuotaUsage.objects.get_or_create(
                user=request.user,
                sub_collection_quota=sub_collection_quota,
                defaults={'used_count': 0}
            )
            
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
    
    GET /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/quotas/
    """
    serializer_class = SubCollectionQuotaSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            sub_collection = SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
            return SubCollectionQuota.objects.filter(sub_collection=sub_collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist):
            return SubCollectionQuota.objects.none()


class SetSubCollectionQuotaView(APIView):
    """
    تنظیم سهمیه برای یک زیرمجموعه (فقط ادمین)
    
    POST /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/quotas/set/
    """
    permission_classes = [permissions.IsAdminUser]
    
    def post(self, request, collection_code, subcollection_code):
        data = request.data.copy()
        data['collection_code'] = collection_code
        data['sub_collection_code'] = subcollection_code
        
        serializer = SetSubCollectionQuotaSerializer(data=data)
        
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
    lookup_field = 'code'


class CollectionUpdateView(generics.UpdateAPIView):
    """ویرایش مجموعه (فقط ادمین)"""
    queryset = Collection.objects.all()
    serializer_class = CollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'code'
    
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
    lookup_field = 'code'
    
    def destroy(self, request, *args, **kwargs):
        collection = self.get_object()
        collection_name = collection.name
        
        if collection.subcollections.exists():
            return Response({
                "error": f"مجموعه {collection_name} دارای زیرمجموعه می‌باشد. ابتدا زیرمجموعه‌ها را حذف کنید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        collection.delete()
        
        return Response({
            "message": f"مجموعه {collection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)


# ============================================
# ویوهای مدیریت زیرمجموعه (SubCollection) - CRUD کامل با ساختار سلسله‌مراتبی
# ============================================

class SubCollectionListView(generics.ListAPIView):
    """
    لیست زیرمجموعه‌های یک مجموعه (فقط ادمین)
    
    GET /api/admin/collections/<collection_code>/subcollections/
    """
    serializer_class = SubCollectionSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        collection_code = self.kwargs.get('collection_code')
        try:
            collection = Collection.objects.get(code=collection_code)
            return SubCollection.objects.filter(parent_collection=collection)
        except Collection.DoesNotExist:
            return SubCollection.objects.none()


class SubCollectionCreateView(generics.CreateAPIView):
    """
    ایجاد زیرمجموعه جدید در یک مجموعه (فقط ادمین)
    
    POST /api/admin/collections/<collection_code>/subcollections/create/
    """
    queryset = SubCollection.objects.all()
    serializer_class = SubCollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def create(self, request, *args, **kwargs):
        collection_code = self.kwargs.get('collection_code')
        data = request.data.copy()
        data['parent_collection_code'] = collection_code
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        subcollection = serializer.save()
        
        return Response({
            "message": f"زیرمجموعه {subcollection.name} با موفقیت ایجاد شد",
            "subcollection": SubCollectionSerializer(subcollection).data
        }, status=status.HTTP_201_CREATED)


class SubCollectionDetailView(generics.RetrieveAPIView):
    """
    جزئیات یک زیرمجموعه (فقط ادمین)
    
    GET /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/
    """
    serializer_class = SubCollectionDetailSerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'code'
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            return SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist):
            raise Http404("زیرمجموعه یافت نشد")


class SubCollectionUpdateView(generics.UpdateAPIView):
    """
    ویرایش زیرمجموعه (فقط ادمین)
    
    PUT /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/update/
    """
    serializer_class = SubCollectionCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            return SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist):
            raise Http404("زیرمجموعه یافت نشد")
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        data = request.data.copy()
        data['parent_collection_code'] = self.kwargs.get('collection_code')
        
        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        subcollection = serializer.save()
        
        return Response({
            "message": f"زیرمجموعه {subcollection.name} با موفقیت ویرایش شد",
            "subcollection": SubCollectionSerializer(subcollection).data
        }, status=status.HTTP_200_OK)


class SubCollectionDeleteView(generics.DestroyAPIView):
    """
    حذف زیرمجموعه (فقط ادمین)
    
    DELETE /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/delete/
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            return SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist):
            raise Http404("زیرمجموعه یافت نشد")
    
    def destroy(self, request, *args, **kwargs):
        subcollection = self.get_object()
        subcollection_name = subcollection.name
        
        if subcollection.roles.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای نقش می‌باشد. ابتدا نقش‌ها را حذف کنید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if subcollection.users.exists():
            return Response({
                "error": f"زیرمجموعه {subcollection_name} دارای کاربر می‌باشد. ابتدا کاربران را انتقال دهید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        subcollection.quotas.all().delete()
        subcollection.delete()
        
        return Response({
            "message": f"زیرمجموعه {subcollection_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)


# ============================================
# ویوهای مدیریت نقش (Role) - CRUD کامل با ساختار سلسله‌مراتبی
# ============================================

class RoleListView(generics.ListAPIView):
    """
    لیست نقش‌های یک زیرمجموعه (فقط ادمین)
    
    GET /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/roles/
    """
    serializer_class = RoleSimpleSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_queryset(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            sub_collection = SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
            return Role.objects.filter(sub_collection=sub_collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist):
            return Role.objects.none()


class RoleCreateView(generics.CreateAPIView):
    """
    ایجاد نقش جدید در یک زیرمجموعه (فقط ادمین)
    
    POST /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/roles/create/
    """
    queryset = Role.objects.all()
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def create(self, request, *args, **kwargs):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        data = request.data.copy()
        data['collection_code'] = collection_code
        data['sub_collection_code'] = subcollection_code
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        
        response_serializer = RoleSimpleSerializer(role)
        
        return Response({
            "message": f"نقش {role.name} با موفقیت ایجاد شد",
            "role": response_serializer.data
        }, status=status.HTTP_201_CREATED)


class RoleDetailView(generics.RetrieveAPIView):
    """
    جزئیات یک نقش (فقط ادمین)
    
    GET /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/roles/<role_code>/
    """
    serializer_class = RoleDetailSerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'code'
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        role_code = self.kwargs.get('role_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            sub_collection = SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
            return Role.objects.get(code=role_code, sub_collection=sub_collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist, Role.DoesNotExist):
            raise Http404("نقش یافت نشد")


class RoleUpdateView(generics.UpdateAPIView):
    """
    ویرایش نقش (فقط ادمین)
    
    PUT /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/roles/<role_code>/update/
    """
    serializer_class = RoleCreateUpdateSerializer
    permission_classes = [permissions.IsAdminUser]
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        role_code = self.kwargs.get('role_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            sub_collection = SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
            return Role.objects.get(code=role_code, sub_collection=sub_collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist, Role.DoesNotExist):
            raise Http404("نقش یافت نشد")
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        
        data = request.data.copy()
        data['collection_code'] = collection_code
        data['sub_collection_code'] = subcollection_code
        
        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        role = serializer.save()
        
        return Response({
            "message": f"نقش {role.name} با موفقیت ویرایش شد",
            "role": RoleSimpleSerializer(role).data
        }, status=status.HTTP_200_OK)


class RoleDeleteView(generics.DestroyAPIView):
    """
    حذف نقش (فقط ادمین)
    
    DELETE /api/admin/collections/<collection_code>/subcollections/<subcollection_code>/roles/<role_code>/delete/
    """
    permission_classes = [permissions.IsAdminUser]
    
    def get_object(self):
        collection_code = self.kwargs.get('collection_code')
        subcollection_code = self.kwargs.get('subcollection_code')
        role_code = self.kwargs.get('role_code')
        
        try:
            collection = Collection.objects.get(code=collection_code)
            sub_collection = SubCollection.objects.get(code=subcollection_code, parent_collection=collection)
            return Role.objects.get(code=role_code, sub_collection=sub_collection)
        except (Collection.DoesNotExist, SubCollection.DoesNotExist, Role.DoesNotExist):
            raise Http404("نقش یافت نشد")
    
    def destroy(self, request, *args, **kwargs):
        role = self.get_object()
        role_name = role.name
        
        if role.users.exists():
            return Response({
                "error": f"نقش {role_name} به کاربر(انی) اختصاص دارد. ابتدا نقش کاربران را تغییر دهید."
            }, status=status.HTTP_400_BAD_REQUEST)
        
        role.delete()
        
        return Response({
            "message": f"نقش {role_name} با موفقیت حذف شد"
        }, status=status.HTTP_200_OK)


# ============================================
# ویو اختصاص کاربر به زیرمجموعه
# ============================================

class AssignUserToSubCollectionView(APIView):
    """
    اختصاص کاربر به زیرمجموعه (فقط ادمین)
    
    POST /api/admin/subcollections/assign-user/
    
    Body:
    {
        "user_id": 5,
        "collection_code": "FANNY",
        "sub_collection_code": "DEV",
        "role_code": "SENIOR_DEV",
        "access_level": 3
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
                    "collection_code": user.collection.code if user.collection else None,
                    "collection_name": user.collection.name if user.collection else None,
                    "sub_collection_code": user.sub_collection.code if user.sub_collection else None,
                    "sub_collection_name": user.sub_collection.name if user.sub_collection else None,
                    "role_code": user.role.code if user.role else None,
                    "role_name": user.role.name if user.role else None,
                    "access_level": user.access_level,
                    "access_level_display": dict(User.ACCESS_LEVEL_CHOICES).get(user.access_level, "نامشخص"),
                    "is_active": user.is_active
                },
                "quotas": created_quotas
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)