from django.urls import path
from . import views

urlpatterns = [
    # ثبت‌نام و ورود
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    
    # مدیریت کاربران (ادمین)
    path('users/', views.UserListView.as_view(), name='user-list'),
    path('users/approve/', views.UserApproveView.as_view(), name='user-approve'),
    
    # پروفایل کاربر
    path('users/me/', views.UserDetailView.as_view(), name='user-detail'),

    path('users/approve-with-role/', views.UserApproveWithRoleView.as_view(), name='user-approve-with-role'),

    path('collections/', views.CollectionListView.as_view(), name='collection-list'),
    path('subcollections/', views.SubCollectionListView.as_view(), name='subcollection-list'),
    path('roles/', views.RoleListView.as_view(), name='role-list'),
 # تغییر رمز عبور
    path('change-password/', views.ChangePasswordView.as_view(), name='change-password'),
  # تغییر رمز توسط ادمین
    path('admin/change-password/', views.AdminChangePasswordView.as_view(), name='admin-change-password'),
    path('users/reject/', views.RejectUserView.as_view(), name='user-reject'),
    path('users/pending/', views.PendingUserListView.as_view(), name='user-pending'),
    path('users/assign-role/', views.AssignRoleView.as_view(), name='user-assign-role'),
    path('users/role/', views.UserRoleView.as_view(), name='user-role'),

      
    # سهمیه کاربر (Quota)
    path('my-quotas/', views.MyQuotaListView.as_view(), name='my-quotas'),
    path('use-quota/', views.UseQuotaView.as_view(), name='use-quota'),
    
    # مدیریت سهمیه توسط ادمین
    path('admin/users/quota/', views.UserQuotaListView.as_view(), name='admin-user-quota'),
    path('admin/users/set-quota/', views.SetUserQuotaView.as_view(), name='admin-set-quota'),

    # ========== مجموعه‌ها (Collections) - کامل ==========
    path('collections/', views.CollectionListView.as_view(), name='collection-list'),
    path('collections/create/', views.CollectionCreateView.as_view(), name='collection-create'),
    path('collections/<int:pk>/', views.CollectionDetailView.as_view(), name='collection-detail'),
    path('collections/<int:pk>/update/', views.CollectionUpdateView.as_view(), name='collection-update'),
    path('collections/<int:pk>/delete/', views.CollectionDeleteView.as_view(), name='collection-delete'),


     # ========== مجموعه‌ها (Collections) ==========
    path('collections/', views.CollectionListView.as_view(), name='collection-list'),
    path('collections/create/', views.CollectionCreateView.as_view(), name='collection-create'),
    path('collections/<int:pk>/', views.CollectionDetailView.as_view(), name='collection-detail'),
    path('collections/<int:pk>/update/', views.CollectionUpdateView.as_view(), name='collection-update'),
    path('collections/<int:pk>/delete/', views.CollectionDeleteView.as_view(), name='collection-delete'),
    
    # ========== زیرمجموعه‌ها (SubCollections) - کامل ==========
    path('subcollections/', views.SubCollectionListView.as_view(), name='subcollection-list'),
    path('subcollections/create/', views.SubCollectionCreateView.as_view(), name='subcollection-create'),
    path('subcollections/<int:pk>/', views.SubCollectionDetailView.as_view(), name='subcollection-detail'),
    path('subcollections/<int:pk>/update/', views.SubCollectionUpdateView.as_view(), name='subcollection-update'),
    path('subcollections/<int:pk>/delete/', views.SubCollectionDeleteView.as_view(), name='subcollection-delete'),

      # ========== اختصاص کاربر به زیرمجموعه ==========
    path('subcollections/assign-user/', views.AssignUserToSubCollectionView.as_view(), name='assign-user-to-subcollection'),
]





