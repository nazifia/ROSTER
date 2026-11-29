from django.core.management.base import BaseCommand

from roster.models import CustomUser


class Command(BaseCommand):
    help = (
        "Create or repair the superuser used to sign in to the Django admin site. "
        "Safe to run more than once."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--mobile",
            default="admin",
            help="Value for the user's mobile_number / login field (default: admin).",
        )
        parser.add_argument(
            "--password",
            default="admin123",
            help="Password to set when creating the user (default: admin123).",
        )
        parser.add_argument("--first-name", default="System")
        parser.add_argument("--last-name", default="Administrator")
        parser.add_argument(
            "--reset-password",
            action="store_true",
            help="Reset the password even if the user already has a usable one.",
        )

    def handle(self, *args, **options):
        mobile = options["mobile"]
        password = options["password"]

        user, created = CustomUser.objects.get_or_create(
            mobile_number=mobile,
            defaults={
                "first_name": options["first_name"],
                "last_name": options["last_name"],
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )

        changed = created
        for field in ("is_staff", "is_superuser", "is_active"):
            if not getattr(user, field):
                setattr(user, field, True)
                changed = True

        password_set = False
        if created or options["reset_password"] or not user.has_usable_password():
            user.set_password(password)
            changed = True
            password_set = True

        if changed:
            user.save()

        if created:
            self.stdout.write(self.style.SUCCESS(f"Created superuser '{mobile}'."))
        elif password_set:
            self.stdout.write(self.style.SUCCESS(f"Repaired superuser '{mobile}'."))
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"Superuser '{mobile}' already exists; flags verified. "
                    "Use --reset-password to change its password."
                )
            )

        if password_set:
            self.stdout.write(
                f"Sign in at /admin/ with mobile number '{mobile}' and password '{password}'."
            )
