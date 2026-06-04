from django.urls import path
from . import views

urlpatterns = [
    # ============================================
    # احراز هویت (بدون نیاز به احراز)
    # ============================================
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    
    # ============================================
    # پروفایل کاربر (کاربر عادی)
    # ============================================
    path('users/me/', views.UserDetailView.as_view(), name='user-detail'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change-password'),
    
    # ============================================
    # سهمیه کاربر (کاربر عادی)
    # ============================================
    path('my-quotas/', views.MyQuotaListView.as_view(), name='my-quotas'),
    
    # ============================================
    # مدیریت کاربران (فقط ادمین)
    # ============================================
    path('admin/users/', views.UserListView.as_view(), name='user-list'),
    path('admin/users/pending/', views.PendingUserListView.as_view(), name='user-pending'),
    path('admin/users/approve-with-role/', views.UserApproveWithRoleView.as_view(), name='user-approve-with-role'),
    path('admin/users/reject/', views.RejectUserView.as_view(), name='user-reject'),
    path('admin/users/assign-role/', views.AssignRoleView.as_view(), name='user-assign-role'),
    path('admin/users/role/', views.UserRoleView.as_view(), name='user-role'),
    path('admin/users/change-password/', views.AdminChangePasswordView.as_view(), name='admin-change-password'),
    path('admin/users/reset-quota/', views.ResetUserQuotaUsageView.as_view(), name='admin-reset-quota'),
    
    # ============================================
    # مدیریت مجموعه‌ها (Collection) - فقط ادمین
    # ============================================
    path('admin/collections/', views.CollectionListView.as_view(), name='collection-list'),
    path('admin/collections/create/', views.CollectionCreateView.as_view(), name='collection-create'),
    path('admin/collections/<int:code>/', views.CollectionDetailView.as_view(), name='collection-detail'),
    path('admin/collections/<int:code>/update/', views.CollectionUpdateView.as_view(), name='collection-update'),
    path('admin/collections/<int:code>/delete/', views.CollectionDeleteView.as_view(), name='collection-delete'),
    
    # ============================================
    # مدیریت زیرمجموعه‌ها (SubCollection) - ساختار سلسله‌مراتبی
    # ============================================
    path('admin/collections/<int:collection_code>/subcollections/', 
         views.SubCollectionListView.as_view(), name='subcollection-list'),
    path('admin/collections/<int:collection_code>/subcollections/create/', 
         views.SubCollectionCreateView.as_view(), name='subcollection-create'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/', 
         views.SubCollectionDetailView.as_view(), name='subcollection-detail'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/update/', 
         views.SubCollectionUpdateView.as_view(), name='subcollection-update'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/delete/', 
         views.SubCollectionDeleteView.as_view(), name='subcollection-delete'),
    
    # ============================================
    # مدیریت نقش‌ها (Role) - ساختار سلسله‌مراتبی
    # ============================================
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/roles/', 
         views.RoleListView.as_view(), name='role-list'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/roles/create/', 
         views.RoleCreateView.as_view(), name='role-create'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/roles/<int:role_code>/', 
         views.RoleDetailView.as_view(), name='role-detail'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/roles/<int:role_code>/update/', 
         views.RoleUpdateView.as_view(), name='role-update'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/roles/<int:role_code>/delete/', 
         views.RoleDeleteView.as_view(), name='role-delete'),
    
    # ============================================
    # مدیریت سهمیه زیرمجموعه - ساختار سلسله‌مراتبی
    # ============================================
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/quotas/', 
         views.SubCollectionQuotaListView.as_view(), name='subcollection-quotas'),
    path('admin/collections/<int:collection_code>/subcollections/<int:subcollection_code>/quotas/set/', 
         views.SetSubCollectionQuotaView.as_view(), name='set-subcollection-quota'),
    
    # ============================================
    # اختصاص کاربر به زیرمجموعه (فقط ادمین)
    # ============================================
    path('admin/subcollections/assign-user/', 
         views.AssignUserToSubCollectionView.as_view(), name='assign-user-to-subcollection'),

    # ============================================
    # سرویس‌های اینستاگرام و تلگرام (با مصرف خودکار سهمیه)
    # ============================================
    path('instagram/comments/', views.GetInstagramCommentsView.as_view(), name='instagram-comments'),
]