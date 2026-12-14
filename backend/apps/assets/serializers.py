from rest_framework import serializers
from .models import FixedAsset, DepreciationEntry


class FixedAssetSerializer(serializers.ModelSerializer):
    book_value = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)
    monthly_depreciation = serializers.DecimalField(max_digits=18, decimal_places=2, read_only=True)

    class Meta:
        model = FixedAsset
        fields = '__all__'
        read_only_fields = ['company', 'accumulated_depreciation', 'status', 'disposal_date']


class DepreciationEntrySerializer(serializers.ModelSerializer):
    asset_name = serializers.CharField(source='asset.name', read_only=True)

    class Meta:
        model = DepreciationEntry
        fields = '__all__'
        read_only_fields = ['company']
