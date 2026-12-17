import os
import logging
from smtplib import SMTPException
from django.conf import settings
from django.db import transaction
from django.shortcuts import redirect, render, get_object_or_404
from django.http import FileResponse, Http404, HttpResponse
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.core.mail import BadHeaderError
from django.core.validators import EmailValidator
from django.utils.dateparse import parse_date
from School.forms import InfrastructureForm
from School.models import Carousel, Event, Notice, SchoolMessage, SEOSetting, StudentEnquiry, brandInformation, brandLogo, Gallery, Profile, WelcomePopup, Infrastructure, AdmissionDocuments
from django.core.mail import send_mail
from random import randint

logger = logging.getLogger(__name__)

def fee_structure(request):
    documents = AdmissionDocuments.objects.order_by("-updated_at", "-id").first()
    return render(request, "Home/Menus/fee-structure.html", {
        "admission_documents": documents,
    })


def admission_forms(request):
    documents = AdmissionDocuments.objects.order_by("-updated_at", "-id").first()
    return render(request, "Home/Menus/admission-forms.html", {
        "admission_documents": documents,
    })


def _is_content_editor(user):
    return Profile.objects.filter(user=user, role="content_editor").exists()


def Login(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        if not email or not password:
            return render(request, "Home/index.html", {
                "error": "Please enter your email and password.",
                "show_login_modal": True,
            })

        user_model = get_user_model()

        try:
            user_obj = user_model.objects.get(email__iexact=email)
        except user_model.DoesNotExist:
            return render(request, "Home/index.html", {
                "error": "Invalid Email or Password",
                "show_login_modal": True,
            })

        user = authenticate(
            request,
            username=user_obj.username,
            password=password
        )

        if user is None:
            return render(request, "Home/index.html", {
                "error": "Invalid Email or Password",
                "show_login_modal": True,
            })

        otp = str(randint(100000,999999))

        request.session["otp"] = otp
        request.session["user_id"] = user.id

        # send_mail(
        #     subject="School Management System - Login OTP",
        #     message=f"""
        #     Dear User,  
        #     Your One-Time Password (OTP) for login is:{otp}
        #     This OTP is valid for 5 minutes.

        #     Please do not share this OTP with anyone.

        #     Regards,
        #     School Management System
        #     """,

        #     from_email=settings.EMAIL_HOST_USER,
        #     recipient_list=[user.email],
        #     fail_silently=False
        # )

        return render(request, "Home/index.html", {
            "show_otp_modal": True,
            "show_otp": otp,
            "email": email
        })

    return render(request,"Admin/login.html")

def VerifyOTP(request):

    if request.method == "POST":

        otp = request.POST.get("otp")
        session_otp = request.session.get("otp")

        if session_otp is None:
            return render(request, "Home/index.html", {
                "error": "OTP session expired. Please login again.",
                "show_login_modal": True,
            })

        if otp == session_otp:

            user = get_user_model().objects.get(
                id=request.session.get("user_id")
            )

            login(request, user)

            request.session["username"] = user.username
            request.session["name"] = user.username
            request.session["email"] = user.email

            request.session.pop("otp", None)
            request.session.pop("user_id", None)

            return redirect(
                "content_creator_dashboard"
                if _is_content_editor(user)
                else "dashboard"
            )

        return render(request, "Home/index.html", {
            "show_otp_modal": True,
            "error": "Invalid OTP"
        })

    return redirect("index")

def Logout(request):
    # clear session variables
    request.session.flush()
    return redirect('index')

def userlist(request):
    users = get_user_model().objects.select_related('profile').all().order_by('username')

    return render(request, 'Admin/userlist.html', {
        'users': users
    })


@require_POST
def delete_user(request, user_id):
    user = get_object_or_404(get_user_model(), id=user_id)
    username = user.username
    user.delete()
    messages.success(request, f"User {username} deleted successfully.")
    return redirect('userlist')


def add_user(request):

    if request.method == "POST":
        user_model = get_user_model()

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        company_name = request.POST.get('company_name', '').strip()
        role = request.POST.get('role', 'admin').strip()
        status = request.POST.get('status', 'Active')
        profile_image = request.FILES.get('profile')

        if role not in dict(Profile.ROLE_CHOICES):
            messages.error(request, "Please select a valid role.")
            return redirect('add-user')

        # Password check
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('add-user')

        # Username check
        if user_model.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")
            return redirect('add-user')

        # Email check
        if user_model.objects.filter(email=email).exists():
            messages.error(request, "Email already exists.")
            return redirect('add-user')

        with transaction.atomic():

            # Create Django User
            user = user_model.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            # Create Profile
            Profile.objects.create(
                user=user,
                phone=phone,
                address=address,
                company_name=company_name,
                role=role,
                status=status,
                profile=profile_image
            )

        messages.success(request, "User added successfully!")
        return redirect('userlist')

    return render(request, 'Admin/add_user.html', {
        'role_choices': Profile.ROLE_CHOICES,
    })


def edit_user(request, user_id):
    user = get_object_or_404(get_user_model(), id=user_id)
    profile = Profile.objects.filter(user=user).first()

    if request.method == "POST":
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        company_name = request.POST.get('company_name', '').strip()
        role = request.POST.get('role', 'admin').strip()
        status = request.POST.get('status', 'Active')
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email:
            messages.error(request, "Username and email are required.")
            return redirect('edit-user', user_id=user.id)

        if role not in dict(Profile.ROLE_CHOICES):
            messages.error(request, "Please select a valid role.")
            return redirect('edit-user', user_id=user.id)

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect('edit-user', user_id=user.id)

        if password and len(password) < 8:
            messages.error(request, "New password must be at least 8 characters.")
            return redirect('edit-user', user_id=user.id)

        user_model = get_user_model()
        if user_model.objects.filter(username=username).exclude(id=user.id).exists():
            messages.error(request, "Username already exists.")
            return redirect('edit-user', user_id=user.id)

        if user_model.objects.filter(email=email).exclude(id=user.id).exists():
            messages.error(request, "Email already exists.")
            return redirect('edit-user', user_id=user.id)

        with transaction.atomic():
            user.username = username
            user.email = email
            if password:
                user.set_password(password)
            user.save()

            profile, _ = Profile.objects.get_or_create(user=user)
            profile.phone = phone
            profile.address = address
            profile.company_name = company_name
            profile.role = role
            profile.status = status
            if request.FILES.get('profile'):
                profile.profile = request.FILES['profile']
            profile.save()

        messages.success(request, "User updated successfully.")
        return redirect('userlist')

    return render(request, 'Admin/edit_user.html', {
        'user': user,
        'profile': profile,
        'role_choices': Profile.ROLE_CHOICES,
    })

#===================================================================
#======================== Home views ==============================
#===================================================================
def index(request):
    crousels = Carousel.objects.all().order_by("-id")
    messages_list = SchoolMessage.objects.all().order_by("-id")
    notices = Notice.objects.filter(status=True, category="notice").order_by('-publish_date', '-id')[:8]
    news = Notice.objects.filter(status=True, category="news").order_by('-publish_date', '-id')[:5]
    events = Event.objects.filter(status=True).order_by("-id")
    gallerys = Gallery.objects.all()
    infrastructure_list = Infrastructure.objects.order_by("id")

    return render(request, 'Home/index.html', {
        'crousel_list': crousels,
        'notice_list': notices,
        'news_list': news,
        'messages_list': messages_list,
        'events': events,
        'gallery': gallerys,
        'infrastructure_list': infrastructure_list,
    })


def facilities(request):
    infrastructure_list = Infrastructure.objects.order_by("id")
    return render(request, "Home/Menus/facilities.html", {
        "infrastructure_list": infrastructure_list,
    })


def infrastructure_detail(request, id):
    infrastructure = get_object_or_404(Infrastructure, id=id)
    return render(request, "Home/Menus/infrastructure_detail.html", {
        "infrastructure": infrastructure,
    })


def about_school(request):
    campus_images = list(Carousel.objects.exclude(image="").order_by("-created_at")[:2])
    return render(request, "Home/Menus/about.html", {
        "hero_image": campus_images[0] if campus_images else None,
        "history_image": campus_images[1] if len(campus_images) > 1 else None,
    })


def leadership_message(request, role):
    role_pages = {
        "chairman": {
            "title": "Chairman",
            "template": "Home/Menus/chairman-message.html",
            "index": "01",
        },
        "director": {
            "title": "Director",
            "template": "Home/Menus/director-message.html",
            "index": "02",
        },
        "principal": {
            "title": "Principal",
            "template": "Home/Menus/principal-message.html",
            "index": "03",
        },
    }
    page = role_pages.get(role)
    if page is None:
        raise Http404("Leadership message page not found.")

    message = SchoolMessage.objects.filter(role=role).order_by("-create_date", "-id").first()
    return render(request, page["template"], {
        "message": message,
        "role_title": page["title"],
        "role_index": page["index"],
    })


def media_gallery(request):
    return redirect("photo-media-gallery")


def photo_media_gallery(request):
    photo_gallery = Gallery.objects.filter(
        status=True,
        image__isnull=False,
    ).exclude(image="").order_by("-create_date", "-id")
    events = Event.objects.filter(status=True).order_by("-create_date", "-id")
    return render(request, "Home/Menus/photo-gallery.html", {
        "photo_gallery": photo_gallery,
        "events": events,
    })


def video_media_gallery(request):
    video_gallery = Gallery.objects.filter(
        status=True,
        video__isnull=False,
    ).exclude(video="").order_by("-create_date", "-id")
    events = Event.objects.filter(status=True).order_by("-create_date", "-id")
    return render(request, "Home/Menus/video-gallery.html", {
        "video_gallery": video_gallery,
        "events": events,
    })


def contact(request):
    contact_form = {
        "name": "",
        "email": "",
        "phone": "",
        "subject": "",
        "message": "",
    }

    if request.method == "POST":
        contact_form = {
            "name": request.POST.get("name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "subject": request.POST.get("subject", "").strip(),
            "message": request.POST.get("message", "").strip(),
        }
        if not contact_form["name"] or not contact_form["email"] or not contact_form["subject"] or not contact_form["message"]:
            messages.error(request, "Please complete all required fields.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=400)

        try:
            EmailValidator()(contact_form["email"])
        except ValidationError:
            messages.error(request, "Please enter a valid email address.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=400)

        if len(contact_form["name"]) > 150 or len(contact_form["email"]) > 254 or len(contact_form["subject"]) > 150 or len(contact_form["phone"]) > 30:
            messages.error(request, "Please check the length of the information entered.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=400)

        brand = brandInformation.objects.first()
        if not brand or not brand.email:
            messages.error(request, "The school email address is not available. Please contact the school by phone.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=503)

        email_body = "\n".join((
            f"Name: {contact_form['name']}",
            f"Email: {contact_form['email']}",
            f"Phone: {contact_form['phone'] or 'Not provided'}",
            f"Subject: {contact_form['subject']}",
            "",
            contact_form["message"],
        ))
        try:
            sent_count = send_mail(
                subject=f"Website enquiry: {contact_form['subject']}",
                message=email_body,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[brand.email],
                fail_silently=False,
            )
        except (BadHeaderError, SMTPException, OSError):
            logger.exception("Unable to send a website contact enquiry.")
            messages.error(request, "Your enquiry could not be sent right now. Please contact the school by phone or email.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=503)

        if sent_count != 1:
            logger.error("The email backend did not send the website contact enquiry.")
            messages.error(request, "Your enquiry could not be sent right now. Please contact the school by phone or email.")
            return render(request, "Home/Menus/contact.html", {"contact_form": contact_form}, status=503)

        messages.success(request, "Thank you. Your enquiry has been sent to the school.")
        return redirect("contact")

    return render(request, "Home/Menus/contact.html", {"contact_form": contact_form})


def student_enquiry(request):
    if request.method == "POST":
        enquiry = {
            "student_name": request.POST.get("student_name", "").strip(),
            "Guardian_name": request.POST.get("Guardian_name", "").strip(),
            "applying_for_class": request.POST.get("applying_for_class", "").strip(),
            "dob": request.POST.get("dob", "").strip(),
            "gender": request.POST.get("gender", "").strip(),
            "mobile": request.POST.get("mobile", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "previous_school": request.POST.get("previous_school", "").strip(),
            "residential_address": request.POST.get("residential_address", "").strip(),
            "message": request.POST.get("message", "").strip(),
        }
        errors = {}
        required_fields = {
            "student_name": "Student's full name",
            "Guardian_name": "Parent/Guardian name",
            "applying_for_class": "Class applying for",
            "mobile": "Mobile number",
            "email": "Email address",
            "message": "Your enquiry",
        }
        for field, label in required_fields.items():
            if not enquiry[field]:
                errors[field] = f"{label} is required."

        max_lengths = {
            "student_name": 200,
            "Guardian_name": 200,
            "applying_for_class": 500,
            "mobile": 15,
            "email": 254,
            "previous_school": 500,
        }
        for field, max_length in max_lengths.items():
            if len(enquiry[field]) > max_length:
                errors[field] = f"Please enter no more than {max_length} characters."

        if enquiry["email"] and "email" not in errors:
            try:
                EmailValidator()(enquiry["email"])
            except ValidationError:
                errors["email"] = "Enter a valid email address."

        gender_choices = dict(StudentEnquiry.GENDER_CHOICES)
        if enquiry["gender"] and enquiry["gender"] not in gender_choices:
            errors["gender"] = "Select a valid gender."

        date_of_birth = parse_date(enquiry["dob"]) if enquiry["dob"] else None
        if enquiry["dob"] and date_of_birth is None:
            errors["dob"] = "Enter a valid date of birth."

        if not errors:
            StudentEnquiry.objects.create(
                student_name=enquiry["student_name"],
                Guardian_name=enquiry["Guardian_name"],
                applying_for_class=enquiry["applying_for_class"],
                dob=date_of_birth,
                gender=enquiry["gender"] or None,
                mobile=enquiry["mobile"],
                email=enquiry["email"] or None,
                previous_school=enquiry["previous_school"] or None,
                residential_address=enquiry["residential_address"] or None,
                message=enquiry["message"],
            )

            email_body = "\n".join((
                f"Dear {enquiry['Guardian_name']},",
                "",
                "Thank you for contacting B.M. DAV Public School.",
                "We have received your student admission enquiry:",
                f"Student name: {enquiry['student_name']}",
                f"Class applying for: {enquiry['applying_for_class']}",
                "",
                "Our school team will review your enquiry and contact you if more information is needed.",
                "",
                "Admissions Team",
                "B.M. DAV Public School",
            ))
            email_sent = False
            try:
                sent_count = send_mail(
                    subject="Student enquiry received - B.M. DAV Public School",
                    message=email_body,
                    from_email=settings.EMAIL_HOST_USER,
                    recipient_list=[enquiry["email"]],
                    fail_silently=False,
                )
            except (BadHeaderError, SMTPException, OSError):
                logger.exception("Unable to send a student enquiry confirmation email.")
            else:
                email_sent = sent_count == 1
                if not email_sent:
                    logger.error("The email backend did not send the student enquiry confirmation email.")

            if email_sent:
                messages.success(
                    request,
                    f"Your enquiry was submitted. A confirmation email was sent to {enquiry['email']}.",
                )
            else:
                messages.error(
                    request,
                    "Your enquiry was saved, but we couldn't send the confirmation email. "
                    "Please contact the school by phone or email.",
                )
            return redirect("student-enquiry")
    else:
        enquiry = {}
        errors = {}

    return render(request, "Home/Menus/student-enquiry.html", {
        "enquiry": enquiry,
        "errors": errors,
    })


def seo_settings(request):

    seo_settings = SEOSetting.objects.all().order_by('-created_at')

    if request.method == "POST":

        SEOSetting.objects.create(
            meta_title=request.POST.get('meta_title'),
            meta_description=request.POST.get('meta_description'),
            meta_keywords=request.POST.get('meta_keywords', ''),
            canonical_url=request.POST.get('canonical_url', ''),
            og_title=request.POST.get('og_title', ''),
            og_description=request.POST.get('og_description', ''),
            og_image=request.FILES.get('og_image'),
            google_verification=request.POST.get('google_verification', ''),
            robots_index=request.POST.get('robots_index') == 'on',
            robots_follow=request.POST.get('robots_follow') == 'on',
        )

        messages.success(request, "SEO Settings Added Successfully!")
        return redirect('seo_settings')

    return render(request, 'Admin/seo_settings.html', {
        'seo_settings': seo_settings
    })


def edit_seo_settings(request, id):

    item = get_object_or_404(SEOSetting, id=id)

    if request.method == "POST":

        item.meta_title = request.POST.get('meta_title')
        item.meta_description = request.POST.get('meta_description')
        item.meta_keywords = request.POST.get('meta_keywords', '')
        item.canonical_url = request.POST.get('canonical_url', '')
        item.og_title = request.POST.get('og_title', '')
        item.og_description = request.POST.get('og_description', '')
        item.google_verification = request.POST.get('google_verification', '')

        if request.FILES.get('og_image'):
            item.og_image = request.FILES.get('og_image')

        item.robots_index = request.POST.get('robots_index') == 'on'
        item.robots_follow = request.POST.get('robots_follow') == 'on'

        item.save()

        messages.success(request, "SEO Settings Updated Successfully!")
        return redirect('seo_settings')

    return redirect('seo_settings')


def delete_seo_settings(request, id):

    if request.method == "POST":
        item = get_object_or_404(SEOSetting, id=id)

        if item.og_image:
            item.og_image.delete(save=False)

        item.delete()

        messages.success(request, "SEO Settings Deleted Successfully!")

    return redirect('seo_settings')



#===================================================================
#======================== Admin views ==============================
#===================================================================
@login_required
def student_enquiry_list(request):
    enquiries = StudentEnquiry.objects.order_by("-created_at", "-id")
    return render(request, "Admin/student_enquiries.html", {
        "enquiries": enquiries,
    })


@login_required
def student_enquiry_detail(request, enquiry_id):
    enquiry = get_object_or_404(StudentEnquiry, id=enquiry_id)
    return render(request, "Admin/student_enquiry_detail.html", {
        "enquiry": enquiry,
    })


@login_required
@require_POST
def delete_student_enquiry(request, enquiry_id):
    enquiry = get_object_or_404(StudentEnquiry, id=enquiry_id)
    enquiry.delete()
    messages.success(request, "Student enquiry deleted successfully.")
    return redirect("student_enquiry_list")


@login_required
def dashboard(request):
    total_banners = Carousel.objects.count()
    active_banners = Carousel.objects.filter(status="Active").count()
    total_notices = Notice.objects.count()
    published_notices = Notice.objects.filter(status=True).count()
    total_messages = SchoolMessage.objects.count()
    total_activities = Event.objects.count()
    active_activities = Event.objects.filter(status=True).count()
    total_gallery_items = Gallery.objects.count()
    active_gallery_items = Gallery.objects.filter(status=True).count()
    total_profiles = Profile.objects.count()
    total_enquiries = StudentEnquiry.objects.count()

    recent_notices = Notice.objects.order_by('-publish_date', '-id')[:6]
    recent_activities = Event.objects.order_by('-create_date', '-id')[:6]
    recent_updates_count = recent_notices.count() + recent_activities.count()

    return render(request, 'Admin/index.html', {
        'total_banners': total_banners,
        'active_banners': active_banners,
        'total_notices': total_notices,
        'published_notices': published_notices,
        'total_messages': total_messages,
        'total_activities': total_activities,
        'active_activities': active_activities,
        'total_gallery_items': total_gallery_items,
        'active_gallery_items': active_gallery_items,
        'total_profiles': total_profiles,
        'total_enquiries': total_enquiries,
        'recent_notices': recent_notices,
        'recent_activities': recent_activities,
        'recent_updates_count': recent_updates_count,
    })

def Brand_info(request):

    # Get existing brandinfo data
    brand_info = brandInformation.objects.first()

    if request.method == "POST":
        brand_name = request.POST.get("brand_name")
        about_brand = request.POST.get("about_brand")
        primary_phone = request.POST.get("primary_phone")
        secondary_phone = request.POST.get("secondary_phone")
        email = request.POST.get("email")
        address = request.POST.get("address")
        fb_link = request.POST.get("fb_link")
        yt_link = request.POST.get("yt_link")
        inst_link = request.POST.get("inst_link")
        twitter_link = request.POST.get("twitter_link")

        if brand_info:
            # Update existing brandInformation object
            brand_info.brand_name = brand_name
            brand_info.about_brand = about_brand
            brand_info.primary_phone = primary_phone
            brand_info.secondary_phone = secondary_phone
            brand_info.email = email
            brand_info.address = address
            brand_info.fb_link = fb_link
            brand_info.yt_link = yt_link
            brand_info.inst_link = inst_link
            brand_info.twitter_link = twitter_link
            brand_info.save()

            messages.success(request, "Brand Information Updated Successfully!")

        else:
            # Create a new brandInformation object and save it to the database
            brand_info = brandInformation(
                brand_name=brand_name,
                about_brand=about_brand,
                primary_phone=primary_phone,
                secondary_phone=secondary_phone,
                email=email,
                address=address,
                fb_link=fb_link,
                yt_link=yt_link,
                inst_link=inst_link,
                twitter_link=twitter_link
            )
            brand_info.save()
            messages.success(request, "Brand Information Added Successfully!")
        return redirect('brand-info')
            
    return render(request, 'Admin/add_brand_information.html', {
        'brand_info': brand_info
    })

def Brand_logo(request):

    if request.method == "POST":
        logo = request.FILES.get("logo")
        favicon = request.FILES.get("favicon")

        if logo is not None or favicon is not None:
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)

            brand_logo = brandLogo()
            if logo is not None:
                brand_logo.logo = logo
            if favicon is not None:
                brand_logo.favicon = favicon
            brand_logo.save()
            messages.success(request, 'Brand logo uploaded successfully.')
            return redirect('brand-logo')

    brand = brandLogo.objects.all().order_by('-create_date')
    return render(request, 'Admin/brand_logo.html', {'brand_logo': brand})

def delete_brand_logo(request, logo_id):
    try:
        brand_logo = brandLogo.objects.get(id=logo_id)
        brand_logo.delete()
    except brandLogo.DoesNotExist:
        pass  # Handle the case where the logo does not exist

    return redirect('brand-logo')

def add_crousel(request):
    crousels = Carousel.objects.all().order_by("-created_at")
    if request.method == "POST":
        title = request.POST.get("title", '').strip()
        image = request.FILES.get("image")
        status = request.POST.get("status", "Active")

        if len(title) > 100:
            messages.error(request, "Title must be 100 characters or fewer.")
        elif not image:
            messages.error(request, "Please select an image for the banner.")
        elif status not in ("Active", "Inactive"):
            messages.error(request, "Please select a valid banner status.")
        else:
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
            Carousel.objects.create(
                title=title,
                image=image,
                status=status,
            )
            messages.success(request, 'Carousel added successfully.')
            return redirect('crousel')
    return render(request, 'Admin/crousel_list.html', {'crousel_list': crousels})

def delete_crousel(request, crousel_id):
    try:
        crousel = Carousel.objects.filter(id=crousel_id).first()
        if crousel:
            crousel.delete()
            messages.success(request, "Crousel delete Successfully")
            return redirect('crousel')
    except Carousel.DoesNotExist:
        messages.error(request, "Crousel not found.")
        return redirect('crousel')

# Notice List
def Notice_list(request):
    notice_list = Notice.objects.all().order_by("-id")
    return render(request, "Admin/notice_list.html", {
        "notice_list": notice_list
    })

# Add Notice
def Add_notice(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        category = request.POST.get("category", "notice")
        image = request.FILES.get("image")
        status = True if request.POST.get("status") else False

        if len(title) > 255:
            messages.error(request, "Title must be 255 characters or fewer.")
        elif category not in dict(Notice.CATEGORY_CHOICES):
            messages.error(request, "Please select a valid notice category.")
        else:
            Notice.objects.create(
                title=title or None,
                description=description,
                category=category,
                image=image,
                status=status
            )

            messages.success(request, "Notice Added Successfully")

    return redirect("notice_list")


# Edit Notice
def Edit_notice(request, id):

    notice = get_object_or_404(Notice, id=id)

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        category = request.POST.get("category", "notice")

        if len(title) > 255:
            messages.error(request, "Title must be 255 characters or fewer.")
            return redirect("notice_list")
        if category not in dict(Notice.CATEGORY_CHOICES):
            messages.error(request, "Please select a valid notice category.")
            return redirect("notice_list")

        notice.title = title or None
        notice.description = request.POST.get("description", "").strip()
        notice.category = category

        if request.FILES.get("image"):
            notice.image = request.FILES.get("image")

        notice.status = True if request.POST.get("status") else False

        notice.save()

        messages.success(request, "Notice Updated Successfully")

    return redirect("notice_list")


# Delete Notice
def Delete_notice(request, id):

    notice = get_object_or_404(Notice, id=id)

    notice.delete()

    messages.success(request, "Notice Deleted Successfully")

    return redirect("notice_list")


def download_notice(request, notice_id):
    notice = get_object_or_404(Notice, id=notice_id)

    if not notice.image:
        raise Http404("Notice file not found")

    response = FileResponse(notice.image.open('rb'), content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{os.path.basename(notice.image.name)}"'
    return response

def list_school_message(request):
    messages_list = SchoolMessage.objects.all().order_by('-create_date')
    return render(request, 'Admin/Schoolmessage.html', {
        'messages_list': messages_list,
        'role_choices': SchoolMessage.ROLE_CHOICES,
    })

def add_school_message(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        role = request.POST.get("role", "").strip()
        image = request.FILES.get("image")
        message = request.POST.get("message", "").strip()

        if role not in dict(SchoolMessage.ROLE_CHOICES):
            messages.error(request, "Please select a valid school message role.")
            return redirect("school-message-list")

        SchoolMessage.objects.create(
            name=name,
            role=role,
            image=image,
            message=message
        )

        messages.success(request, "School Message Added Successfully")

    return redirect("school-message-list")


def edit_school_message(request, id):
    school_message = get_object_or_404(SchoolMessage, id=id)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        role = request.POST.get("role", "").strip()
        message = request.POST.get("message", "").strip()

        if not name or not message:
            messages.error(request, "Name and message are required.")
            return redirect("edit-school-message", id=school_message.id)

        if role not in dict(SchoolMessage.ROLE_CHOICES):
            messages.error(request, "Please select a valid school message role.")
            return redirect("edit-school-message", id=school_message.id)

        school_message.name = name
        school_message.role = role
        school_message.message = message
        if request.FILES.get("image"):
            school_message.image = request.FILES["image"]
        school_message.save()

        messages.success(request, "School Message Updated Successfully")
        return redirect("school-message-list")

    return render(request, "Admin/edit_school_message.html", {
        "school_message": school_message,
        "role_choices": SchoolMessage.ROLE_CHOICES,
    })


def delete_school_message(request, id):
    school_message = get_object_or_404(SchoolMessage, id=id)
    school_message.delete()
    messages.success(request, "School Message Deleted Successfully")
    return redirect("school-message-list")

def Event_School(request):
    if request.method == "POST":
        title = request.POST.get("title")
        image = request.FILES.get("image")
        description = request.POST.get("description")
        status = True if request.POST.get("status") else False

        Event.objects.create(
            title=title,
            image=image,
            description=description,
            status=status
        )

        messages.success(request, "Event Added Successfully")

        return redirect("event_school")

    inside_school = Event.objects.all().order_by("-id")

    return render(
        request,
        "Admin/inside_school.html",
        {
            "inside_school": inside_school
        }
    )

def Edit_Event_School(request, id):

    event = get_object_or_404(Event, id=id)

    if request.method == "POST":
        event.title = request.POST.get("title")
        event.description = request.POST.get("description")
        event.read_more_link = request.POST.get("read_more_link")

        if request.FILES.get("image"):
            event.image = request.FILES.get("image")

        event.status = True if request.POST.get("status") else False

        event.save()

        messages.success(request, "Record Updated Successfully")

    return redirect("event_school")

def Delete_Event_School(request, id):

    event = get_object_or_404(Event, id=id)

    event.delete()

    messages.success(request, "Record Deleted Successfully")

    return redirect("event_school")

def Photo_Gallery(request):

    if request.method == "POST":

        Gallery.objects.create(
            title=request.POST.get("title", ''),
            image=request.FILES.get("image", None),
            video=request.FILES.get("video", None),
            status=True if request.POST.get("status") else False
        )

        messages.success(request, "Gallery Item Added Successfully")
        return redirect("photo_gallery")

    gallery_list = Gallery.objects.all().order_by("-id")

    return render(
        request,
        "Admin/photo_gallery.html",
        {
            "gallery_list": gallery_list
        }
    )


def Edit_Gallery(request, id):

    gallery = get_object_or_404(Gallery, id=id)

    if request.method == "POST":

        gallery.title = request.POST.get("title", '')

        gallery.status = True if request.POST.get("status") else False

        if request.FILES.get("image"):
            gallery.image = request.FILES.get("image")

        if request.FILES.get("video"):
            gallery.video = request.FILES.get("video")

        gallery.save()

        messages.success(request, "Gallery Updated Successfully")

        return redirect("photo_gallery")


def Delete_Gallery(request, id):

    gallery = get_object_or_404(Gallery, id=id)

    gallery.delete()

    messages.success(request, "Gallery Deleted Successfully")

    return redirect("photo_gallery")


def welcome_popup(request):

    welcome_popup_list = WelcomePopup.objects.all().order_by('-created_at')

    if request.method == "POST":

        welcome_tag = request.POST.get('welcome_tag', '').strip()
        heading = request.POST.get('heading', '').strip()
        description = request.POST.get('description', '').strip()
        status = request.POST.get('status') == 'on'

        if welcome_tag and heading and description:

            WelcomePopup.objects.create(
                welcome_tag=welcome_tag,
                heading=heading,
                description=description,
                image=request.FILES.get("image"),
                status=status
            )

            messages.success(request, "Welcome Popup added successfully!")
            return redirect('welcome_popup')

        messages.error(request, "All fields are required!")

    return render(request, 'Admin/welcome_popup.html', {
        'welcome_popup_list': welcome_popup_list
    })


# Edit Welcome Popup
def edit_welcome_popup(request, id):

    item = get_object_or_404(WelcomePopup, id=id)

    if request.method == "POST":

        item.welcome_tag = request.POST.get('welcome_tag', '').strip()
        item.heading = request.POST.get('heading', '').strip()
        item.description = request.POST.get('description', '').strip()
        item.status = request.POST.get('status') == 'on'

        if request.FILES.get("image"):
            item.image = request.FILES["image"]

        item.save()

        messages.success(request, "Welcome Popup updated successfully!")
        return redirect('welcome_popup')

    return redirect('welcome_popup')


# Delete Welcome Popup
def delete_welcome_popup(request, id):

    item = get_object_or_404(WelcomePopup, id=id)

    item.delete()

    messages.success(request, "Welcome Popup deleted successfully!")
    return redirect('welcome_popup')
def infrastructure(request):
    infrastructure_form = InfrastructureForm()

    if request.method == "POST":
        infrastructure_form = InfrastructureForm(request.POST, request.FILES)
        if infrastructure_form.is_valid():
            infrastructure_form.save()
            messages.success(request, "Infrastructure added successfully!")
            return redirect('infrastructure')

        messages.error(request, "Please correct the errors in the infrastructure form.")
        return render(request, 'Admin/infrastructure.html', {
            'infrastructure_list': Infrastructure.objects.all(),
            'infrastructure_form': infrastructure_form,
            'show_add_infrastructure_modal': True,
        })

    infrastructure_list = Infrastructure.objects.all()

    return render(request, 'Admin/infrastructure.html', {
        'infrastructure_list': infrastructure_list,
        'infrastructure_form': infrastructure_form,
    })


def edit_infrastructure(request, id):
    infrastructure_obj = get_object_or_404(Infrastructure, id=id)
    if request.method == "POST":
        infrastructure_form = InfrastructureForm(
            request.POST,
            request.FILES,
            instance=infrastructure_obj,
        )
        if infrastructure_form.is_valid():
            infrastructure_form.save()
            messages.success(request, "Infrastructure updated successfully!")
            return redirect('infrastructure')

        messages.error(request, "Please correct the errors in the infrastructure form.")
    else:
        infrastructure_form = InfrastructureForm(instance=infrastructure_obj)

    return render(request, 'Admin/infrastructure.html', {
        'infrastructure_list': Infrastructure.objects.all(),
        'infrastructure_form': infrastructure_form,
        'editing_infrastructure': infrastructure_obj,
        'show_add_infrastructure_modal': True,
    })


@require_POST
def delete_infrastructure(request, id):
    infrastructure_obj = get_object_or_404(Infrastructure, id=id)
    infrastructure_obj.delete()
    messages.success(request, "Infrastructure deleted successfully!")
    return redirect('infrastructure')

##=======================================================================
# ======================== Content Creator views ========================
##=======================================================================
@login_required
def content_creator_infrastructure(request):
    if request.method == "POST":
        infrastructure_form = InfrastructureForm(request.POST, request.FILES)
        if infrastructure_form.is_valid():
            infrastructure_form.save()
            messages.success(request, "Infrastructure added successfully!")
            return redirect("content_creator_infrastructure")
        messages.error(request, "Please correct the errors in the infrastructure form.")
    else:
        infrastructure_form = InfrastructureForm()

    return render(request, "Content_creator/infrastructure.html", {
        "infrastructure_list": Infrastructure.objects.all(),
        "infrastructure_form": infrastructure_form,
        "show_add_infrastructure_modal": request.method == "POST",
    })


@login_required
def content_creator_edit_infrastructure(request, id):
    infrastructure_obj = get_object_or_404(Infrastructure, id=id)
    if request.method == "POST":
        infrastructure_form = InfrastructureForm(
            request.POST,
            request.FILES,
            instance=infrastructure_obj,
        )
        if infrastructure_form.is_valid():
            infrastructure_form.save()
            messages.success(request, "Infrastructure updated successfully!")
            return redirect("content_creator_infrastructure")
        messages.error(request, "Please correct the errors in the infrastructure form.")
    else:
        infrastructure_form = InfrastructureForm(instance=infrastructure_obj)

    return render(request, "Content_creator/infrastructure.html", {
        "infrastructure_list": Infrastructure.objects.all(),
        "infrastructure_form": infrastructure_form,
        "editing_infrastructure": infrastructure_obj,
        "show_add_infrastructure_modal": True,
    })


@login_required
@require_POST
def content_creator_delete_infrastructure(request, id):
    infrastructure_obj = get_object_or_404(Infrastructure, id=id)
    infrastructure_obj.delete()
    messages.success(request, "Infrastructure deleted successfully!")
    return redirect("content_creator_infrastructure")


@login_required
def content_creator_seo_settings(request):
    if request.method == "POST":
        SEOSetting.objects.create(
            meta_title=request.POST.get("meta_title"),
            meta_description=request.POST.get("meta_description"),
            meta_keywords=request.POST.get("meta_keywords", ""),
            canonical_url=request.POST.get("canonical_url", ""),
            og_title=request.POST.get("og_title", ""),
            og_description=request.POST.get("og_description", ""),
            og_image=request.FILES.get("og_image"),
            google_verification=request.POST.get("google_verification", ""),
            robots_index=request.POST.get("robots_index") == "on",
            robots_follow=request.POST.get("robots_follow") == "on",
        )
        messages.success(request, "SEO Settings Added Successfully!")
        return redirect("content_creator_seo_settings")

    return render(request, "Content_creator/seo_settings.html", {
        "seo_settings": SEOSetting.objects.all().order_by("-created_at"),
    })


@login_required
@require_POST
def content_creator_edit_seo_settings(request, id):
    item = get_object_or_404(SEOSetting, id=id)
    item.meta_title = request.POST.get("meta_title")
    item.meta_description = request.POST.get("meta_description")
    item.meta_keywords = request.POST.get("meta_keywords", "")
    item.canonical_url = request.POST.get("canonical_url", "")
    item.og_title = request.POST.get("og_title", "")
    item.og_description = request.POST.get("og_description", "")
    item.google_verification = request.POST.get("google_verification", "")

    if request.FILES.get("og_image"):
        item.og_image = request.FILES["og_image"]

    item.robots_index = request.POST.get("robots_index") == "on"
    item.robots_follow = request.POST.get("robots_follow") == "on"
    item.save()
    messages.success(request, "SEO Settings Updated Successfully!")
    return redirect("content_creator_seo_settings")


@login_required
@require_POST
def content_creator_delete_seo_settings(request, id):
    item = get_object_or_404(SEOSetting, id=id)
    if item.og_image:
        item.og_image.delete(save=False)
    item.delete()
    messages.success(request, "SEO Settings Deleted Successfully!")
    return redirect("content_creator_seo_settings")


@login_required
def content_creator_dashboard(request):
    total_banners = Carousel.objects.count()
    total_notices = Notice.objects.count()
    total_messages = SchoolMessage.objects.count()
    total_activities = Event.objects.count()
    total_gallery_items = Gallery.objects.count()
    total_profiles = Profile.objects.count()

    recent_notices = Notice.objects.order_by("-publish_date", "-id")[:6]
    recent_activities = Event.objects.order_by("-create_date", "-id")[:6]

    return render(request, "Content_creator/index.html", {
        "total_banners": total_banners,
        "total_notices": total_notices,
        "total_messages": total_messages,
        "total_activities": total_activities,
        "total_gallery_items": total_gallery_items,
        "total_profiles": total_profiles,
        "recent_notices": recent_notices,
        "recent_activities": recent_activities,
        "recent_updates_count": recent_notices.count() + recent_activities.count(),
    })

def Brand_info(request):

    # Get existing brand information
    brand_info = brandInformation.objects.first()

    if request.method == "POST":

        brand_name = request.POST.get("brand_name")
        about_brand = request.POST.get("about_brand")
        primary_phone = request.POST.get("primary_phone")
        secondary_phone = request.POST.get("secondary_phone")
        email = request.POST.get("email")
        address = request.POST.get("address")
        fb_link = request.POST.get("fb_link")
        yt_link = request.POST.get("yt_link")
        inst_link = request.POST.get("inst_link")
        twitter_link = request.POST.get("twitter_link")

        if brand_info:
            # Update existing record
            brand_info.brand_name = brand_name
            brand_info.about_brand = about_brand
            brand_info.primary_phone = primary_phone
            brand_info.secondary_phone = secondary_phone
            brand_info.email = email
            brand_info.address = address
            brand_info.fb_link = fb_link
            brand_info.yt_link = yt_link
            brand_info.inst_link = inst_link
            brand_info.twitter_link = twitter_link

            brand_info.save()
            messages.success(request, "Brand Information Updated Successfully!")

        else:
            # Create new record
            brandInformation.objects.create(
                brand_name=brand_name,
                about_brand=about_brand,
                primary_phone=primary_phone,
                secondary_phone=secondary_phone,
                email=email,
                address=address,
                fb_link=fb_link,
                yt_link=yt_link,
                inst_link=inst_link,
                twitter_link=twitter_link
            )

            messages.success(request, "Brand Information Added Successfully!")

        return redirect('brand-info')

    return render(request, 'Admin/add_brand_information.html', {
        'brand_info': brand_info
    })
@login_required
def content_creator_brand_info(request):
    # Get existing brand information
    brand_info = brandInformation.objects.first()
    
    if request.method == "POST":
        brand_name = request.POST.get("brand_name")
        about_brand = request.POST.get("about_brand")
        primary_phone = request.POST.get("primary_phone")
        secondary_phone = request.POST.get("secondary_phone")
        email = request.POST.get("email")
        address = request.POST.get("address")
        fb_link = request.POST.get("fb_link")
        yt_link = request.POST.get("yt_link")
        inst_link = request.POST.get("inst_link")
        twitter_link = request.POST.get("twitter_link")
    
        if brand_info:
            # Update existing record
            brand_info.brand_name = brand_name
            brand_info.about_brand = about_brand
            brand_info.primary_phone = primary_phone
            brand_info.secondary_phone = secondary_phone
            brand_info.email = email
            brand_info.address = address
            brand_info.fb_link = fb_link
            brand_info.yt_link = yt_link
            brand_info.inst_link = inst_link
            brand_info.twitter_link = twitter_link
            brand_info.save()
            messages.success(request, "Brand Information Updated Successfully!")
    
        else:
            # Create new record
            brandInformation.objects.create(
                brand_name=brand_name,
                about_brand=about_brand,
                primary_phone=primary_phone,
                secondary_phone=secondary_phone,
                email=email,
                address=address,
                fb_link=fb_link,
                yt_link=yt_link,
                inst_link=inst_link,
                twitter_link=twitter_link
            )
            messages.success(request, "Brand Information Added Successfully!")

        return redirect('content_creator_brand_info')
    return render(request, "Content_creator/add_brand_information.html", {
        'brand_info': brand_info
    })


@login_required
def content_creator_brand_logo(request):
    if request.method == "POST":
        logo = request.FILES.get("logo")
        favicon = request.FILES.get("favicon")
        if logo is not None or favicon is not None:
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
            brand_logo = brandLogo()
            if logo is not None:
                brand_logo.logo = logo
            if favicon is not None:
                brand_logo.favicon = favicon
            brand_logo.save()
            messages.success(request, "Brand logo uploaded successfully.")
            return redirect("content_creator_brand_logo")

    brand = brandLogo.objects.all().order_by("-create_date")
    return render(request, "Content_creator/brand_logo.html", {"brand_logo": brand})


@login_required
def content_creator_delete_brand_logo(request, logo_id):
    brand_logo.objects.filter(id=logo_id).delete()
    return redirect("content_creator_brand_logo")


@login_required
def content_creator_notice_list(request):
    notices = Notice.objects.all().order_by("-id")
    return render(request, "Content_creator/notice_list.html", {
        "notice_list": notices,
    })


@login_required
def content_creator_add_notice(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        category = request.POST.get("category", "notice")
        image = request.FILES.get("image")
        status = bool(request.POST.get("status"))

        if len(title) > 255:
            messages.error(request, "Title must be 255 characters or fewer.")
        elif category not in dict(Notice.CATEGORY_CHOICES):
            messages.error(request, "Please select a valid notice category.")
        else:
            Notice.objects.create(
                title=title or None,
                description=description,
                category=category,
                image=image,
                status=status,
            )
            messages.success(request, "Notice Added Successfully")
    return redirect("content_creator_notice_list")


@login_required
def content_creator_edit_notice(request, id):
    notice = get_object_or_404(Notice, id=id)
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        category = request.POST.get("category", "notice")
        if len(title) > 255:
            messages.error(request, "Title must be 255 characters or fewer.")
            return redirect("content_creator_notice_list")
        if category not in dict(Notice.CATEGORY_CHOICES):
            messages.error(request, "Please select a valid notice category.")
            return redirect("content_creator_notice_list")

        notice.title = title or None
        notice.description = request.POST.get("description", "").strip()
        notice.category = category
        if request.FILES.get("image"):
            notice.image = request.FILES["image"]
        notice.status = bool(request.POST.get("status"))
        notice.save()
        messages.success(request, "Notice Updated Successfully")
    return redirect("content_creator_notice_list")


@login_required
def content_creator_delete_notice(request, id):
    notice = get_object_or_404(Notice, id=id)
    notice.delete()
    messages.success(request, "Notice Deleted Successfully")
    return redirect("content_creator_notice_list")


@login_required
def content_creator_crousel(request):
    crousels = Carousel.objects.all().order_by("-created_at")
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        image = request.FILES.get("image")
        status = request.POST.get("status", "Active")
        if len(title) > 100:
            messages.error(request, "Title must be 100 characters or fewer.")
        elif not image:
            messages.error(request, "Please select an image for the banner.")
        elif status not in ("Active", "Inactive"):
            messages.error(request, "Please select a valid banner status.")
        else:
            os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
            Carousel.objects.create(title=title, image=image, status=status)
            messages.success(request, "Carousel added successfully.")
            return redirect("content_creator_crousel")
    return render(request, "Content_creator/crousel_list.html", {
        "crousel_list": crousels,
    })


@login_required
def content_creator_delete_crousel(request, crousel_id):
    crousel = get_object_or_404(Carousel, id=crousel_id)
    crousel.delete()
    messages.success(request, "Carousel deleted successfully.")
    return redirect("content_creator_crousel")


@login_required
def content_creator_school_message_list(request):
    messages_list = SchoolMessage.objects.all().order_by("-create_date")
    return render(request, "Content_creator/Schoolmessage.html", {
        "messages_list": messages_list,
        "role_choices": SchoolMessage.ROLE_CHOICES,
    })


@login_required
def content_creator_school_message(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        role = request.POST.get("role", "").strip()
        image = request.FILES.get("image")
        message = request.POST.get("message", "").strip()
        if role not in dict(SchoolMessage.ROLE_CHOICES):
            messages.error(request, "Please select a valid school message role.")
            return redirect("content_creator_school_message_list")
        SchoolMessage.objects.create(
            name=name,
            role=role,
            image=image,
            message=message,
        )
        messages.success(request, "School Message Added Successfully")
    return redirect("content_creator_school_message_list")


@login_required
def content_creator_edit_school_message(request, id):
    school_message = get_object_or_404(SchoolMessage, id=id)
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        role = request.POST.get("role", "").strip()
        message = request.POST.get("message", "").strip()
        if not name or not message:
            messages.error(request, "Name and message are required.")
            return redirect("content_creator_edit_school_message", id=id)
        if role not in dict(SchoolMessage.ROLE_CHOICES):
            messages.error(request, "Please select a valid school message role.")
            return redirect("content_creator_edit_school_message", id=id)

        school_message.name = name
        school_message.role = role
        school_message.message = message
        if request.FILES.get("image"):
            school_message.image = request.FILES["image"]
        school_message.save()
        messages.success(request, "School Message Updated Successfully")
        return redirect("content_creator_school_message_list")

    return render(request, "Content_creator/edit_school_message.html", {
        "school_message": school_message,
        "role_choices": SchoolMessage.ROLE_CHOICES,
    })


@login_required
def content_creator_delete_school_message(request, id):
    school_message = get_object_or_404(SchoolMessage, id=id)
    school_message.delete()
    messages.success(request, "School Message Deleted Successfully")
    return redirect("content_creator_school_message_list")


@login_required
def content_creator_event_school(request):
    if request.method == "POST":
        Event.objects.create(
            title=request.POST.get("title"),
            image=request.FILES.get("image"),
            description=request.POST.get("description"),
            read_more_link=request.POST.get("read_more_link"),
            status=bool(request.POST.get("status")),
        )
        messages.success(request, "Event Added Successfully")
        return redirect("content_creator_event_school")

    events = Event.objects.all().order_by("-id")
    return render(request, "Content_creator/inside_school.html", {
        "inside_school": events,
    })


@login_required
def content_creator_edit_event_school(request, id):
    event = get_object_or_404(Event, id=id)
    if request.method == "POST":
        event.title = request.POST.get("title")
        event.description = request.POST.get("description")
        event.read_more_link = request.POST.get("read_more_link")
        if request.FILES.get("image"):
            event.image = request.FILES["image"]
        event.status = bool(request.POST.get("status"))
        event.save()
        messages.success(request, "Record Updated Successfully")
    return redirect("content_creator_event_school")


@login_required
def content_creator_delete_event_school(request, id):
    event = get_object_or_404(Event, id=id)
    event.delete()
    messages.success(request, "Record Deleted Successfully")
    return redirect("content_creator_event_school")


@login_required
def content_creator_photo_gallery(request):
    if request.method == "POST":
        Gallery.objects.create(
            title=request.POST.get("title", ""),
            image=request.FILES.get("image"),
            video=request.FILES.get("video"),
            status=bool(request.POST.get("status")),
        )
        messages.success(request, "Gallery Item Added Successfully")
        return redirect("content_creator_photo_gallery")

    gallery_list = Gallery.objects.all().order_by("-id")
    return render(request, "Content_creator/photo_gallery.html", {
        "gallery_list": gallery_list,
    })


@login_required
def content_creator_edit_gallery(request, id):
    gallery = get_object_or_404(Gallery, id=id)
    if request.method == "POST":
        gallery.title = request.POST.get("title", "")
        gallery.status = bool(request.POST.get("status"))
        if request.FILES.get("image"):
            gallery.image = request.FILES["image"]
        if request.FILES.get("video"):
            gallery.video = request.FILES["video"]
        gallery.save()
        messages.success(request, "Gallery Updated Successfully")
    return redirect("content_creator_photo_gallery")


@login_required
def content_creator_delete_gallery(request, id):
    gallery = get_object_or_404(Gallery, id=id)
    gallery.delete()
    messages.success(request, "Gallery Deleted Successfully")
    return redirect("content_creator_photo_gallery")


@login_required
def content_creator_welcome_popup(request):
    if request.method == "POST":
        welcome_tag = request.POST.get("welcome_tag", "").strip()
        heading = request.POST.get("heading", "").strip()
        description = request.POST.get("description", "").strip()
        status = request.POST.get("status") == "on"
        if welcome_tag and heading and description:
            WelcomePopup.objects.create(
                welcome_tag=welcome_tag,
                heading=heading,
                description=description,
                image=request.FILES.get("image"),
                status=status,
            )
            messages.success(request, "Welcome Popup added successfully!")
            return redirect("content_creator_welcome_popup")
        messages.error(request, "All fields are required!")

    popup_list = WelcomePopup.objects.all().order_by("-created_at")
    return render(request, "Content_creator/welcome_popup.html", {
        "welcome_popup_list": popup_list,
    })


@login_required
def content_creator_edit_welcome_popup(request, id):
    item = get_object_or_404(WelcomePopup, id=id)
    if request.method == "POST":
        item.welcome_tag = request.POST.get("welcome_tag", "").strip()
        item.heading = request.POST.get("heading", "").strip()
        item.description = request.POST.get("description", "").strip()
        item.status = request.POST.get("status") == "on"
        if request.FILES.get("image"):
            item.image = request.FILES["image"]
        item.save()
        messages.success(request, "Welcome Popup updated successfully!")
    return redirect("content_creator_welcome_popup")


@login_required
def content_creator_delete_welcome_popup(request, id):
    item = get_object_or_404(WelcomePopup, id=id)
    item.delete()
    messages.success(request, "Welcome Popup deleted successfully!")
    return redirect("content_creator_welcome_popup")


@login_required
def content_creator_student_enquiry_list(request):
    enquiries = StudentEnquiry.objects.order_by("-created_at", "-id")
    return render(request, "Content_creator/student_enquiries.html", {
        "enquiries": enquiries,
    })


@login_required
def content_creator_student_enquiry_detail(request, enquiry_id):
    enquiry = get_object_or_404(StudentEnquiry, id=enquiry_id)
    return render(request, "Content_creator/student_enquiry_detail.html", {
        "enquiry": enquiry,
    })


@login_required
@require_POST
def content_creator_delete_student_enquiry(request, enquiry_id):
    enquiry = get_object_or_404(StudentEnquiry, id=enquiry_id)
    enquiry.delete()
    messages.success(request, "Student enquiry deleted successfully.")
    return redirect("content_creator_student_enquiry_list")


@login_required
def content_creator_edit_user(request, user_id):
    user = get_object_or_404(get_user_model(), id=user_id)
    profile = Profile.objects.filter(user=user).first()
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        company_name = request.POST.get("company_name", "").strip()
        role = request.POST.get("role", "admin").strip()
        status = request.POST.get("status", "Active")
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email:
            messages.error(request, "Username and email are required.")
            return redirect("content_creator_edit_user", user_id=user.id)
        if role not in dict(Profile.ROLE_CHOICES):
            messages.error(request, "Please select a valid role.")
            return redirect("content_creator_edit_user", user_id=user.id)
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return redirect("content_creator_edit_user", user_id=user.id)
        if password and len(password) < 8:
            messages.error(request, "New password must be at least 8 characters.")
            return redirect("content_creator_edit_user", user_id=user.id)

        user_model = get_user_model()
        if user_model.objects.filter(username=username).exclude(id=user.id).exists():
            messages.error(request, "Username already exists.")
            return redirect("content_creator_edit_user", user_id=user.id)
        if user_model.objects.filter(email=email).exclude(id=user.id).exists():
            messages.error(request, "Email already exists.")
            return redirect("content_creator_edit_user", user_id=user.id)

        with transaction.atomic():
            user.username = username
            user.email = email
            if password:
                user.set_password(password)
            user.save()

            profile, _ = Profile.objects.get_or_create(user=user)
            profile.phone = phone
            profile.address = address
            profile.company_name = company_name
            profile.role = role
            profile.status = status
            if request.FILES.get("profile"):
                profile.profile = request.FILES["profile"]
            profile.save()

        messages.success(request, "User updated successfully.")
        return redirect("content_creator_dashboard")

    return render(request, "Content_creator/edit_user.html", {
        "user": user,
        "profile": profile,
        "role_choices": Profile.ROLE_CHOICES,
    })


@login_required
def content_creator_change_password(request):
    form = PasswordChangeForm(
        user=request.user,
        data=request.POST if request.method == "POST" else None,
    )
    for field_name, field in form.fields.items():
        field.widget.attrs.update({
            "class": "form-control",
            "autocomplete": (
                "current-password" if field_name == "old_password" else "new-password"
            ),
        })

    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, "Your password has been changed successfully.")
        return redirect("content_creator_change_password")

    return render(request, "Content_creator/change_password.html", {
        "form": form,
    })

