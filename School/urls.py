from django.urls import path
from django.views.generic import TemplateView
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('about/', views.about_school, name='about-school'),
    path('messages/chairman/', views.leadership_message, {'role': 'chairman'}, name='chairman-message'),
    path('messages/director/', views.leadership_message, {'role': 'director'}, name='director-message'),
    path('messages/principal/', views.leadership_message, {'role': 'principal'}, name='principal-message'),
    path('academics/', TemplateView.as_view(template_name='Home/Menus/academics.html'), name='academics'),
    path('admissions/', TemplateView.as_view(template_name='Home/Menus/admissions.html'), name='admissions'),
    path('facilities/', TemplateView.as_view(template_name='Home/Menus/facilities.html'), name='facilities'),
    path('student-life/', TemplateView.as_view(template_name='Home/Menus/student-life.html'), name='student-life'),
    path('gallery/', views.media_gallery, name='media-gallery'),
    path('gallery/photos/', views.photo_media_gallery, name='photo-media-gallery'),
    path('gallery/videos/', views.video_media_gallery, name='video-media-gallery'),
    path('information-centre/', TemplateView.as_view(template_name='Home/Menus/information-centre.html'), name='information-centre'),
    path('public-disclosure/', TemplateView.as_view(template_name='Home/Menus/public-disclosure.html'), name='public-disclosure'),
    path('contact/', views.contact, name='contact'),
    path('student-enquiry/', views.student_enquiry, name='student-enquiry'),
    path('student-enquiries/', views.student_enquiry_list, name='student_enquiry_list'),
    path('student-enquiries/<int:enquiry_id>/', views.student_enquiry_detail, name='student_enquiry_detail'),
    path('student-enquiries/<int:enquiry_id>/delete/', views.delete_student_enquiry, name='delete_student_enquiry'),
    
    #=============== Start Admin data urls =========================
    path('login/', views.Login, name='login'),
    path("verify-otp/", views.VerifyOTP, name="verify_otp"),
    path('logout/', views.Logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('brand-info/', views.Brand_info, name='brand-info'),

    path('brand-logo/', views.Brand_logo, name='brand-logo'),
    path('brand-logos/delete/<int:logo_id>/', views.delete_brand_logo, name='delete_brand_logo'),

    path("notice/", views.Notice_list, name="notice_list"),
    path("add-notice/", views.Add_notice, name="add_notice"),
    path("edit-notice/<int:id>/", views.Edit_notice, name="edit_notice"),
    path("delete-notice/<int:id>/", views.Delete_notice, name="delete_notice"),
    path("download-notice/<int:notice_id>/", views.download_notice, name="download_notice"),
    
    path('crousel/', views.add_crousel, name='crousel'),
    path('crousel/delete/<int:crousel_id>/', views.delete_crousel, name='delete_crousel'),

    path('school-message-list/', views.list_school_message, name='school-message-list'),
    path('school-message/', views.add_school_message, name='school-message'),
    path('school-message/edit/<int:id>/', views.edit_school_message, name='edit-school-message'),
    path('school-message/delete/<int:id>/', views.delete_school_message, name='delete-school-message'),

    path("event-school/",views.Event_School,name="event_school"),
    path("event-school/edit/<int:id>/",views.Edit_Event_School,name="edit_event_school"),
    path("event-school/delete/<int:id>/",views.Delete_Event_School,name="delete_event_school"),

    path("photo-gallery/",views.Photo_Gallery, name="photo_gallery"),
    path("photo-gallery/edit/<int:id>/",views.Edit_Gallery,name="edit_gallery"),
    path("photo-gallery/delete/<int:id>/",views.Delete_Gallery,name="delete_gallery"),

    path('welcome-popup/', views.welcome_popup, name='welcome_popup'),
    path('welcome-popup/edit/<int:id>/',views.edit_welcome_popup,name='edit_welcome_popup'),
    path('welcome-popup/delete/<int:id>/',views.delete_welcome_popup,name='delete_welcome_popup'),

    path('userlist/', views.userlist, name='userlist'),
    path('add-user/', views.add_user, name='add-user'),
    path('userlist/edit/<int:user_id>/', views.edit_user, name='edit-user'),
    path('userlist/delete/<int:user_id>/', views.delete_user, name='delete-user'),

]