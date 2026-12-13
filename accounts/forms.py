import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, required=False, label="Last name")
    phone = forms.CharField(
        max_length=15, label="Mobile number",
        help_text="10-digit Indian mobile. We use it only to confirm your seat.",
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email", "phone", "job_title", "company"]
        labels = {"job_title": "Job title (optional)", "company": "Company (optional)"}

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Try logging in.")
        return email

    def clean_phone(self):
        digits = re.sub(r"\D", "", self.cleaned_data["phone"])
        if digits.startswith("91") and len(digits) == 12:
            digits = digits[2:]
        if not re.fullmatch(r"[6-9]\d{9}", digits):
            raise forms.ValidationError("Enter a valid 10-digit Indian mobile number.")
        return f"+91{digits}"


class LoginForm(AuthenticationForm):
    username = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}))

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()
