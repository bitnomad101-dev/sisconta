from django.urls import path
from .views import login, logout, me, change_password

urlpatterns = [
    path('login/', login),
    path('logout/', logout),
    path('me/', me),
    path('change-password/', change_password),
]
