"""Run with:  python manage.py test"""
from django.contrib.auth.models import User
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import account_activation_token

EMAIL = "new@example.com"
PASSWORD = "Str0ng-pass-123"
SIGNUP_DATA = {
    "first_name": "New",
    "email": EMAIL,
    "password1": PASSWORD,
    "password2": PASSWORD,
}


class EmailVerificationTests(TestCase):
    def _signup(self):
        self.client.post(reverse("signup"), SIGNUP_DATA)
        return User.objects.get(email=EMAIL)

    def _link(self, user):
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = account_activation_token.make_token(user)
        return reverse("activate", kwargs={"uidb64": uid, "token": token})

    def test_signup_creates_inactive_user_and_sends_email(self):
        response = self.client.post(reverse("signup"), SIGNUP_DATA)
        self.assertRedirects(response, reverse("signup_done"))
        user = User.objects.get(email=EMAIL)
        self.assertFalse(user.is_active)
        self.assertEqual(user.username, EMAIL)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/activate/", mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, [EMAIL])

    def test_duplicate_email_rejected(self):
        User.objects.create_user("other", EMAIL, "pw-12345-abc")
        response = self.client.post(reverse("signup"), SIGNUP_DATA)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(email__iexact=EMAIL).count(), 1)

    def test_valid_link_activates_and_logs_in(self):
        user = self._signup()
        response = self.client.get(self._link(user))
        self.assertRedirects(response, reverse("dashboard"))
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertTrue(user.groups.filter(name="Manager").exists())

    def test_link_cannot_be_reused(self):
        user = self._signup()
        link = self._link(user)
        self.client.get(link)
        self.client.logout()
        self.assertEqual(self.client.get(link).status_code, 400)

    def test_bad_token_rejected(self):
        user = self._signup()
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        response = self.client.get(
            reverse("activate", kwargs={"uidb64": uid, "token": "bad-token"})
        )
        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_resend_sends_new_email_for_inactive_user(self):
        self._signup()
        mail.outbox.clear()
        self.client.post(reverse("resend_verification"), {"email": EMAIL})
        self.assertEqual(len(mail.outbox), 1)

    def test_resend_unknown_email_sends_nothing(self):
        response = self.client.post(
            reverse("resend_verification"), {"email": "nobody@example.com"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)


class EmailLoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "u1", "Person@Example.com", "pw-12345-abc"
        )

    def _login(self, email, password):
        return self.client.post(
            reverse("login"), {"email": email, "password": password}
        )

    def test_login_with_email(self):
        response = self._login("Person@Example.com", "pw-12345-abc")
        self.assertRedirects(response, reverse("dashboard"))

    def test_email_is_case_insensitive(self):
        response = self._login("person@example.com", "pw-12345-abc")
        self.assertRedirects(response, reverse("dashboard"))

    def test_unknown_email_asks_to_sign_up(self):
        response = self._login("nobody@example.com", "whatever-123")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No account found")
        self.assertContains(response, reverse("signup"))

    def test_wrong_password_message(self):
        response = self._login("person@example.com", "wrong-pass-999")
        self.assertContains(response, "Incorrect password")

    def test_unverified_account_message(self):
        self.user.is_active = False
        self.user.save()
        response = self._login("person@example.com", "pw-12345-abc")
        self.assertContains(response, "not verified")

    def test_username_does_not_work_on_login_page(self):
        response = self._login("u1", "pw-12345-abc")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
