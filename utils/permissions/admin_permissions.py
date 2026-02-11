from rest_framework.permissions import IsAdminUser, SAFE_METHODS, BasePermission

class IsAdminOrReadOnly(IsAdminUser):
    """
    The request is authenticated as an admin user, or is a read-only request.
    """
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:  # GET, HEAD, OPTIONS
            return True
        return super().has_permission(request, view)
