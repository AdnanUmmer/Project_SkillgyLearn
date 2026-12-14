from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme

from . import ratelimit as rl
from .forms import LoginForm, SignUpForm

LOGIN_WINDOW = 15 * 60
LOGIN_PER_EMAIL = 8
LOGIN_PER_IP = 30
SIGNUP_WINDOW = 60 * 60
SIGNUP_PER_IP = 10
RESET_WINDOW = 60 * 60
RESET_PER_IP = 5

TOO_MANY = "Too many attempts. Please wait 15 minutes and try again."


def _safe_next(request):
    nxt = request.POST.get("next") or request.GET.get("next")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return nxt
    return None


def signup(request):
    if request.user.is_authenticated:
        return redirect("courses:dashboard")
    ip = rl.client_ip(request)
    form = SignUpForm(request.POST or None)
    if request.method == "POST":
        if rl.is_limited("signup", ip, SIGNUP_PER_IP):
            form.add_error(None, "Too many sign-ups from this network. Please try again in an hour.")
        elif form.is_valid():
            rl.hit("signup", ip, SIGNUP_WINDOW)
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Welcome to Skillgy, {user.first_name}.")
            return redirect(_safe_next(request) or "courses:dashboard")
    return render(request, "accounts/signup.html", {"form": form, "next": _safe_next(request) or ""})


class SkillgyLoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        self._ip = rl.client_ip(request)
        self._email = (request.POST.get("username") or "").strip().lower()
        if rl.is_limited("login-ip", self._ip, LOGIN_PER_IP) or rl.is_limited("login-email", self._email, LOGIN_PER_EMAIL):
            # Unbound form: a locked-out request must never reach authenticate().
            form = self.form_class(request, initial={"username": self._email})
            return self.render_to_response(self.get_context_data(form=form, limit_error=TOO_MANY), status=429)
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        rl.hit("login-ip", self._ip, LOGIN_WINDOW)
        rl.hit("login-email", self._email, LOGIN_WINDOW)
        return super().form_invalid(form)

    def form_valid(self, form):
        rl.reset("login-email", self._email)
        return super().form_valid(form)


class SkillgyPasswordResetView(auth_views.PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/email/password_reset.txt"
    subject_template_name = "accounts/email/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")

    def post(self, request, *args, **kwargs):
        ip = rl.client_ip(request)
        if rl.is_limited("reset", ip, RESET_PER_IP):
            return self.render_to_response(
                self.get_context_data(form=self.form_class(), limit_error="Too many reset requests. Please try again in an hour."),
                status=429,
            )
        rl.hit("reset", ip, RESET_WINDOW)
        return super().post(request, *args, **kwargs)


class SkillgyPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")
