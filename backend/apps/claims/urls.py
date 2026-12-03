from django.urls import path

from . import views

urlpatterns = [
    path('claims/', views.ClaimList.as_view()),
    path('claims/<int:pk>/', views.ClaimDetail.as_view()),
    path('claims/<int:pk>/decision/', views.ClaimDecision.as_view()),
]
