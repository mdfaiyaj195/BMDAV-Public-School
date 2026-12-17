from .models import Notice, SEOSetting, WelcomePopup, brandInformation, brandLogo


def brand_info(request):
    brand = brandInformation.objects.first()
    logo = brandLogo.objects.order_by("-create_date", "-id").first()
    seo = SEOSetting.objects.order_by("-created_at", "-id").first()
    header_notices = Notice.objects.filter(
        status=True,
        category="notice",
    ).order_by("-publish_date", "-id")[:8]
    welcome_popup = None
    if request.resolver_match and request.resolver_match.url_name == "index":
        welcome_popup = WelcomePopup.objects.filter(
            status=True,
        ).order_by("-created_at", "-id").first()

    return {
        "brand": brand,
        "logo": logo,
        "seo": seo,
        "header_notices": header_notices,
        "welcome_popup": welcome_popup,
    }

