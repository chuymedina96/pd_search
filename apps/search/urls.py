from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name="root"),
    path('about', views.about, name='about'),
    path('officers/', views.display_cops),
    path('searchresult/', views.searchresult),
    path('officers/<int:officer_id>/', views.viewOfficer),
    path('postreview/', views.postreview),
]