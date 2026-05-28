from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Collection, SubCollection, Role

@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at')
    search_fields = ('name', 'code')

@admin.register(SubCollection)
class SubCollectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'parent_collection', 'created_at')
    list_filter = ('parent_collection',)
    search_fields = ('name', 'code')

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'sub_collection', 'level')
    list_filter = ('sub_collection', 'level')
    search_fields = ('name', 'code')

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'phone', 'email', 'collection', 'sub_collection', 'role', 'is_active', 'requested_at')
    list_filter = ('is_active', 'collection', 'sub_collection', 'role')
    search_fields = ('username', 'phone', 'email')
    readonly_fields = ('requested_at', 'approved_at', 'date_joined', 'last_login')
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('اطلاعات سازمانی', {'fields': ('phone', 'collection', 'sub_collection', 'role')}),
        ('تاریخ‌های درخواست و تایید', {'fields': ('requested_at', 'approved_at')}),
    )