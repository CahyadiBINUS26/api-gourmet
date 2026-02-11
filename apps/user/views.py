from django.conf import settings
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.generics import RetrieveAPIView, ListAPIView, UpdateAPIView, CreateAPIView, get_object_or_404
from rest_framework import status
from djoser.social.views import ProviderAuthView
from djoser.views import UserViewSet
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView
)
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import get_user_model
from .serializers import UserRegistrationSerializer, UserLoginSerializer, UserProfileSerializer, AdminProfileSerializer, UserListSerializer, UserUpdateSerializer, AdminUserDetailSerializer, AdminUserCreateSerializer, AdminUserUpdateSerializer, UserAddressSerializer, CreateUserAddressSerializer
from .models import UserAddress
from django.utils import timezone
from urllib.parse import urlencode, urlparse, parse_qs, urlunparse
from django.db.models import Q

User = get_user_model()

# Google Auth
class CustomProviderAuthView(ProviderAuthView):
    def get(self, request, *args, **kwargs):
        auth_response: Response = super().get(request, *args, **kwargs)

        # Kalau error
        if auth_response.status_code != 200:
            return Response(
                {
                    'error': {
                        'message': 'Error occurred while authenticating with Google'
                    }
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Store next_url in session for retrieval after OAuth callback
        redirect_url = auth_response.data.get('authorization_url')
        next_param = request.GET.get('next_url')
        
        # Create session if it doesn't exist
        if not request.session.session_key:
            request.session.create()
        
        # Store next_url in session for later retrieval
        if next_param:
            request.session['oauth_next_url'] = next_param
            request.session.modified = True
        
        session_id = request.session.session_key
        
        # Create new response with only needed data
        response = Response({
            'authorization_url': redirect_url,
            'sessionid': session_id
        }, status=status.HTTP_200_OK)
        
        return response

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        # Retrieve next_url from session
        next_url = request.session.get('oauth_next_url')
        
        # Clean up the session variable
        if next_url:
            del request.session['oauth_next_url']
            request.session.modified = True

        if response.status_code == 201 and response.data is not None:
            access_token = response.data.get('access')
            refresh_token = response.data.get('refresh')
            
            # Get user data to include in response
            user_email = response.data.get('user')
            user_data = None
            if user_email:
                try:
                    user = User.objects.get(email=user_email)
                    user_data = UserProfileSerializer(user).data
                    user.last_login = timezone.now()
                    user.save(update_fields=['last_login'])
                except User.DoesNotExist:
                    pass

            # Return tokens and next_url in response body for FE to handle
            response_data = {
                'user': user_data,
                'access': access_token,
                'refresh': refresh_token
            }
            
            # Add next_url if it exists
            if next_url:
                response_data['next_url'] = next_url
            
            response.data = response_data
            response.status_code = status.HTTP_200_OK 
        return response

# Refresh Access token using Refresh Token (part of JWT)
class CustomTokenRefreshView(TokenRefreshView):
    def get_serializer(self, *args, **kwargs):
        # Add refresh token from cookies to the data if present
        refresh_token = self.request.COOKIES.get('refresh')
        if refresh_token and 'data' in kwargs:
            data = kwargs['data'].copy() if hasattr(kwargs['data'], 'copy') else dict(kwargs['data'])
            data['refresh'] = refresh_token
            kwargs['data'] = data
        elif refresh_token:
            # If no data provided, create data with just the refresh token
            kwargs['data'] = {'refresh': refresh_token}
        
        return super().get_serializer(*args, **kwargs)

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        if response.status_code == 200 and response.data is not None:
            access_token = response.data.get('access')

            if access_token:
                response.set_cookie(
                    'token',
                    access_token,
                    max_age=settings.AUTH_COOKIE_MAX_AGE,
                    path=settings.AUTH_COOKIE_PATH,
                    secure=settings.AUTH_COOKIE_SECURE,
                    httponly=settings.AUTH_COOKIE_HTTP_ONLY,
                    samesite=settings.AUTH_COOKIE_SAMESITE
                )
            
            # Remove tokens from response data
            response.data.pop('token', None)
            response.data.pop('refresh', None)

        return response

# Verify JWT token
class CustomTokenVerifyView(TokenVerifyView):
    def get_serializer(self, *args, **kwargs):
        # Add access token from cookies to the data if present
        access_token = self.request.COOKIES.get('token')
        if access_token and 'data' in kwargs:
            data = kwargs['data'].copy() if hasattr(kwargs['data'], 'copy') else dict(kwargs['data'])
            data['token'] = access_token
            kwargs['data'] = data
        elif access_token:
            # If no data provided, create data with just the token
            kwargs['data'] = {'token': access_token}
        
        return super().get_serializer(*args, **kwargs)

class LoginView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        # First validate the credentials using our custom serializer
        login_serializer = UserLoginSerializer(data=request.data)
        if login_serializer.is_valid(raise_exception=True):
            validated_data = getattr(login_serializer, 'validated_data', {}) or {}
            user = validated_data.get('user') if hasattr(validated_data, 'get') else validated_data.get('user', None) if isinstance(validated_data, dict) else None
            if not user:
                return Response(
                    {"error": "Invalid login data"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            # If user logged in with email/password and provider not set to google, ensure 'email'
            if user.auth_provider != 'google':
                if user.auth_provider != 'email':
                    user.auth_provider = 'email'
                    user.save(update_fields=['auth_provider'])
            
            # Prepare the request data for JWT token generation
            data = {}
            data['email'] = user.email
            password = getattr(request.data, 'get', lambda x, default: default)('password', '')
            data['password'] = password

            request._full_data = data

            response = super().post(request, *args, **kwargs)

            if response.status_code == 200 and response.data is not None:
                access_token = response.data.get('access')
                refresh_token = response.data.get('refresh')

                user_data = UserProfileSerializer(user).data
                response.data = {
                    'user': user_data,
                    'access': access_token,
                    'refresh': refresh_token
                }

                # Type assertion to help Pylance understand user is a User instance
                if user and isinstance(user, User):
                    user.last_login = timezone.now()
                    user.save(update_fields=['last_login'])
                
            return response
        
        return Response(login_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class AdminLoginView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        # First validate the credentials using our custom serializer
        login_serializer = UserLoginSerializer(data=request.data)
        if login_serializer.is_valid(raise_exception=True):
            validated_data = getattr(login_serializer, 'validated_data', {}) or {}
            user = validated_data.get('user') if hasattr(validated_data, 'get') else validated_data.get('user', None) if isinstance(validated_data, dict) else None
            if not user:
                return Response(
                    {"error": "Invalid login data"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not user.is_staff:
                return Response(
                    {"error": {"type": "root", "message": "Wrong Credentials"}},
                    status=403
                )
            # Enforce email provider for admin normal login unless google
            if user.auth_provider != 'google':
                if user.auth_provider != 'email':
                    user.auth_provider = 'email'
                    user.save(update_fields=['auth_provider'])
            
            # Prepare the request data for JWT token generation
            data = {}
            data['email'] = user.email
            password = getattr(request.data, 'get', lambda x, default: default)('password', '')
            data['password'] = password

            request._full_data = data

            response = super().post(request, *args, **kwargs)

            if response.status_code == 200 and response.data is not None:
                access_token = response.data.get('access')
                refresh_token = response.data.get('refresh')

                user_data = AdminProfileSerializer(user).data
                response.data = {
                    'user': user_data,
                    'access': access_token,
                    'refresh': refresh_token
                }

                # Type assertion to help Pylance understand user is a User instance  
                if user and isinstance(user, User):
                    user.last_login = timezone.now()
                    user.save(update_fields=['last_login'])
                
            return response
        
        return Response(login_serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RegistrationView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        # Extract `is_staff` from the POST payload
        is_staff_flag = getattr(request.data, 'get', lambda x, default: default)('is_staff', False)

        if is_staff_flag:
            jwt_authenticator = JWTAuthentication()
            try:
                # Authenticate the request using JWT token in header or cookie
                user_auth_tuple = jwt_authenticator.authenticate(request)
                if not user_auth_tuple:
                    return Response(
                        {"error": {"type": "permission", "message": "Authentication required"}},
                        status=401
                    )
                request.user, _ = user_auth_tuple

                if not request.user.is_staff:
                    return Response(
                        {"error": {"type": "permission", "message": "Only staff can create staff accounts."}},
                        status=403
                    )

            except (InvalidToken, TokenError):
                return Response(
                    {"error": {"type": "permission", "message": "Invalid token"}},
                    status=401
                )
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            response = super().post(request, *args, **kwargs)

            if response.status_code == 200 and response.data is not None:
                # Create response with user data
                access_token = response.data.get('access')
                refresh_token = response.data.get('refresh')
                
                user_data = UserProfileSerializer(user).data
                response.data = {
                    'user': user_data,
                    'access': access_token,
                    'refresh': refresh_token
                }

                if user and isinstance(user, User):
                    user.last_login = timezone.now()
                    user.save(update_fields=['last_login'])

            return response
            
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class MyProfileView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer
    
    def get_object(self):
        return self.request.user
    
class CheckAuthView(APIView):
    """
    Simple endpoint to check if the user is authenticated.
    Returns 200 OK if authenticated, 401 Unauthorized otherwise.
    """

    def get(self, request, *args, **kwargs):
        is_auth = bool(getattr(request.user, 'is_authenticated', False))
        return Response({'isAuthenticated': is_auth}, status=status.HTTP_200_OK)
    
class AdminMyProfileView(RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AdminProfileSerializer
    
    def get_object(self):
        return self.request.user

class PhoneNumberView(APIView):
    permission_classes = [IsAuthenticated]
    def put(self, request, *args, **kwargs):
        user = request.user
        phone = getattr(request.data, 'get', lambda x, default: default)('phone', None)
        if phone:
            user.phone = phone
            user.save(update_fields=['phone'])
            return Response({'status': 'success', 'message': 'Phone number updated successfully', 'data': UserProfileSerializer(user).data}, status=status.HTTP_200_OK)
        return Response({'error': 'Phone number is required'}, status=status.HTTP_400_BAD_REQUEST)
    
class EditEmailView(APIView):
    permission_classes = [IsAuthenticated]
    def put(self, request, *args, **kwargs):
        user = request.user
        new_email = request.data.get("new_email", '')
        if new_email:
            if User.objects.filter(email=new_email).exclude(id=user.id).exists():
                return Response({
                    "error": {
                        "type": "email",
                        "message": "Email sudah dipakai"
                    }
                }, status=status.HTTP_400_BAD_REQUEST)
            user.email = new_email
            user.save(update_fields=['email'])
            return Response({'status': 'success', 'message': 'Email updated successfully', 'data': UserProfileSerializer(user).data}, status=status.HTTP_200_OK)
        return Response({'error': 'Email is required'}, status=status.HTTP_400_BAD_REQUEST)

class EditNameView(APIView):
    permission_classes = [IsAuthenticated]
    def put(self, request, *args, **kwargs):
        user = request.user
        name = request.data.get("new_name", '')
        if name:
            user.full_name = name
            user.save(update_fields=['full_name'])
            return Response({'status': 'success', 'message': 'Name updated successfully', 'data': UserProfileSerializer(user).data}, status=status.HTTP_200_OK)
        return Response({'error': 'Name is required'}, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    def post(self, request, *args, **kwargs):
        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie('token')
        response.delete_cookie('refresh')

        return response

class CustomResetPasswordView(UserViewSet):
    """Custom reset password view that validates email before sending reset email"""
    
    def reset_password(self, request, *args, **kwargs):
        # Get email from request data
        email = request.data.get('email', '').strip()
        
        if not email:
            return Response(
                {'error': {'type': 'validation', 'message': 'Email is required'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user with this email exists
        if not User.objects.filter(email=email).exists():
            return Response(
                {'error': {'type': 'not_found', 'message': 'Email tidak ditemukan'}},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Email exists, proceed with Djoser's reset password logic
        return super().reset_password(request, *args, **kwargs)
    
class UserUpdateView(UpdateAPIView):
    permission_classes = [IsAdminUser]
    queryset = User.objects.all()
    serializer_class = UserUpdateSerializer

class UserAddressUpdateCreateView(APIView):
    permission_classes = [IsAuthenticated]
    
    def put(self, request, *args, **kwargs):
        """Update an existing address after ownership check"""
        user = request.user
        address_id = kwargs.get('address_id')
        if not address_id:
            return Response(
                {'error': {'type': 'validation', 'message': 'Address ID is required'}},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            address = UserAddress.objects.get(id=address_id)
        except UserAddress.DoesNotExist:
            return Response(
                {'error': {'type': 'not_found', 'message': 'Address not found'}},
                status=status.HTTP_404_NOT_FOUND
            )
        if address.user_id != user.id:
            return Response(
                {'error': {'type': 'permission', 'message': 'You do not own this address'}},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer = CreateUserAddressSerializer(address, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(
                {
                    'status': 'success',
                    'message': 'Address updated successfully',
                    'address': UserAddressSerializer(serializer.instance).data
                },
                status=status.HTTP_200_OK
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserCreateAddressView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, *args, **kwargs):
        """Create new address"""
        user = request.user
        serializer = CreateUserAddressSerializer(data=request.data)
        
        if serializer.is_valid():
            is_first = not UserAddress.objects.filter(user=user).exists()
            address = serializer.save(user=user, is_primary=is_first)
            return Response(
                {
                    'status': 'success', 
                    'message': 'Address created successfully',
                    'address': UserAddressSerializer(address).data
                }, 
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class UserDeleteAddressView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, *args, **kwargs):
        """Delete specific address. If it was primary, promote another one as primary."""
        user = request.user
        address_id = kwargs.get('address_id')
        
        if not address_id:
            return Response(
                {'error': {'type': 'validation', 'message': 'Address ID is required'}},
                status=status.HTTP_400_BAD_REQUEST
            )

        address = UserAddress.objects.filter(id=address_id, user=user).first()
        if not address:
            return Response(
                {'error': {'type': 'not_found', 'message': 'Address not found'}},
                status=status.HTTP_404_NOT_FOUND
            )

        was_primary = bool(getattr(address, 'is_primary', False))

        with transaction.atomic():
            address.delete()

            new_primary_id = None
            if was_primary:
                # pick one address to promote (adjust ordering as needed)
                candidate = UserAddress.objects.filter(user=user).order_by('-id').first()
                if candidate:
                    # unset any other primaries and set the candidate
                    UserAddress.objects.filter(user=user, is_primary=True).exclude(id=candidate.id).update(is_primary=False)
                    if not candidate.is_primary:
                        candidate.is_primary = True
                        candidate.save(update_fields=['is_primary'])
                    new_primary_id = candidate.id

        resp = {'status': 'success', 'message': 'Address deleted successfully'}
        if new_primary_id:
            resp['new_primary_address_id'] = new_primary_id

        return Response(resp, status=status.HTTP_200_OK)


class UserSetPrimaryAddressView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user
        address_id = kwargs.get('address_id')

        if not address_id:
            return Response(
                {'error': {'type': 'validation', 'message': 'Address ID is required'}},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            address = UserAddress.objects.get(id=address_id, user=user)
        except UserAddress.DoesNotExist:
            return Response(
                {'error': {'type': 'not_found', 'message': 'Address not found'}},
                status=status.HTTP_404_NOT_FOUND
            )

        old_primary = UserAddress.objects.filter(user=user, is_primary=True).exclude(id=address.id).first()
        old_primary_id = old_primary.id if old_primary else None

        with transaction.atomic():
            UserAddress.objects.filter(user=user, is_primary=True).exclude(id=address.id).update(is_primary=False)

            if not address.is_primary:
                address.is_primary = True
                address.save(update_fields=['is_primary'])

        return Response(
            {
                'status': 'success',
                'message': 'Primary address updated',
                'old_primary_address_id': old_primary_id,
                'address': UserAddressSerializer(address).data,
            },
            status=status.HTTP_200_OK
        )


class UserAddressesListView(ListAPIView):
    """Return all addresses belonging to the authenticated user."""
    permission_classes = [IsAuthenticated]
    serializer_class = UserAddressSerializer

    def get_queryset(self):
        user = self.request.user
        # Order primary address first, then newest
        return UserAddress.objects.filter(user=user).order_by('-is_primary', '-id')

class AdminUserUpdateView(UpdateAPIView):
    """
    Admin endpoint to update user and optional address (address may not exist).
    If address provided: updates first address or creates new one.
    """
    queryset = User.objects.all()
    serializer_class = AdminUserUpdateSerializer
    permission_classes = [IsAdminUser]

    def get_object(self):
        # default behavior is fine; override if you use different lookup
        return super().get_object()

    def update(self, request, *args, **kwargs):
        # use serializer to validate and update
        return super().update(request, *args, **kwargs)

class AdminUserRetrieveView(RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = AdminUserDetailSerializer

class AdminUserDeleteView(APIView):
    permission_classes = [IsAdminUser] # Only admin can create products
    def post(self, request, pk):
        try:
            user = User.objects.get(pk=pk)
            user.delete()
            return Response({"message": "User deleted successfully"}, status=status.HTTP_200_OK)
        except User.DoesNotExist:
            return Response({"error": {"message": "User not found"}}, status=status.HTTP_404_NOT_FOUND)

class OptionalPagination(PageNumberPagination):
    page_size_query_param = 'page_size'
    page_query_param = 'page_num'
    page_size = 20 
    max_page_size = 50

    def paginate_queryset(self, queryset, request, view=None):
        # Always paginate, even if no page query param is provided
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        return Response({
            'total_users': self.page.paginator.count,
            'users': data,
            'pagination': {
                'curr_page': self.page.number,
                'page_size': self.page.paginator.per_page,
                'total_pages': self.page.paginator.num_pages,
                'has_next': self.page.has_next(),
                'has_previous': self.page.has_previous(),
                'next_page': self.page.next_page_number() if self.page.has_next() else None,
                'previous_page': self.page.previous_page_number() if self.page.has_previous() else None,
            }
        })
    
class AdminUserSearchView(ListAPIView):
    serializer_class = UserListSerializer
    pagination_class = OptionalPagination
    request: Request

    def get_queryset(self):
        queryset = User.objects.all()
        keyword = self.request.query_params.get("keyword", "any")
        role = self.request.query_params.get("role", "all")

        if keyword and keyword.lower() != "any":
            queryset = queryset.filter(
                Q(id__iexact=keyword) | Q(full_name__icontains=keyword) | Q(email__icontains=keyword)
            )

        if role and role.lower() != "all":
            if role.lower() == "admin":
                queryset = queryset.filter(is_staff=True)
            elif role.lower() == "consumer":
                queryset = queryset.filter(is_staff=False)

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        if not queryset.exists():
            return Response(
                {"total_users": 0, "users": []},
                status=status.HTTP_200_OK
            )

        # Get serializer context
        serializer_context = self.get_serializer_context()

        # Always try pagination first
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context=serializer_context)
            return self.get_paginated_response(serializer.data)

        # Only return all if pagination is explicitly disabled
        serializer = self.get_serializer(queryset, many=True, context=serializer_context)
        return Response({"total_users": queryset.count(),"users": serializer.data}, status=status.HTTP_200_OK)

class AdminUserCreateView(CreateAPIView):
    """
    Admin-only endpoint to create a user. Address may be provided in the payload (optional).
    """
    queryset = User.objects.all()
    serializer_class = AdminUserCreateSerializer
    permission_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        output = AdminProfileSerializer(user, context={"request": request}).data
        return Response(output, status=status.HTTP_201_CREATED)



# Web Pages
from django.shortcuts import render

def signup_page(request):
    return render(request, "users/signup.html")

def login_page(request):
    return render(request, "users/login.html")

def passwordreset_page(request):
    return render(request, "users/passwordreset_form.html")

def emaillog_page(request):
    return render(request, "users/emaillog_list.html")

def petprofile_page(request):
    return render(request, "users/petprofile_list.html")