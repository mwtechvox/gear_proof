from django.urls import path

from . import views

urlpatterns = [
    path('csrf/', views.csrf_token),
    path('login/', views.sign_in),
    path('logout/', views.sign_out),
    path('me/', views.me),
]
