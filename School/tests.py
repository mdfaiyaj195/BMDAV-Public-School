import os
import base64
from datetime import date
from smtplib import SMTPException
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from School.models import (
    AdmissionDocuments,
    Carousel,
    Event,
    Gallery,
    Infrastructure,
    Notice,
    Profile,
    SEOSetting,
    SchoolMessage,
    StudentEnquiry,
    WelcomePopup,
    brandInformation,
    brandLogo,
)


class AcademicTopicPageTests(TestCase):
    def test_academic_topic_menu_links_open_separate_pages(self):
        response = self.client.get(reverse("academics"))

        self.assertEqual(response.status_code, 200)
        for route_name, template_name in (
            ("academic-classes", "Home/Menus/academic-classes.html"),
            ("academic-calendar", "Home/Menus/academic-calendar.html"),
            ("academic-exams", "Home/Menus/academic-exams.html"),
            ("academic-results", "Home/Menus/academic-results.html"),
            ("academic-books", "Home/Menus/academic-books.html"),
        ):
            self.assertContains(response, reverse(route_name))
            topic_response = self.client.get(reverse(route_name))
            self.assertEqual(topic_response.status_code, 200)
            self.assertTemplateUsed(topic_response, template_name)
        self.assertContains(
            response,
            f'class="dropdown-item" href="{reverse("academic-calendar")}">Year Planner</a>',
        )

    def test_each_academic_topic_has_its_own_page(self):
        pages = (
            ("academic-classes", "Subjects and Options", "Environmental Studies (EVS)"),
            ("academic-calendar", "Year Planner", "Class-wise Inter-House / School Competitions"),
            ("academic-exams", "Examination Schedule", "Important Examination &amp; Attendance Notes"),
            ("academic-results", "Results &amp; Achievements", "Academic Excellence"),
            ("academic-books", "Books &amp; Syllabus", "Prescribed Textbooks"),
        )

        for route_name, heading, unique_content in pages:
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertContains(response, unique_content)
                if route_name == "academic-calendar":
                    for planner_detail in (
                        "CONCORRENZA (2027-2028)",
                        "Nursery, L.K.G., I &amp; II",
                        "Kalabriti Group",
                        "Click Club Hub",
                        "Celebrations (Classes I to VIII)",
                        "Udham Singh Jayanti",
                        "Exact dates will be announced in the first week of the respective month.",
                        "WhatsApp_Image_2026-11-30_at_8.06.26_PM_1.jpeg",
                        "WhatsApp_Image_2026-11-30_at_8.06.25_PM.jpeg",
                    ):
                        self.assertContains(response, planner_detail)
                if route_name == "academic-exams":
                    for exam_detail in (
                        "Annual Examination",
                        "Date-sheet will be given before the exams.",
                        "Parent-Teacher Meeting (PTM) Schedule",
                        "Facilities Available at School",
                        "A fleet of 14 Students",
                    ):
                        self.assertContains(response, exam_detail)


class AdmissionDocumentPageTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        self.media_directory.cleanup()

    def test_document_pages_show_clear_pending_state_without_uploads(self):
        fee_response = self.client.get(reverse("fee-structure"))
        forms_response = self.client.get(reverse("admission-forms"))

        self.assertEqual(fee_response.status_code, 200)
        self.assertContains(fee_response, "The official fee structure document has not been uploaded yet.")
        for fee_detail in (
            "School Fee and Fee Regulations",
            "School Fee for 2027-2028",
            "From Nursery to Class 3rd",
            "1000/-",
            "1500/-",
            "Admission Fee for 2027-28",
            "Quarterly Fee",
            "Half-Yearly Fee",
            "Yearly Fee",
            "Re-admission Policy",
            "Clearance of Dues",
        ):
            with self.subTest(fee_detail=fee_detail):
                self.assertContains(fee_response, fee_detail)
        self.assertEqual(forms_response.status_code, 200)
        self.assertContains(forms_response, "The official admission form has not been uploaded yet.")

    def test_document_pages_link_to_uploaded_pdfs(self):
        documents = AdmissionDocuments.objects.create(
            fee_structure=SimpleUploadedFile("fees.pdf", b"fee-pdf", content_type="application/pdf"),
            admission_form=SimpleUploadedFile("admission-form.pdf", b"form-pdf", content_type="application/pdf"),
        )

        fee_response = self.client.get(reverse("fee-structure"))
        forms_response = self.client.get(reverse("admission-forms"))

        self.assertContains(fee_response, documents.fee_structure.url)
        self.assertContains(forms_response, documents.admission_form.url)
        self.assertContains(forms_response, "Download form")

    def test_admission_overview_links_to_separate_information_pages(self):
        response = self.client.get(reverse("admissions"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("fee-structure"))
        self.assertContains(response, reverse("student-enquiry"))
        self.assertContains(response, reverse("admission-forms"))

    def test_admission_page_renders_with_or_without_seo_settings(self):
        response = self.client.get(reverse("admissions"))
        self.assertEqual(response.status_code, 200)

        SEOSetting.objects.create(
            meta_title="Admissions",
            meta_description="Admission information for families.",
        )
        response = self.client.get(reverse("admissions"))

        self.assertContains(
            response,
            '<meta name="description" content="Admission information for families.">',
        )

    def test_admission_process_page_and_header_dropdown_link(self):
        response = self.client.get(reverse("admission-process"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admission Procedure")
        self.assertContains(response, "10 December 2026")
        self.assertContains(response, "Eligibility and Conditions")
        self.assertContains(response, "Aadhaar Card")
        self.assertContains(response, "Grounds for Cancellation of Provisional Admission")
        self.assertContains(response, "Violation of rules and regulations of the school")
        self.assertContains(
            response,
            f'class="dropdown-item" href="{reverse("admission-process")}">Admission Process</a>',
        )


class CarouselViewTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        self.media_directory.cleanup()

    def test_banner_saves_without_optional_title(self):
        response = self.client.post(reverse('crousel'), {
            'title': '   ',
            'image': SimpleUploadedFile('banner.jpg', b'image-bytes', content_type='image/jpeg'),
            'status': 'Active',
        })

        self.assertRedirects(response, reverse('crousel'))
        carousel = Carousel.objects.get()
        self.assertEqual(carousel.title, '')
        self.assertEqual(carousel.status, 'Active')
        self.assertTrue(os.path.isfile(carousel.image.path))

    def test_missing_banner_image_shows_validation_error(self):
        response = self.client.post(reverse('crousel'), {
            'title': 'Homepage banner',
            'status': 'Active',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please select an image for the banner.')
        self.assertFalse(Carousel.objects.exists())


class LoginViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='StrongPass123!'
        )

    def test_invalid_credentials_do_not_redirect_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'email': 'admin@example.com',
            'password': 'wrong-password'
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid Email or Password')
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_valid_credentials_open_otp_verification(self):
        response = self.client.post(reverse('login'), {
            'email': 'admin@example.com',
            'password': 'StrongPass123!'
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['show_otp_modal'])
        self.assertEqual(len(response.context['show_otp']), 6)
        self.assertEqual(self.client.session['user_id'], self.user.id)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_verify_otp_redirects_admin_to_admin_dashboard(self):
        session = self.client.session
        session["otp"] = "123456"
        session["user_id"] = self.user.id
        session.save()

        response = self.client.post(reverse("verify_otp"), {"otp": "123456"})

        self.assertRedirects(response, reverse("dashboard"))

    def test_verify_otp_redirects_content_editor_to_content_creator_dashboard(self):
        Profile.objects.create(user=self.user, role="content_editor")
        session = self.client.session
        session["otp"] = "123456"
        session["user_id"] = self.user.id
        session.save()

        response = self.client.post(reverse("verify_otp"), {"otp": "123456"})

        self.assertRedirects(response, reverse("content_creator_dashboard"))
        dashboard_response = self.client.get(reverse("content_creator_dashboard"))
        self.assertTemplateUsed(dashboard_response, "Content_creator/index.html")

    def test_missing_credentials_show_an_error(self):
        response = self.client.post(reverse('login'), {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please enter your email and password.')
        self.assertTrue(response.context['show_login_modal'])

    def test_brand_logo_post_redirects_and_prevents_duplicate_save_on_refresh(self):
        response = self.client.post(reverse('brand-logo'), {
            'logo': SimpleUploadedFile('logo.png', b'fake-image-bytes', content_type='image/png'),
            'favicon': SimpleUploadedFile('favicon.png', b'fake-favicon-bytes', content_type='image/png')
        }, follow=False)

        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('brand-logo'))
        self.assertEqual(brandLogo.objects.count(), 1)

    def test_homepage_shows_active_notices_and_download_link(self):
        notice = Notice.objects.create(
            title='Exam Notice',
            image=SimpleUploadedFile('exam.pdf', b'pdf-bytes', content_type='application/pdf'),
            publish_date=date.today(),
            status=True,
        )
        news = Notice.objects.create(
            title='School News',
            description='A school update for families.',
            category='news',
            status=True,
        )

        response = self.client.get(reverse('index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Exam Notice')
        self.assertContains(response, 'School News')
        self.assertContains(response, reverse('download_notice', args=[notice.id]))
        self.assertEqual(list(response.context['notice_list']), [notice])
        self.assertEqual(list(response.context['news_list']), [news])

    def test_homepage_keeps_existing_school_message_section(self):
        SchoolMessage.objects.create(
            name="School Principal",
            image="messages/principal.jpg",
            message="Welcome to our school.",
        )

        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome to our school.")

    def test_notice_download_returns_file(self):
        notice = Notice.objects.create(
            title='Download Notice',
            image=SimpleUploadedFile('notice.pdf', b'pdf-content', content_type='application/pdf'),
            publish_date=date.today(),
            status=True,
        )

        response = self.client.get(reverse('download_notice', args=[notice.id]))

        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="notice.pdf"', response['Content-Disposition'])
        self.assertEqual(response.content, b'pdf-content')


class UserManagementViewTests(TestCase):
    def test_added_user_and_profile_appear_in_userlist(self):
        response = self.client.post(reverse("add-user"), {
            "username": "staffmember",
            "email": "staff@example.com",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
            "phone": "1234567890",
            "address": "School Road",
            "company_name": "BMDAV",
            "role": "content_editor",
            "status": "Active",
        }, follow=True)

        self.assertRedirects(response, reverse("userlist"))
        self.assertEqual(Profile.objects.count(), 1)
        profile = Profile.objects.select_related("user").get()
        self.assertEqual(profile.user.username, "staffmember")
        self.assertEqual(profile.role, "content_editor")
        self.assertContains(response, "staffmember")
        self.assertContains(response, "staff@example.com")
        self.assertContains(response, "Content Editor")

    def test_auth_user_without_profile_still_appears_in_userlist(self):
        user = get_user_model().objects.create_user(
            username="existinguser",
            email="existing@example.com",
            password="StrongPass123!",
        )

        response = self.client.get(reverse("userlist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, user.username)
        self.assertContains(response, user.email)
        self.assertContains(response, "—")

    def test_superuser_role_is_shown_as_super_admin(self):
        get_user_model().objects.create_superuser(
            username="superadmin",
            email="superadmin@example.com",
            password="StrongPass123!",
        )

        response = self.client.get(reverse("userlist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Super Admin")

    def test_add_user_page_shows_only_supported_roles(self):
        response = self.client.get(reverse("add-user"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="admin" selected>Admin')
        self.assertContains(response, 'value="content_editor" >Content Editor')

    def test_userlist_has_add_button_and_deleting_user_removes_profile(self):
        user = get_user_model().objects.create_user(
            username="stafftodelete",
            email="delete@example.com",
            password="StrongPass123!",
        )
        Profile.objects.create(user=user)

        page = self.client.get(reverse("userlist"))
        self.assertContains(page, reverse("add-user"))
        self.assertContains(page, reverse("edit-user", args=[user.id]))
        self.assertContains(page, reverse("delete-user", args=[user.id]))

        delete_url = reverse("delete-user", args=[user.id])
        self.assertEqual(self.client.get(delete_url).status_code, 405)
        response = self.client.post(delete_url)

        self.assertRedirects(response, reverse("userlist"))
        self.assertFalse(get_user_model().objects.filter(id=user.id).exists())
        self.assertFalse(Profile.objects.exists())

    def test_edit_user_updates_account_and_creates_a_missing_profile(self):
        user = get_user_model().objects.create_user(
            username="existingstaff",
            email="old@example.com",
            password="OriginalPass123!",
        )
        edit_url = reverse("edit-user", args=[user.id])

        page = self.client.get(edit_url)
        self.assertEqual(page.status_code, 200)

        response = self.client.post(edit_url, {
            "username": "updatedstaff",
            "email": "updated@example.com",
            "phone": "1234567890",
            "address": "Updated Road",
            "company_name": "BMDAV",
            "role": "content_editor",
            "status": "Active",
            "password": "",
            "confirm_password": "",
        })

        self.assertRedirects(response, reverse("userlist"))
        user.refresh_from_db()
        profile = Profile.objects.get(user=user)
        self.assertEqual(user.username, "updatedstaff")
        self.assertEqual(user.email, "updated@example.com")
        self.assertTrue(user.check_password("OriginalPass123!"))
        self.assertEqual(profile.role, "content_editor")
        self.assertEqual(profile.address, "Updated Road")


class SchoolMessageManagementViewTests(TestCase):
    def test_add_school_message_saves_selected_role(self):
        response = self.client.post(reverse("school-message"), {
            "name": "Principal",
            "role": "chairman",
            "image": SimpleUploadedFile(
                "principal.jpg",
                b"image-bytes",
                content_type="image/jpeg",
            ),
            "message": "Welcome to the school.",
        })

        self.assertRedirects(response, reverse("school-message-list"))
        school_message = SchoolMessage.objects.get()
        self.assertEqual(school_message.name, "Principal")
        self.assertEqual(school_message.role, "chairman")
        self.assertEqual(school_message.message, "Welcome to the school.")

    def test_add_school_message_rejects_an_invalid_role(self):
        response = self.client.post(reverse("school-message"), {
            "name": "School Leader",
            "role": "superintendent",
            "image": SimpleUploadedFile(
                "leader.jpg",
                b"image-bytes",
                content_type="image/jpeg",
            ),
            "message": "Welcome to the school.",
        })

        self.assertRedirects(response, reverse("school-message-list"))
        self.assertFalse(SchoolMessage.objects.exists())

    def test_school_message_list_links_to_edit_page(self):
        school_message = SchoolMessage.objects.create(
            name="Principal",
            role="chairman",
            image="messages/principal.jpg",
            message="Welcome to the school.",
        )

        response = self.client.get(reverse("school-message-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("edit-school-message", args=[school_message.id]))
        self.assertContains(response, "Chairman")

    def test_edit_school_message_updates_fields_and_keeps_image_when_omitted(self):
        school_message = SchoolMessage.objects.create(
            name="Principal",
            image="messages/principal.jpg",
            message="Old message.",
        )
        edit_url = reverse("edit-school-message", args=[school_message.id])

        page = self.client.get(edit_url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'value="Principal"')
        self.assertContains(page, 'value="principal" selected')

        response = self.client.post(edit_url, {
            "name": "Head Mistress",
            "role": "director",
            "message": "Updated school message.",
        })

        self.assertRedirects(response, reverse("school-message-list"))
        school_message.refresh_from_db()
        self.assertEqual(school_message.name, "Head Mistress")
        self.assertEqual(school_message.role, "director")
        self.assertEqual(school_message.message, "Updated school message.")
        self.assertEqual(school_message.image.name, "messages/principal.jpg")


class AboutSchoolViewTests(TestCase):
    def test_about_page_shows_vision_mission_layout_and_static_images(self):
        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="bm-about-vision"')
        self.assertContains(response, "images/vision-img.jpg")
        self.assertContains(response, "images/mission-img.jpg")
        self.assertContains(response, "images/dayanand.png")
        self.assertContains(response, "images/Hansraj.png")
        self.assertContains(response, "To nurture confident, compassionate and capable")
        self.assertContains(response, "To provide balanced and supportive education")
        self.assertLess(
            response.content.index(b"Our Vision"),
            response.content.index(b"Our Mission"),
        )

    def test_about_page_uses_available_school_image_in_full_width_hero(self):
        Carousel.objects.create(image="crousel/campus.jpg")

        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="about-hero-media"')
        self.assertContains(response, "/media/crousel/campus.jpg")
        self.assertIsNone(response.context["history_image"])

    def test_about_page_does_not_render_leadership_messages(self):
        SchoolMessage.objects.create(
            name="School Chairman",
            image="messages/chairman.jpg",
            message="A message about learning and character.",
        )
        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "A message about learning and character.")
        self.assertNotContains(response, "OUR LEADERSHIP")

    def test_leadership_message_pages_show_the_matching_role_only(self):
        chairman = SchoolMessage.objects.create(
            name="School Chairman",
            role="chairman",
            image="messages/chairman.jpg",
            message="Chairman note.",
        )
        director = SchoolMessage.objects.create(
            name="School Director",
            role="director",
            image="messages/director.jpg",
            message="Director note.",
        )
        principal = SchoolMessage.objects.create(
            name="Head Mistress",
            role="principal",
            image="messages/principal.jpg",
            message="Principal note.",
        )

        pages = (
            ("chairman-message", chairman, "Chairman note.", "/media/messages/chairman.jpg"),
            ("director-message", director, "Director note.", "/media/messages/director.jpg"),
            ("principal-message", principal, "Principal note.", "/media/messages/principal.jpg"),
        )
        for page_name, expected_message, expected_copy, expected_image in pages:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["message"], expected_message)
                self.assertContains(response, expected_copy)
                self.assertContains(response, expected_image)
                self.assertContains(response, 'class="leadership-message-layout"')
                self.assertContains(response, "leadership-messages.css")

    def test_header_has_leadership_submenu_links(self):
        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("chairman-message"))
        self.assertContains(response, reverse("director-message"))
        self.assertContains(response, reverse("principal-message"))


class InformationCentreFeaturesTests(TestCase):
    def test_information_centre_shows_school_special_features(self):
        response = self.client.get(reverse("information-centre"))

        self.assertEqual(response.status_code, 200)
        for feature in (
            "Special Features",
            "House System",
            "Dayanand House",
            "Shraddhanand House",
            "Aurobindo House",
            "Vivekanand House",
            "Online Classes for Extra Support",
            "Visits and Excursions",
            "Parental Collaboration",
            "Sustainability and Eco-Friendly Programmes",
            "Cultural Awareness",
            "Sports Facilities",
            "IIT-JEE and NEET Foundation",
            "State-of-the-Art Infrastructure for a Modern Learning Experience",
            "Smart Classrooms",
        ):
            with self.subTest(feature=feature):
                self.assertContains(response, feature)


class HeaderNoticeTickerTests(TestCase):
    def test_header_ticker_shows_active_notices_and_skips_other_records(self):
        Notice.objects.create(
            title="Admissions schedule updated",
            category="notice",
            status=True,
        )
        Notice.objects.create(
            title="Unpublished announcement",
            category="notice",
            status=False,
        )
        Notice.objects.create(
            title="News story only",
            category="news",
            status=True,
        )

        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="topbar-right topbar-notice-ticker"')
        self.assertContains(response, "Admissions schedule updated")
        self.assertNotContains(response, "Unpublished announcement")
        self.assertNotContains(response, "News story only")

    def test_header_ticker_shows_welcome_message_when_no_notices_are_published(self):
        response = self.client.get(reverse("about-school"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome to B.M. DAV Public School")


class FooterNavigationTests(TestCase):
    def test_footer_repeats_the_header_navigation_routes(self):
        response = self.client.get(reverse("index"))
        self.assertEqual(response.status_code, 200)

        route_names = (
            "index",
            "about-school",
            "chairman-message",
            "director-message",
            "principal-message",
            "academics",
            "admissions",
            "facilities",
            "student-life",
            "media-gallery",
            "photo-media-gallery",
            "video-media-gallery",
            "information-centre",
            "public-disclosure",
            "contact",
        )
        for route_name in route_names:
            with self.subTest(route=route_name):
                self.assertGreaterEqual(
                    response.content.count(reverse(route_name).encode()),
                    2,
                )


class PageStylesheetTests(TestCase):
    def test_each_school_page_loads_its_own_stylesheet_and_shared_school_theme(self):
        page_stylesheets = {
            "about-school": "about.css",
            "chairman-message": "leadership-messages.css",
            "director-message": "leadership-messages.css",
            "principal-message": "leadership-messages.css",
            "academics": "academics.css",
            "academic-calendar": "academic-calendar.css",
            "academic-exams": "academic-exams.css",
            "admissions": "admissions.css",
            "fee-structure": "fee-structure.css",
            "facilities": "facilities.css",
            "student-life": "student-life.css",
            "information-centre": "information-centre.css",
            "public-disclosure": "public-disclosure.css",
            "photo-media-gallery": "media-gallery.css",
            "video-media-gallery": "media-gallery.css",
            "contact": "contact.css",
            "student-enquiry": "student-enquiry.css",
        }

        for page, stylesheet in page_stylesheets.items():
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "css/school-pages.css")
                self.assertContains(response, f"css/{stylesheet}")


class AdminSidebarTests(TestCase):
    def test_current_admin_page_stays_active_with_its_section_open(self):
        response = self.client.get(reverse("brand-info"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/brand-info" class="nav-link active"')
        self.assertContains(response, 'aria-expanded="true" aria-controls="sidebarTables"')
        self.assertContains(response, 'class="collapse menu-dropdown show" id="General_Information"')
        self.assertContains(response, 'href="/userlist/"')
        self.assertContains(response, 'href="/add-user/"')

    def test_user_links_live_in_their_own_sidebar_section(self):
        response = self.client.get(reverse("userlist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="collapse menu-dropdown " id="General_Information"')
        self.assertContains(response, 'class="collapse menu-dropdown show" id="sidebarUserManagement"')
        self.assertContains(response, 'href="/userlist/" class="nav-link active"')
        self.assertContains(response, 'href="/add-user/"')

    def test_admin_brand_uses_the_uploaded_school_logo(self):
        brandLogo.objects.create(logo="Brand_Logo/older-logo.png")
        brandLogo.objects.create(logo="Brand_Logo/school-logo.png")

        response = self.client.get(reverse("brand-info"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'src="/media/Brand_Logo/school-logo.png"')
        self.assertNotContains(response, "older-logo.png")
        self.assertNotContains(response, "download.jpg")


class MediaGalleryViewTests(TestCase):
    def test_photo_and_video_subpages_show_only_their_media_type(self):
        photo = Gallery.objects.create(title="Classroom", image="gallery/classroom.jpg")
        video = Gallery.objects.create(title="Annual day", video="gallery/annual-day.mp4")
        mixed = Gallery.objects.create(
            title="School life",
            image="gallery/school-life.jpg",
            video="gallery/school-life.mp4",
        )
        event = Event.objects.create(
            title="School Celebration",
            image="inside_school/celebration.jpg",
            description="A celebration at school.",
        )

        photo_response = self.client.get(reverse("photo-media-gallery"))
        video_response = self.client.get(reverse("video-media-gallery"))

        self.assertEqual(photo_response.status_code, 200)
        self.assertEqual(list(photo_response.context["photo_gallery"]), [mixed, photo])
        self.assertContains(photo_response, "/media/gallery/classroom.jpg")
        self.assertContains(photo_response, 'href="/media/gallery/classroom.jpg" target="_blank"')
        self.assertContains(photo_response, "/media/gallery/school-life.jpg")
        self.assertNotContains(photo_response, "annual-day.mp4")
        self.assertNotContains(photo_response, "data-gallery-select")
        self.assertEqual(list(photo_response.context["events"]), [event])
        self.assertContains(photo_response, "School Celebration")

        self.assertEqual(video_response.status_code, 200)
        self.assertEqual(list(video_response.context["video_gallery"]), [mixed, video])
        self.assertContains(video_response, "/media/gallery/annual-day.mp4")
        self.assertContains(video_response, "/media/gallery/school-life.mp4")
        self.assertNotContains(video_response, "classroom.jpg")
        self.assertNotContains(video_response, "data-gallery-select")
        self.assertEqual(list(video_response.context["events"]), [event])
        self.assertContains(video_response, "School Celebration")

    def test_header_has_photo_and_video_gallery_submenu_links(self):
        response = self.client.get(reverse("photo-media-gallery"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("photo-media-gallery"))
        self.assertContains(response, reverse("video-media-gallery"))

    def test_legacy_gallery_route_redirects_to_photo_gallery(self):
        response = self.client.get(reverse("media-gallery"))

        self.assertRedirects(response, reverse("photo-media-gallery"))


class ContactEnquiryViewTests(TestCase):
    def setUp(self):
        brandInformation.objects.create(
            brand_name="B.M. DAV Public School",
            about_brand="A school community.",
            email="office@example.com",
            address="School Road",
        )

    @patch("School.views.send_mail", return_value=1)
    def test_valid_enquiry_is_sent_to_the_school_email(self, mocked_send_mail):
        response = self.client.post(reverse("contact"), {
            "name": "Parent Name",
            "email": "parent@example.com",
            "phone": "1234567890",
            "subject": "Admission enquiry",
            "message": "Please share admission details.",
        }, follow=True)

        self.assertRedirects(response, reverse("contact"))
        self.assertContains(response, "Your enquiry has been sent to the school.")
        self.assertEqual(mocked_send_mail.call_args.kwargs["recipient_list"], ["office@example.com"])
        self.assertIn("Parent Name", mocked_send_mail.call_args.kwargs["message"])

    @patch("School.views.send_mail")
    def test_invalid_email_is_rejected_without_sending(self, mocked_send_mail):
        response = self.client.post(reverse("contact"), {
            "name": "Parent Name",
            "email": "not-an-email",
            "subject": "Admission enquiry",
            "message": "Please share admission details.",
        })

        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "Please enter a valid email address.", status_code=400)
        mocked_send_mail.assert_not_called()


class StudentEnquiryViewTests(TestCase):
    def test_welcome_popup_links_to_student_enquiry_form(self):
        WelcomePopup.objects.create(heading="Admissions are open")
        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("student-enquiry"))

    @patch("School.views.send_mail", return_value=1)
    def test_valid_student_enquiry_is_saved_and_confirmation_email_is_sent(self, mocked_send_mail):
        response = self.client.post(reverse("student-enquiry"), {
            "student_name": "Aarav Sharma",
            "Guardian_name": "Parent Sharma",
            "applying_for_class": "Class 6",
            "dob": "2014-04-20",
            "gender": "male",
            "mobile": "9876543210",
            "email": "parent@example.com",
            "previous_school": "City School",
            "residential_address": "School Road, Motihari",
            "message": "Please share admission details.",
        }, follow=True)

        self.assertRedirects(response, reverse("student-enquiry"))
        self.assertContains(response, "A confirmation email was sent to parent@example.com.")
        self.assertEqual(mocked_send_mail.call_args.kwargs["recipient_list"], ["parent@example.com"])
        self.assertIn("Aarav Sharma", mocked_send_mail.call_args.kwargs["message"])
        enquiry = StudentEnquiry.objects.get()
        self.assertEqual(enquiry.student_name, "Aarav Sharma")
        self.assertEqual(enquiry.Guardian_name, "Parent Sharma")
        self.assertEqual(enquiry.applying_for_class, "Class 6")

    @patch("School.views.send_mail")
    def test_invalid_email_does_not_save_student_enquiry(self, mocked_send_mail):
        response = self.client.post(reverse("student-enquiry"), {
            "student_name": "Aarav Sharma",
            "Guardian_name": "Parent Sharma",
            "applying_for_class": "Class 6",
            "mobile": "9876543210",
            "email": "not-an-email",
            "message": "Please share admission details.",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["errors"]["email"], "Enter a valid email address.")
        self.assertFalse(StudentEnquiry.objects.exists())
        mocked_send_mail.assert_not_called()

    @patch("School.views.send_mail", side_effect=SMTPException("Email delivery failed."))
    def test_email_failure_keeps_enquiry_saved_and_displays_error(self, mocked_send_mail):
        response = self.client.post(reverse("student-enquiry"), {
            "student_name": "Aarav Sharma",
            "Guardian_name": "Parent Sharma",
            "applying_for_class": "Class 6",
            "mobile": "9876543210",
            "email": "parent@example.com",
            "message": "Please share admission details.",
        }, follow=True)

        self.assertRedirects(response, reverse("student-enquiry"))
        self.assertContains(response, "Your enquiry was saved, but we couldn&#x27;t send the confirmation email.")
        self.assertEqual(StudentEnquiry.objects.count(), 1)
        mocked_send_mail.assert_called_once()

    def test_email_is_required_for_student_enquiry(self):
        response = self.client.post(reverse("student-enquiry"), {
            "student_name": "Aarav Sharma",
            "Guardian_name": "Parent Sharma",
            "applying_for_class": "Class 6",
            "mobile": "9876543210",
            "message": "Please share admission details.",
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["errors"]["email"], "Email address is required.")
        self.assertFalse(StudentEnquiry.objects.exists())


class StudentEnquiryAdminTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="enquiry-admin",
            password="StrongPass123!",
        )
        self.client.force_login(user)

    def test_enquiry_list_shows_latest_records_and_admin_navigation(self):
        older = StudentEnquiry.objects.create(
            student_name="Older Student",
            Guardian_name="Older Guardian",
            applying_for_class="Class 2",
            mobile="9876543200",
            message="Older enquiry",
        )
        newer = StudentEnquiry.objects.create(
            student_name="Newer Student",
            Guardian_name="Newer Guardian",
            applying_for_class="Class 5",
            mobile="9876543210",
            email="parent@example.com",
            message="Please contact us.",
        )

        response = self.client.get(reverse("student_enquiry_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["enquiries"]), [newer, older])
        self.assertContains(response, "Newer Student")
        self.assertContains(response, "Student Enquiries")
        self.assertContains(response, reverse("student_enquiry_detail", args=[newer.id]))
        self.assertContains(response, 'href="/student-enquiries/" class="nav-link active"')
        self.assertContains(response, 'aria-expanded="true" aria-controls="sidebarTables"')

    def test_enquiry_details_show_submitted_information(self):
        enquiry = StudentEnquiry.objects.create(
            student_name="Aarav Sharma",
            Guardian_name="Parent Sharma",
            dob=date(2014, 4, 20),
            gender="male",
            applying_for_class="Class 6",
            mobile="9876543210",
            email="parent@example.com",
            previous_school="City School",
            residential_address="School Road, Motihari",
            message="Please share admission details.",
        )

        response = self.client.get(reverse("student_enquiry_detail", args=[enquiry.id]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Aarav Sharma")
        self.assertContains(response, "Parent Sharma")
        self.assertContains(response, "City School")
        self.assertContains(response, "Please share admission details.")

    def test_content_editor_uses_content_creator_enquiry_pages(self):
        account = get_user_model().objects.get(username="enquiry-admin")
        Profile.objects.create(user=account, role="content_editor")
        enquiry = StudentEnquiry.objects.create(
            student_name="Aarav Sharma",
            Guardian_name="Parent Sharma",
            applying_for_class="Class 6",
            mobile="9876543210",
            message="Please share admission details.",
        )

        list_response = self.client.get(reverse("content_creator_student_enquiry_list"))
        detail_response = self.client.get(
            reverse("content_creator_student_enquiry_detail", args=[enquiry.id])
        )

        self.assertTemplateUsed(list_response, "Content_creator/student_enquiries.html")
        self.assertTemplateUsed(
            detail_response, "Content_creator/student_enquiry_detail.html"
        )

    def test_enquiry_pages_require_authentication(self):
        enquiry = StudentEnquiry.objects.create(
            student_name="Aarav Sharma",
            Guardian_name="Parent Sharma",
            applying_for_class="Class 6",
            mobile="9876543210",
            message="Please share admission details.",
        )
        self.client.logout()

        protected_requests = (
            self.client.get(reverse("student_enquiry_list")),
            self.client.get(reverse("student_enquiry_detail", args=[enquiry.id])),
            self.client.post(reverse("delete_student_enquiry", args=[enquiry.id])),
        )
        for response in protected_requests:
            with self.subTest(response=response):
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("login")))
        self.assertTrue(StudentEnquiry.objects.filter(id=enquiry.id).exists())

    def test_delete_requires_post_and_removes_enquiry(self):
        enquiry = StudentEnquiry.objects.create(
            student_name="Aarav Sharma",
            Guardian_name="Parent Sharma",
            applying_for_class="Class 6",
            mobile="9876543210",
            message="Please share admission details.",
        )
        delete_url = reverse("delete_student_enquiry", args=[enquiry.id])

        get_response = self.client.get(delete_url)
        self.assertEqual(get_response.status_code, 405)
        self.assertTrue(StudentEnquiry.objects.filter(id=enquiry.id).exists())

        response = self.client.post(delete_url, follow=True)

        self.assertRedirects(response, reverse("student_enquiry_list"))
        self.assertFalse(StudentEnquiry.objects.filter(id=enquiry.id).exists())
        self.assertContains(response, "Student enquiry deleted successfully.")


class ContentCreatorRouteTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="content-creator",
            password="StrongPass123!",
        )
        Profile.objects.create(user=self.user, role="content_editor")
        self.client.force_login(self.user)

    def test_content_creator_pages_use_separate_routes_and_templates(self):
        enquiry = StudentEnquiry.objects.create(
            student_name="Aarav Sharma",
            Guardian_name="Parent Sharma",
            applying_for_class="Class 6",
            mobile="9876543210",
            message="Please share admission details.",
        )
        pages = (
            ("content_creator_dashboard", (), "Content_creator/index.html"),
            ("content_creator_brand_info", (), "Content_creator/add_brand_information.html"),
            ("content_creator_brand_logo", (), "Content_creator/brand_logo.html"),
            ("content_creator_notice_list", (), "Content_creator/notice_list.html"),
            ("content_creator_crousel", (), "Content_creator/crousel_list.html"),
            ("content_creator_school_message_list", (), "Content_creator/Schoolmessage.html"),
            ("content_creator_event_school", (), "Content_creator/inside_school.html"),
            ("content_creator_photo_gallery", (), "Content_creator/photo_gallery.html"),
            ("content_creator_welcome_popup", (), "Content_creator/welcome_popup.html"),
            ("content_creator_infrastructure", (), "Content_creator/infrastructure.html"),
            ("content_creator_seo_settings", (), "Content_creator/seo_settings.html"),
            ("content_creator_student_enquiry_list", (), "Content_creator/student_enquiries.html"),
            ("content_creator_student_enquiry_detail", (enquiry.id,), "Content_creator/student_enquiry_detail.html"),
            ("content_creator_edit_user", (self.user.id,), "Content_creator/edit_user.html"),
            ("content_creator_change_password", (), "Content_creator/change_password.html"),
        )

        for route_name, args, template_name in pages:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=args))
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template_name)

        admin_dashboard = self.client.get(reverse("dashboard"))
        self.assertTemplateUsed(admin_dashboard, "Admin/index.html")

    def test_content_creator_seo_creation_returns_to_its_own_route(self):
        response = self.client.post(reverse("content_creator_seo_settings"), {
            "meta_title": "Content creator SEO",
            "meta_description": "SEO settings created by a content creator.",
        })

        self.assertRedirects(response, reverse("content_creator_seo_settings"))
        self.assertTrue(SEOSetting.objects.filter(meta_title="Content creator SEO").exists())

    def test_content_creator_infrastructure_creation_returns_to_its_own_route(self):
        image_bytes = base64.b64decode(
            "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
        )
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.post(reverse("content_creator_infrastructure"), {
                    "category": "Library",
                    "description": "A welcoming reading space.",
                    "details": "<p>Library details.</p>",
                    "image": SimpleUploadedFile(
                        "library.gif",
                        image_bytes,
                        content_type="image/gif",
                    ),
                })

                self.assertRedirects(
                    response,
                    reverse("content_creator_infrastructure"),
                )
                item = Infrastructure.objects.get()
                self.assertEqual(item.category, "Library")
                self.assertTrue(os.path.isfile(item.image.path))

    def test_content_creator_notice_creation_returns_to_its_own_route(self):
        response = self.client.post(reverse("content_creator_add_notice"), {
            "title": "Content creator notice",
            "description": "A test notice.",
            "category": "news",
            "status": "on",
        })

        self.assertRedirects(response, reverse("content_creator_notice_list"))
        self.assertTrue(Notice.objects.filter(title="Content creator notice").exists())

    def test_content_creator_can_change_password_without_losing_session(self):
        response = self.client.post(reverse("content_creator_change_password"), {
            "old_password": "StrongPass123!",
            "new_password1": "NewStrongPass456!",
            "new_password2": "NewStrongPass456!",
        })

        self.assertRedirects(response, reverse("content_creator_change_password"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass456!"))
        self.assertIn("_auth_user_id", self.client.session)

    def test_content_creator_password_change_rejects_wrong_current_password(self):
        response = self.client.post(reverse("content_creator_change_password"), {
            "old_password": "wrong-password",
            "new_password1": "NewStrongPass456!",
            "new_password2": "NewStrongPass456!",
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your old password was entered incorrectly.")
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("StrongPass123!"))

    def test_admin_dashboard_uses_model_counts_without_download_controls(self):
        Notice.objects.create(title="School update", category="news")

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.context["total_notices"], 1)
        self.assertEqual(response.context["published_notices"], 1)
        self.assertEqual(response.context["total_enquiries"], 0)
        self.assertNotContains(response, "Download")


class NoticeManagementViewTests(TestCase):
    def test_add_notice_saves_description_and_category_without_an_image(self):
        response = self.client.post(reverse("add_notice"), {
            "title": "School update",
            "description": "Information for families.",
            "category": "news",
            "status": "on",
        })

        self.assertRedirects(response, reverse("notice_list"))
        notice = Notice.objects.get()
        self.assertEqual(notice.title, "School update")
        self.assertEqual(notice.description, "Information for families.")
        self.assertEqual(notice.category, "news")
        self.assertFalse(notice.image)
        self.assertTrue(notice.status)

    def test_edit_notice_updates_description_and_category(self):
        notice = Notice.objects.create(title="Old title")

        response = self.client.post(reverse("edit_notice", args=[notice.id]), {
            "title": "Updated title",
            "description": "Updated description.",
            "category": "news",
            "status": "on",
        })

        self.assertRedirects(response, reverse("notice_list"))
        notice.refresh_from_db()
        self.assertEqual(notice.title, "Updated title")
        self.assertEqual(notice.description, "Updated description.")
        self.assertEqual(notice.category, "news")
        self.assertTrue(notice.status)


class GalleryManagementViewTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        self.media_directory.cleanup()

    def test_gallery_can_be_created_with_a_video_without_an_image(self):
        response = self.client.post(reverse("photo_gallery"), {
            "title": "School event",
            "status": "on",
            "video": SimpleUploadedFile("event.mp4", b"video-data", content_type="video/mp4"),
        })

        self.assertRedirects(response, reverse("photo_gallery"))
        gallery = Gallery.objects.get()
        self.assertEqual(gallery.title, "School event")
        self.assertFalse(gallery.image)
        self.assertTrue(gallery.video)
        self.assertTrue(os.path.isfile(gallery.video.path))

        page = self.client.get(reverse("photo_gallery"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "No image")
        self.assertContains(page, gallery.video.url)

    def test_edit_gallery_updates_video(self):
        gallery = Gallery.objects.create(title="School event")
        response = self.client.post(reverse("edit_gallery", args=[gallery.id]), {
            "title": "Updated event",
            "status": "on",
            "video": SimpleUploadedFile("updated-event.mp4", b"updated-video", content_type="video/mp4"),
        })

        self.assertRedirects(response, reverse("photo_gallery"))
        gallery.refresh_from_db()
        self.assertEqual(gallery.title, "Updated event")
        self.assertTrue(os.path.isfile(gallery.video.path))


class FacilitiesViewTests(TestCase):
    def test_homepage_shows_vision_mission_layout_and_static_images(self):
        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="vision-mission"')
        self.assertContains(response, "images/vision-img.jpg")
        self.assertContains(response, "images/mission-img.jpg")
        self.assertContains(response, "images/dayanand.png")
        self.assertContains(response, "images/Hansraj.png")
        self.assertLess(
            response.content.index(b"Our Vision"),
            response.content.index(b"Our Mission"),
        )

    def test_homepage_renders_dynamic_infrastructure_cards(self):
        item = Infrastructure.objects.create(
            image="infrastructure/sports.jpg",
            category="Sports",
            description="Outdoor courts and fields.",
            details="<p>Sports facilities details.</p>",
        )

        response = self.client.get(reverse("index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Infrastructure That Empowers Learning")
        self.assertContains(response, "Outdoor courts and fields.")
        self.assertContains(response, 'id="facilities"')
        self.assertContains(response, reverse("infrastructure_detail", args=[item.id]))

    def test_facilities_page_renders_infrastructure_records(self):
        sports = Infrastructure.objects.create(
            image="infrastructure/sports.jpg",
            category="Sports",
            description="Outdoor courts and fields.",
            details="Sports facilities details.",
        )
        Infrastructure.objects.create(
            image="infrastructure/library.jpg",
            category="Library",
            description="Books and research resources.",
            details="Library details.",
        )

        response = self.client.get(reverse("facilities"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Infrastructure That Empowers Learning")
        self.assertContains(response, sports.image.url)
        self.assertContains(response, reverse("infrastructure_detail", args=[sports.id]))
        self.assertContains(response, "Sports facilities details.")
        self.assertLess(
            response.content.index(b"<h3>Sports</h3>"),
            response.content.index(b"<h3>Library</h3>"),
        )

    def test_infrastructure_detail_has_its_own_page(self):
        item = Infrastructure.objects.create(
            image="infrastructure/library.jpg",
            category="Library",
            description="A welcoming reading space.",
            details="<p><strong>Books and research resources.</strong></p>",
        )

        response = self.client.get(reverse("infrastructure_detail", args=[item.id]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "Home/Menus/infrastructure_detail.html")
        self.assertContains(response, "Books and research resources.")
        self.assertNotContains(response, item.image.url)

    def test_facilities_page_shows_empty_state_without_records(self):
        response = self.client.get(reverse("facilities"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Infrastructure details are being updated.")


class InfrastructureManagementViewTests(TestCase):
    def setUp(self):
        self.media_directory = TemporaryDirectory()
        self.settings_override = override_settings(MEDIA_ROOT=self.media_directory.name)
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable()
        self.media_directory.cleanup()

    def test_infrastructure_and_seo_sidebar_items_are_active_on_their_pages(self):
        for route_name in ("infrastructure", "seo_settings"):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertContains(
                    response,
                    f'href="{reverse(route_name)}" class="nav-link active"',
                )
                self.assertContains(
                    response,
                    '<div class="collapse menu-dropdown show" id="General_Information">',
                )
                self.assertContains(response, 'aria-expanded="true"')

    def test_infrastructure_form_saves_uploaded_image_and_editor_details(self):
        image_bytes = base64.b64decode(
            "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
        )
        response = self.client.post(reverse("infrastructure"), {
            "category": "Library",
            "description": "A welcoming reading space.",
            "details": (
                "<p><strong>Library details and resources.</strong></p>"
                "<script>alert('unsafe')</script>"
                "<a href='javascript:alert(1)'>unsafe link</a>"
            ),
            "image": SimpleUploadedFile("library.gif", image_bytes, content_type="image/gif"),
        })

        self.assertRedirects(response, reverse("infrastructure"))
        item = Infrastructure.objects.get()
        self.assertEqual(item.category, "Library")
        self.assertEqual(item.description, "A welcoming reading space.")
        self.assertEqual(
            item.details,
            "<p><strong>Library details and resources.</strong></p><a>unsafe link</a>",
        )
        self.assertTrue(os.path.isfile(item.image.path))

    def test_infrastructure_form_rejects_empty_rich_text_details(self):
        image_bytes = base64.b64decode(
            "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
        )
        response = self.client.post(reverse("infrastructure"), {
            "category": "Library",
            "description": "A welcoming reading space.",
            "details": "<p><br></p>",
            "image": SimpleUploadedFile("library.gif", image_bytes, content_type="image/gif"),
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter infrastructure details.")
        self.assertFalse(Infrastructure.objects.exists())

    def test_infrastructure_edit_updates_record_and_keeps_existing_image(self):
        item = Infrastructure.objects.create(
            image="infrastructure/existing.gif",
            category="Library",
            description="Original description.",
            details="<p>Original details.</p>",
        )

        response = self.client.post(
            reverse("edit_infrastructure", args=[item.id]),
            {
                "category": "Updated Library",
                "description": "Updated description.",
                "details": "<p><strong>Updated details.</strong></p>",
            },
        )

        self.assertRedirects(response, reverse("infrastructure"))
        item.refresh_from_db()
        self.assertEqual(item.category, "Updated Library")
        self.assertEqual(item.description, "Updated description.")
        self.assertEqual(item.details, "<p><strong>Updated details.</strong></p>")
        self.assertEqual(item.image.name, "infrastructure/existing.gif")

    def test_infrastructure_delete_requires_post(self):
        item = Infrastructure.objects.create(
            image="infrastructure/existing.gif",
            category="Library",
            description="A welcoming reading space.",
            details="Library details.",
        )

        response = self.client.get(reverse("delete_infrastructure", args=[item.id]))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Infrastructure.objects.filter(pk=item.id).exists())

        response = self.client.post(reverse("delete_infrastructure", args=[item.id]))

        self.assertRedirects(response, reverse("infrastructure"))
        self.assertFalse(Infrastructure.objects.filter(pk=item.id).exists())
