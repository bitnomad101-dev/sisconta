from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import change_password, login, logout, me, UserManagementViewSet

router = DefaultRouter()
router.register(r'users', UserManagementViewSet, basename='user')

urlpatterns = [
    path('login/', login),
    path('logout/', logout),
    path('me/', me),
    path('change-password/', change_password),
    path('', include(router.urls)),
]
