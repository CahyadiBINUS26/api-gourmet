from django.urls import path, re_path

from apps.user.address_api_views import DesaViewSet, KecamatanViewSet, KotaViewSet, ProvinceViewSet
from .views import (
    AdminMyProfileView,
    CheckAuthView,
    CustomTokenRefreshView, 
    CustomTokenVerifyView,
    EditEmailView,
    EditNameView, 
    LogoutView, 
    CustomProviderAuthView,
    CustomResetPasswordView,
    LoginView,
    PhoneNumberView,
    RegistrationView,
    MyProfileView, 
    AdminLoginView,
    AdminUserSearchView,
    AdminUserDeleteView,
    UserDeleteAddressView,
    UserUpdateView,
    UserCreateAddressView,
    UserAddressesListView,
    UserAddressUpdateCreateView,
    UserSetPrimaryAddressView,
    AdminUserRetrieveView,
    AdminUserCreateView,
    AdminUserUpdateView,

    signup_page,
    login_page,
    passwordreset_page,
    emaillog_page,
    petprofile_page

)
from djoser.views import UserViewSet

urlpatterns = [
    
    # Keep the generic provider auth as fallback
    re_path(
        r'^v1/o/(?P<provider>\S+)$',
        CustomProviderAuthView.as_view(),
        name='provider-auth'
    ),
    path('v1/auth/check-auth', CheckAuthView.as_view(), name='check-auth'),

    # Authentication endpoints (custom)
    path('v1/login', LoginView.as_view(), name='login'),
    path('v1/register', RegistrationView.as_view(), name='register'),
    path('v1/profile/phone-number', PhoneNumberView.as_view(), name='phone-number'),
    path('v1/profile/edit-name', EditNameView.as_view(), name='edit-name'),
    path('v1/profile/edit-email', EditEmailView.as_view(), name='edit-email'),
    path('v1/my-profile', MyProfileView.as_view(), name='my-profile'),
    path('v1/profile/create-address', UserCreateAddressView.as_view(), name='create-address'),
    path('v1/profile/addresses', UserAddressesListView.as_view(), name='list-addresses'),
    path('v1/profile/address/<str:address_id>/update-address', UserAddressUpdateCreateView.as_view(), name='update-address'),
    path('v1/profile/address/<str:address_id>/delete-address', UserDeleteAddressView.as_view(), name='delete-address'),
    path('v1/profile/address/<str:address_id>/set-primary', UserSetPrimaryAddressView.as_view(), name='set-primary-address'),
    path('v1/send/reset_password', CustomResetPasswordView.as_view({'post': "reset_password"}), name='reset-password'),
    path('v1/confirm/reset_password', UserViewSet.as_view({'post': 'reset_password_confirm'}), name='reset_password_confirm'),
    path('v1/logout', LogoutView.as_view(), name='logout'), 

    # Admin Related
    path('v1/admin/login', AdminLoginView.as_view(), name='admin-login'),
    path('v1/admin/my-profile', AdminMyProfileView.as_view(), name='admin-my-profile'),
    path('v1/admin/user/<str:pk>/delete', AdminUserDeleteView.as_view(), name='admin-user-delete'),
    path('v1/admin/user/<str:pk>/details', AdminUserRetrieveView.as_view(), name='admin-user-details'),
    path('v1/admin/user/<str:pk>/update', AdminUserUpdateView.as_view(), name='admin-user-update'),
    path('v1/admin/users/create', AdminUserCreateView.as_view(), name='admin-user-create'),
    path('v1/admin/users/search', AdminUserSearchView.as_view(), name='admin-user-search'),

    # JWT endpoints (custom with cookie support)
    path('v1/user/refresh/', CustomTokenRefreshView.as_view(), name='jwt-refresh'),
    path('v1/user/verify/', CustomTokenVerifyView.as_view(), name='jwt-verify'),

    # Address API Views
    # path('v1/address/provinces', ProvinceViewSet.as_view(), name='provinces'),
    # path('v1/address/kota', KotaViewSet.as_view(), name='kota'),
    path('v1/address/kecamatan', KecamatanViewSet.as_view(), name='kecamatan'),
    path('v1/address/desa', DesaViewSet.as_view(), name='desa'),

    # Web pages
    path("signup/", signup_page, name="signup_page"),
    path("login/", login_page, name="login_page"),
    path("password-reset/", passwordreset_page, name="passwordreset_page"),
    path("email-log/", emaillog_page, name="emaillog_page"),
    path("pet-profiles/", petprofile_page, name="petprofile_page"),
]
