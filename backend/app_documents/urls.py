from django.urls import path

from app_documents.views.request_views import RequestCreateView, RequestDetailView


urlpatterns = [
    path("api/v1/request/", RequestCreateView.as_view(), name='create-request'),
    path("api/v1/request/<str:request_id>/", RequestDetailView.as_view(), name='detail-request'),
]

