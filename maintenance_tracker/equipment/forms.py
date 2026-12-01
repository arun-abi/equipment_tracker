import uuid

from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, User

from .models import Equipment, FaultRecord, PMRecord


class SignUpForm(UserCreationForm):
    """Sign-up form. New users start as view-only (Manager group)."""

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["first_name", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        # Django still needs a unique username internally; the email is used.
        email = user.email
        user.username = email if len(email) <= 150 else uuid.uuid4().hex
        user.is_active = False  # activated after the email link is opened
        if commit:
            user.save()
            group, _ = Group.objects.get_or_create(name="Manager")
            user.groups.add(group)
        return user


class ResendVerificationForm(forms.Form):
    email = forms.EmailField()


class EmailLoginForm(forms.Form):
    """Login with email + password. Tells the user what went wrong."""

    email = forms.EmailField(widget=forms.EmailInput(attrs={"autofocus": True}))
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        self.error_kind = None  # "no_account", "inactive" or "invalid"
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("password")
        if not email or not password:
            return cleaned

        accounts = User.objects.filter(email__iexact=email.strip())
        if not accounts.exists():
            self.error_kind = "no_account"
            raise forms.ValidationError(
                "No account found with this email. Please sign up first."
            )

        self.user_cache = authenticate(self.request, email=email, password=password)
        if self.user_cache is None:
            if any(a.check_password(password) and not a.is_active for a in accounts):
                self.error_kind = "inactive"
                raise forms.ValidationError(
                    "Your email is not verified yet. Open the link we emailed you."
                )
            self.error_kind = "invalid"
            raise forms.ValidationError("Incorrect password. Please try again.")
        return cleaned

    def get_user(self):
        return self.user_cache


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, **kwargs):
        kwargs.setdefault("format", "%Y-%m-%d")
        super().__init__(**kwargs)


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = [
            "tag_no", "name", "category", "location", "make", "model_no",
            "serial_no", "rating", "installation_date", "status",
            "ppm_period_days", "notes",
        ]
        widgets = {
            "installation_date": DateInput(),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }


class PMRecordForm(forms.ModelForm):
    class Meta:
        model = PMRecord
        fields = ["date", "work_done", "remarks"]
        widgets = {
            "date": DateInput(),
            "work_done": forms.Textarea(attrs={"rows": 4}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
        }


class FaultRecordForm(forms.ModelForm):
    class Meta:
        model = FaultRecord
        fields = [
            "date", "fault_diagnosed", "action_taken", "fixed_by",
            "downtime_hours", "resolved",
        ]
        widgets = {
            "date": DateInput(),
            "action_taken": forms.Textarea(attrs={"rows": 4}),
        }
