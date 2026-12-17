from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
# Create your models here.

class Profile(models.Model):
    ROLE_CHOICES = [
        ("admin", "Admin"),
        ("content_editor", "Content Editor"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    company_name = models.CharField(max_length=255, blank=True)
    role = models.CharField(max_length=100, choices=ROLE_CHOICES, default="admin")
    status = models.CharField(max_length=50, default="Active")
    profile = models.ImageField(upload_to="admin_profile/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username
    
class brandInformation(models.Model):
    brand_name = models.CharField(max_length=255,default="")
    about_brand = models.TextField()
    primary_phone = models.BigIntegerField(default=0)
    secondary_phone = models.BigIntegerField(default=0)
    email = models.EmailField(default="")
    address = models.TextField(default="")
    fb_link = models.TextField(default="")
    yt_link = models.TextField(default="")
    inst_link = models.TextField(default="")
    twitter_link = models.TextField(default="")
    create_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.brand_name 
     
class brandLogo(models.Model):   #Done
    logo = models.ImageField(upload_to="Brand_Logo",default="")
    favicon = models.ImageField(upload_to="Brand_Logo",default="")
    create_date = models.DateTimeField(auto_now_add=True)


class Carousel(models.Model):
    title = models.CharField(max_length=100, blank=True, null=True)
    image = models.ImageField(upload_to="crousel",default="")
    status = models.CharField(max_length=50, default="Active")
    created_at = models.DateTimeField(auto_now_add=True)

class Notice(models.Model):

    CATEGORY_CHOICES = [
        ('notice', 'Notice'),
        ('news', 'News'),
    ]

    title = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(default="")
    image = models.FileField(upload_to="notices/", blank=True, null=True)
    category = models.CharField(max_length=20,choices=CATEGORY_CHOICES,default='notice')

    publish_date = models.DateField(auto_now_add=True)
    status = models.BooleanField(default=True)

    def __str__(self):
        return self.title or ""
    class Meta:
        ordering = ['-publish_date']
    
class SchoolMessage(models.Model):
    ROLE_CHOICES = [
        ("chairman", "Chairman"),
        ("director", "Director"),
        ("principal", "Principal"),
    ]

    name = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="principal")
    image = models.ImageField(upload_to="messages/")
    message = models.TextField()
    create_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
    
class Event(models.Model):
    title = models.CharField(max_length=255)
    image = models.ImageField(upload_to="inside_school/")
    description = models.TextField()
    status = models.BooleanField(default=True)
    create_date = models.DateTimeField(auto_now_add=True)

    
class Gallery(models.Model):
    title = models.CharField(max_length=255, blank=True, null=True)
    image = models.ImageField(upload_to="gallery/", blank=True, null=True)
    video = models.FileField(upload_to="gallery/", blank=True, null=True)
    status = models.BooleanField(default=True)
    create_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or "Gallery Item"


class WelcomePopup(models.Model):
    welcome_tag = models.CharField(max_length=100, default="WELCOME TO OUR SCHOOL")
    heading = models.CharField(max_length=255, default="A Journey of Excellence & Discovery")
    description = models.TextField(
        default="Where knowledge, creativity and values come together to shape tomorrow's leaders."
    )
    image = models.ImageField(upload_to="welcome_popup/", blank=True, null=True)

    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.heading

    class Meta:
        verbose_name = "School Welcome Popup"
        verbose_name_plural = "School Welcome Popup"


class StudentEnquiry(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other')
    ]

    student_name = models.CharField(max_length=200,verbose_name="Student name")
    Guardian_name = models.CharField(max_length=200, verbose_name="guardian name")
    dob = models.DateField(null=True, blank=True, verbose_name="Date of Birth", help_text="Enter the dob.")
    gender = models.CharField(max_length=6, blank=True, null=True, choices=GENDER_CHOICES, verbose_name="gender")
    applying_for_class = models.CharField(max_length=500, verbose_name="Applying for class")
    mobile = models.CharField(max_length=15, verbose_name="Mobile number", help_text="Enter your 12-digit mobile no.")
    email = models.EmailField(verbose_name="Email id", help_text="Enter the email id", blank=True, null=True)
    previous_school = models.CharField(max_length=500, verbose_name="Previous School", null=True, blank=True)
    residential_address = models.TextField(null=True, blank=True)
    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.student_name

class Infrastructure(models.Model):
    image = models.ImageField(upload_to='infrastructure/')
    category = models.CharField(max_length=100)
    description = models.CharField(max_length=300)
    details = models.TextField()

    def __str__(self):
        return self.category


class AdmissionDocuments(models.Model):
    fee_structure = models.FileField(
        upload_to="admission_documents/",
        blank=True,
        verbose_name="Fee structure document",
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    admission_form = models.FileField(
        upload_to="admission_documents/",
        blank=True,
        verbose_name="Admission form",
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Admission documents"


class SEOSetting(models.Model):
    meta_title = models.CharField(max_length=255)
    meta_description = models.TextField()
    meta_keywords = models.TextField(blank=True)

    canonical_url = models.URLField(blank=True)

    og_title = models.CharField(max_length=255, blank=True)
    og_description = models.TextField(blank=True)
    og_image = models.ImageField(
        upload_to="seo/",
        blank=True,
        null=True
    )

    google_verification = models.CharField(
        max_length=255,
        blank=True
    )

    robots_index = models.BooleanField(default=True)
    robots_follow = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.meta_title

    class Meta:
        verbose_name = "SEO Settings"
        verbose_name_plural = "SEO Settings"