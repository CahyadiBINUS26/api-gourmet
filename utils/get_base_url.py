from django.conf import settings

def get_base_url(is_admin_page: bool = False) ->str:
    if settings.DEBUG:
        if is_admin_page:
            return 'http://localhost:8080'
        return 'http://localhost:3000'
    else:
        if is_admin_page:
            return getattr(settings, 'ADMIN_URL', 'http://localhost:8080')
        return getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')