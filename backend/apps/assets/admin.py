from django.contrib import admin
from .models import FixedAsset, DepreciationEntry

admin.site.register(FixedAsset)
admin.site.register(DepreciationEntry)
