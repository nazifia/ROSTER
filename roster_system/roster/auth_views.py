from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser


@csrf_protect
def custom_login(request):
    if request.user.is_authenticated:
        return redirect("roster:dashboard")

    if request.method == "POST":
        mobile_number = request.POST.get("mobile_number", "").strip()
        password = request.POST.get("password", "")
        remember_me = request.POST.get("remember_me")

        if not mobile_number or not password:
            messages.error(request, "Please enter both mobile number and password.")
            return render(request, "roster/login.html")

        user = authenticate(request, username=mobile_number, password=password)

        if user is not None:
            if user.is_active:
                login(request, user)

                if not remember_me:
                    request.session.set_expiry(0)

                messages.success(
                    request, f"Welcome, {user.get_full_name() or user.mobile_number}!"
                )

                next_url = request.GET.get("next") or request.POST.get("next")
                if next_url:
                    return redirect(next_url)
                return redirect("roster:dashboard")
            else:
                messages.error(
                    request, "Your account is inactive. Please contact administrator."
                )
        else:
            messages.error(request, "Invalid mobile number or password.")

    return render(request, "roster/login.html")


@login_required
def custom_logout(request):
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect("roster:login")


@csrf_protect
def register(request):
    if request.user.is_authenticated:
        return redirect("roster:dashboard")

    if request.method == "POST":
        mobile_number = request.POST.get("mobile_number", "").strip()
        password1 = request.POST.get("password1", "")
        password2 = request.POST.get("password2", "")
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()

        errors = []

        if not mobile_number:
            errors.append("Mobile number is required.")
        elif CustomUser.objects.filter(mobile_number=mobile_number).exists():
            errors.append("A user with this mobile number already exists.")

        if not password1:
            errors.append("Password is required.")
        elif len(password1) < 8:
            errors.append("Password must be at least 8 characters long.")

        if password1 != password2:
            errors.append("Passwords do not match.")

        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, "roster/register.html")

        try:
            user = CustomUser.objects.create_user(
                mobile_number=mobile_number,
                password=password1,
                first_name=first_name,
                last_name=last_name,
                email=email if email else None,
            )

            login(request, user)
            messages.success(
                request,
                f"Account created successfully! Welcome, {user.get_full_name() or user.mobile_number}!",
            )
            return redirect("roster:dashboard")

        except Exception as e:
            messages.error(request, f"Error creating account: {str(e)}")

    return render(request, "roster/register.html")
