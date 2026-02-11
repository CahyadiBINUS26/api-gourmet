from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.exceptions import AuthenticationFailed


class CookieJWTAuthentication(JWTAuthentication):
    """
    Custom JWT Authentication that reads token from cookies
    Falls back to Authorization header if cookie is not present
    """

    def authenticate(self, request):
        # Try to get token from cookie first
        raw_token = request.COOKIES.get('token')

        # If token exists in cookie, try to validate it
        if raw_token is not None:
            try:
                validated_token = self.get_validated_token(raw_token)
                return self.get_user(validated_token), validated_token
            except (InvalidToken, TokenError, AuthenticationFailed):
                # Cookie token is invalid or user is inactive, try Authorization header as fallback
                pass

        # If no token in cookie or cookie token is invalid, try Authorization header
        header = self.get_header(request)
        if header is None:
            return None
        
        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        # Validate the token from header
        try:
            validated_token = self.get_validated_token(raw_token)
            return self.get_user(validated_token), validated_token
        except (InvalidToken, TokenError, AuthenticationFailed):
            # Return None instead of raising exception
            # This allows public endpoints to work even with expired/inactive tokens
            return None