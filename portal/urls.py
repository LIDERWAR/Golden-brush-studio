from django.urls import path
from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.portal_dashboard, name='dashboard'),
    path('profile/', views.portal_profile, name='profile'),
    path('login/', views.portal_login, name='login'),
    path('register/', views.portal_register, name='register'),
    path('logout/', views.portal_logout, name='logout'),
    path('files/doc/<int:doc_id>/', views.portal_download_document, name='download_document'),
    path('files/photo/<int:photo_id>/', views.portal_view_photo, name='view_photo'),
]
