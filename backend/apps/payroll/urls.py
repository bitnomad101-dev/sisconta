from rest_framework.routers import DefaultRouter
from .views import EmployeeViewSet, PayrollViewSet

router = DefaultRouter()
router.register('employees', EmployeeViewSet, basename='employee')
router.register('payrolls', PayrollViewSet, basename='payroll')
urlpatterns = router.urls
