from .models import WelcomePopup, brandInformation, brandLogo


def brand_info(request):
    brand = brandInformation.objects.first()
    logo = brandLogo.objects.order_by("-create_date", "-id").first()
    welcome_popup = None
    if request.resolver_match and request.resolver_match.url_name == "index":
        welcome_popup = WelcomePopup.objects.filter(
            status=True,
        ).order_by("-created_at", "-id").first()

    return {
        "brand": brand,
        "logo": logo,
        "welcome_popup": welcome_popup,
    }

