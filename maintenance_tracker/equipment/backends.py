from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailBackend(ModelBackend):
    """Log in with email + password (case-insensitive email).

    The normal username backend stays enabled too, so /admin/ still works
    with a username.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get("email")
        if not email or password is None:
            return None
        for user in User.objects.filter(email__iexact=email.strip()):
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        return None
