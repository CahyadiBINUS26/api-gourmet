from djoser.email import PasswordResetEmail, PasswordChangedConfirmationEmail
from django.conf import settings

class CustomPasswordResetEmail(PasswordResetEmail):
    template_name = 'email/resetPasswordEmail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get the frontend URL from environment or use default
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        # Construct full URL pointing to frontend reset password page
        uid = context.get('uid')
        token = context.get('token')
        context['url'] = f"{frontend_url}/auth/reset-password/{uid}/{token}"
        return context

class CustomPasswordResetConfirm(PasswordChangedConfirmationEmail):
    template_name = 'email/passwordChangedConfirmEmail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context