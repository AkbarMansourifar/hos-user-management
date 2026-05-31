from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import (
    User, Collection, SubCollection, Role, 
    SubCollectionQuota, UserQuotaUsage
)


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at', 'updated_at')
    search_fields = ('name', 'code')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(SubCollection)
class SubCollectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'parent_collection', 'created_at')
    list_filter = ('parent_collection',)
    search_fields = ('name', 'code')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'sub_collection', 'level', 'created_at')
    list_filter = ('sub_collection', 'level')
    search_fields = ('name', 'code')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(SubCollectionQuota)
class SubCollectionQuotaAdmin(admin.ModelAdmin):
    list_display = ('sub_collection', 'service', 'action', 'total_quota')
    list_filter = ('sub_collection', 'service', 'action')
    search_fields = ('sub_collection__name',)
    readonly_fields = ('created_at', 'updated_at')


@admin.register(UserQuotaUsage)
class UserQuotaUsageAdmin(admin.ModelAdmin):
    list_display = ('user', 'sub_collection_quota', 'used_count', 'last_used_at')
    list_filter = ('sub_collection_quota__service', 'sub_collection_quota__action')
    search_fields = ('user__username', 'user__phone')
    readonly_fields = ('last_used_at',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'sub_collection_quota')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        'username', 'phone', 'email', 'collection', 'sub_collection', 
        'role', 'is_active', 'is_staff', 'requested_at', 'approved_at'
    )
    list_filter = ('is_active', 'is_staff', 'collection', 'sub_collection', 'role')
    search_fields = ('username', 'phone', 'email')
    readonly_fields = ('requested_at', 'approved_at', 'rejected_at', 'date_joined', 'last_login')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('اطلاعات تماس', {'fields': ('phone',)}),
        ('اطلاعات سازمانی', {'fields': ('collection', 'sub_collection', 'role')}),
        ('تاریخ‌های درخواست و تایید', {'fields': ('requested_at', 'approved_at', 'rejected_at', 'rejection_reason')}),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('اطلاعات تماس', {'fields': ('phone', 'email')}),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('collection', 'sub_collection', 'role')