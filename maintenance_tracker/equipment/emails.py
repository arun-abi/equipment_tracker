from django.core.mail import send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import account_activation_token


def send_verification_email(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = account_activation_token.make_token(user)
    link = request.build_absolute_uri(
        reverse("activate", kwargs={"uidb64": uid, "token": token})
    )
    name = user.first_name or user.email
    body = (
        f"Hello {name},\n\n"
        "Thanks for signing up for Maintenance Tracker.\n"
        "Please confirm your email address by opening this link:\n\n"
        f"{link}\n\n"
        "The link works once and expires in 3 days.\n"
        "If you did not create this account, you can ignore this email.\n"
    )
    send_mail(
        subject="Verify your email - Maintenance Tracker",
        message=body,
        from_email=None,
        recipient_list=[user.email],
    )