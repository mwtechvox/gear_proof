from django.urls import path

from . import views
from . import workflow_views
from . import proof_views

urlpatterns = [
    path('supplier-parts/', workflow_views.SupplierParts.as_view()),
    path('part-requests/', workflow_views.Requests.as_view()),
    path('part-requests/<int:pk>/offers/', workflow_views.RequestOffers.as_view()),
    path('supplier-offers/<int:pk>/select/', workflow_views.SelectOffer.as_view()),
    path('supplier-offers/<int:pk>/instructions/', workflow_views.OfferInstructions.as_view()),
    path('offer-notifications/', workflow_views.OfferNotifications.as_view()),
    path('offer-notifications/<int:pk>/read/', workflow_views.ReadOfferNotification.as_view()),
    path('proofs/', proof_views.ProofList.as_view()),
    path('proofs/<int:pk>/verify/', proof_views.VerifyProof.as_view()),
    path('meters/', workflow_views.Meters.as_view()),
    path('meters/<int:pk>/', workflow_views.AddMeter.as_view()),
    path('work/', workflow_views.Work.as_view()),
    path('supplied-history/', workflow_views.SuppliedHistory.as_view()),
    path('organizations/mines/', views.MineList.as_view()),
    path('equipment/', views.EquipmentList.as_view()),
    path('equipment/<int:pk>/readings/', views.EquipmentReadings.as_view()),
    path('equipment/<int:pk>/parts/', views.EquipmentParts.as_view()),
    path('marketplace/', views.MarketplaceList.as_view()),
    path('definitions/', views.DefinitionList.as_view()),
    path('definitions/<int:pk>/pm-rules/', views.DefinitionRuleList.as_view()),
    path('passports/', views.PassportList.as_view()),
    path('passports/<int:pk>/', views.PassportDetail.as_view()),
    path('passports/<int:pk>/offer/', views.OfferPassport.as_view()),
    path('transfers/', views.TransferList.as_view()),
    path('transfers/<int:pk>/decision/', views.TransferDecision.as_view()),
    path('passports/<int:pk>/install/', views.InstallPassport.as_view()),
    path('passports/<int:pk>/remove/', views.RemovePassport.as_view()),
    path('passports/<int:pk>/maintenance/', views.PassportMaintenance.as_view()),
    path('documents/<int:pk>/download/', views.DownloadDocument.as_view()),
    path('documents/<int:pk>/verify/', views.VerifyDocument.as_view()),
]
