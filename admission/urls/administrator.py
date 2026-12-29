from django.urls import path
from admission.views import administrator as views

app_name = 'admission_admin'

urlpatterns = [
    path('', views.AdmissionListView.as_view(), name='liste'),
    path('nouveau/', views.AdmissionCreateView.as_view(), name='create'),
    path('<uuid:pk>/', views.AdmissionDetailView.as_view(), name='detail'),
]

