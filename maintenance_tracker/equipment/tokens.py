from django.contrib.auth.tokens import PasswordResetTokenGenerator


class AccountActivationTokenGenerator(PasswordResetTokenGenerator):
    """One-time email verification token.

    Including `is_active` in the hash means the link stops working as soon as
    the account has been activated, so it cannot be reused.
    """

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{timestamp}{user.is_active}{user.email}"


account_activation_token = AccountActivationTokenGenerator()
