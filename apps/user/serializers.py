from datetime import timedelta
import re
from django.db import IntegrityError
from rest_framework import serializers
from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.password_validation import validate_password
from djoser.serializers import UserCreateSerializer

from apps import user
from apps.user.models import UserAddress
from utils.get_base_url import get_base_url
from utils.api.raise_error import raise_error
from datetime import timedelta
from django.db import IntegrityError, transaction

User = get_user_model()

class CreateUserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        fields = [
            "province",
            "city",
            "district",
            "sub_district",
            "province_id",
            "city_id",
            "district_id",
            "sub_district_id",
            "postal_code",
            "street",
            "additional_info",
            "is_primary",
        ]

class UserAddressSerializer(serializers.ModelSerializer):
    formatted_address = serializers.SerializerMethodField()

    class Meta:
        model = UserAddress
        fields = [
            "id",
            "province",
            "city",
            "district",
            "sub_district",
            "province_id",
            "city_id",
            "district_id",
            "sub_district_id",
            "postal_code",
            "street",
            "additional_info",
            "is_primary",
            "formatted_address",
        ]

    def get_formatted_address(self, obj):
        parts = [
            obj.street,
            obj.sub_district,
            obj.district,
            obj.city,
            obj.province,
            str(obj.postal_code)
        ]
        return ', '.join(part for part in parts if part).lower()

class UserProfileSerializer(serializers.ModelSerializer):
    address = UserAddressSerializer(source='addresses', many=True, read_only=True)
    initial = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone', 'address', 'initial']
        read_only_fields = ['id']

    def get_initial(self, obj):
        if not obj.full_name:
            return None

        parts = obj.full_name.strip().split()
        if len(parts) == 1:
            # Only one name → take first two letters
            initials = parts[0][:2]
        else:
            # Take first letter of first and last name
            initials = parts[0][0] + parts[-1][0]

        return initials.upper()


class AdminProfileSerializer(serializers.ModelSerializer):
    address = UserAddressSerializer(source='addresses', many=True, read_only=True)
    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'phone', 'address', 'is_staff']
        read_only_fields = ['id']


class UserRegistrationSerializer(UserCreateSerializer ):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ['email', 'full_name', 'password', 'phone']

    def validate(self, attrs):
        # Check if email already exists
        if User.objects.filter(email=attrs.get("email")).exists():
            raise serializers.ValidationError({
                "error": {
                    "type": "email",
                    "message": "Email sudah digunakan"
                }
            })
        
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        try:
            # If created via normal registration flow, enforce provider = email
            if 'auth_provider' not in validated_data:
                validated_data['auth_provider'] = 'email'
            user = User.objects.create_user(**validated_data)
            user.set_password(password)
            user.save()
            return user
        except IntegrityError:
            raise serializers.ValidationError({
                'error': {
                    'type': 'email',
                    'message': 'Email sudah digunakan'
                }
            })


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(email=email, password=password)
            if not user:
                raise serializers.ValidationError({
                    'error': {
                        'type': 'root',
                        'message': 'Kredensial tidak valid. Periksa kembali'
                    }
                })
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include email and password.')
        

class UserListSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    last_login = serializers.SerializerMethodField()

    class Meta:
        model = User
        exclude = ["password", "is_superuser"]

    def get_last_login(self, obj):
        if not obj.last_login:
            return None

        # Convert UTC → WIB (UTC+7)
        wib_time = obj.last_login + timedelta(hours=7)

        # Format to desired output
        return f"{wib_time.strftime('%d-%m-%Y %H:%M')} WIB"

    def get_role(self, obj):
        if obj.is_staff:
            return "Admin"
        return "Consumer"
    
    def get_url(self, obj):
        request = self.context.get('request')
        if not request:
            return raise_error(400, "Request context cannot be Null")
        base_url = get_base_url(True)

        return f"{base_url}/dashboard/users/{obj.id}"
    
class AdminUserDetailSerializer(serializers.ModelSerializer):
    formatted_date_joined = serializers.SerializerMethodField()
    formatted_last_login = serializers.SerializerMethodField()
    formatted_updated_at = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    address = UserAddressSerializer(source='addresses', many=True, read_only=True)
    phone = serializers.SerializerMethodField()

    def get_formatted_last_login(self, obj):
        if not obj.last_login:
            return None
        return self.convert_to_wib(obj.last_login)

    def get_formatted_updated_at(self, obj):
        if not obj.updated_at:
            return None
        return self.convert_to_wib(obj.updated_at)

    def get_formatted_date_joined(self, obj):
        if not obj.date_joined:
            return None
        return self.convert_to_wib(obj.date_joined)

    def get_role(self, obj):
        if obj.is_staff:
            return "Admin"
        return "Consumer"
    
    def get_phone(self, obj):
        local_phone = re.sub(r"^\+?62", "", obj.phone)
        return local_phone
    
    def convert_to_wib(self, dt):
        # Convert UTC → WIB (UTC+7)
        wib_time = dt + timedelta(hours=7)
        # Format to desired output
        return f"{wib_time.strftime('%d-%m-%Y %H:%M')} WIB"

    class Meta:
        model = User
        exclude = ["password", "date_joined", "last_login", "updated_at"]

class UserUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, validators=[validate_password])
    
    class Meta:
        model = User
        exclude = ["auth_provider", "last_login", "date_joined", "updated_at", "is_superuser", "groups", "user_permissions", "addresses"]
    
    def update(self, instance, validated_data):
        # Extract password if provided
        password = validated_data.pop('password', None)
        
        # Update all other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        # Only update password if provided
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance
    
class AdminUserUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(validators=[])
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, validators=[validate_password])
    address = CreateUserAddressSerializer(required=False, allow_null=True, many=True)

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "full_name",
            "phone",
            "is_active",
            "is_staff",
            "address",
        ]

    def validate(self, attrs):
        new_email = attrs.get("email")
        current_email = getattr(self.instance, "email", None)

        if new_email and new_email != current_email:
            if User.objects.filter(email=new_email).exists():
                raise serializers.ValidationError({
                    "error": {
                        "type": "email",
                        "message": "Email sudah dipakai oleh akun lain"
                    }
                })

        return attrs


    def update(self, instance, validated_data):
        address_data = validated_data.pop("address", None)
        password = validated_data.pop("password", None)

        try:
            with transaction.atomic():
                # Update basic user fields
                for attr, value in validated_data.items():
                    setattr(instance, attr, value)

                # Update password if included
                if password:
                    instance.set_password(password)

                instance.save()

                # Handle addresses safely
                if address_data is not None:
                    existing_addresses = instance.addresses.all()
                    existing_ids = set(existing_addresses.values_list("id", flat=True))
                    incoming_ids = set()

                    for addr in address_data:
                        addr_id = addr.get("id")
                        if addr_id and addr_id in existing_ids:
                            # Update existing address
                            addr_inst = existing_addresses.get(id=addr_id)
                            for k, v in addr.items():
                                if k == "id":
                                    continue
                                setattr(addr_inst, k, v)
                            addr_inst.save()
                            incoming_ids.add(addr_id)
                        else:
                            # Create new address
                            new_addr = UserAddress.objects.create(user=instance, **{k: v for k, v in addr.items() if k != "id"})
                            incoming_ids.add(new_addr.id)

                    # ✅ Delete addresses not included in request
                    addresses_to_delete = existing_ids - incoming_ids
                    if addresses_to_delete:
                        instance.addresses.filter(id__in=addresses_to_delete).delete()

                return instance

        except IntegrityError:
            raise serializers.ValidationError({
                "error": {"type": "db", "message": "Database error while updating user"}
            })

    

class AdminUserCreateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(validators=[])
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    address = CreateUserAddressSerializer(required=False, allow_null=True, many=True)

    class Meta:
        model = User
        fields = [
            "email",
            "password",
            "full_name",
            "phone",
            "is_active",
            "is_staff",
            "address",
        ]

    def validate(self, attrs):
        email = attrs.get("email")
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError({
                "error": {
                    "type": "email",
                    "message": "Email sudah dipakai"
                }
            })
        return attrs

    def create(self, validated_data):
        address_data = validated_data.pop("address", None)
        password = validated_data.pop("password")

        try:
            with transaction.atomic():
                email = validated_data.get("email")
                if email:
                    email = email.lower()

                user = User.objects.create_user(
                    email=email,
                    password=password,
                    full_name=validated_data.get("full_name", ""),
                    phone=validated_data.get("phone", None),
                    is_active=validated_data.get("is_active", True),
                    is_staff=validated_data.get("is_staff", False),
                    auth_provider=validated_data.get("auth_provider", "email"),
                )

                if address_data:
                    if isinstance(address_data, list):
                        objs = [UserAddress(user=user, **addr) for addr in address_data]
                        UserAddress.objects.bulk_create(objs)
                    elif isinstance(address_data, dict):
                        UserAddress.objects.create(user=user, **address_data)

                return user

        except IntegrityError:
            raise serializers.ValidationError({
                'error': {
                    'type': 'email',
                    'message': 'Email sudah digunakan'
                }
            })
