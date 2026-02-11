from django.db import models
from django.contrib.auth.models import (
    AbstractBaseUser, BaseUserManager, PermissionsMixin
)
from utils.id_generators import generate_unique_user_id, generate_unique_user_address_id

class UserAccountManager(BaseUserManager):
    def create_user(self, email, password=None, **kwargs):
        if not email:
            raise ValueError('Users must have an email address')

        email = self.normalize_email(email)
        email = email.lower()

        user = self.model(
            email=email,
            **kwargs
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_admin_user(self, email, password=None, **kwargs):
        user = self.create_user(
            email,
            password=password,
            **kwargs
        )
        user.is_staff = True
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password=password, **extra_fields)

class User(AbstractBaseUser, PermissionsMixin):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_user_id, editable=False, unique=True)
    email = models.EmailField(unique=True, max_length=255)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)
    auth_provider = models.CharField(max_length=50, default='email', choices=[
        ('email', 'Email'),
        ('google', 'Google'),
    ])

    USERNAME_FIELD = 'email'

    objects = UserAccountManager()

    class Meta:
        ordering = ['-updated_at']

class UserAddress(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_user_address_id, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    province = models.CharField(max_length=255)
    city = models.CharField(max_length=255)
    district = models.CharField(max_length=255)
    sub_district = models.CharField(max_length=255)
    province_id = models.PositiveIntegerField(null=True, blank=True)
    city_id = models.PositiveIntegerField(null=True, blank=True)
    district_id = models.PositiveIntegerField(null=True, blank=True)
    sub_district_id = models.PositiveIntegerField(null=True, blank=True)
    postal_code = models.PositiveIntegerField(null=True, blank=True)
    street = models.CharField(max_length=255)
    additional_info = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_primary = models.BooleanField(default=False)
