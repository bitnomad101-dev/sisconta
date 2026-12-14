from rest_framework import serializers
from .models import Tax, TaxScale, TaxBracket, TaxDeclaration


class TaxSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tax
        fields = '__all__'
        read_only_fields = ['company']


class TaxBracketSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxBracket
        fields = ['id', 'lower_bound', 'upper_bound', 'rate']


class TaxScaleSerializer(serializers.ModelSerializer):
    brackets = TaxBracketSerializer(many=True, read_only=True)

    class Meta:
        model = TaxScale
        fields = ['id', 'company', 'name', 'kind', 'year', 'exempt_minimum', 'active', 'brackets']


class TaxDeclarationSerializer(serializers.ModelSerializer):
    tax_name = serializers.CharField(source='tax.name', read_only=True)

    class Meta:
        model = TaxDeclaration
        fields = '__all__'
        read_only_fields = ['company', 'journal_entry', 'payment_entry', 'status']

    def validate(self, attrs):
        start = attrs.get('period_start', getattr(self.instance, 'period_start', None))
        end = attrs.get('period_end', getattr(self.instance, 'period_end', None))
        if start and end and end < start:
            raise serializers.ValidationError({'period_end': 'El fin del período no puede ser anterior al inicio.'})
        for field in ('base_amount', 'amount'):
            value = attrs.get(field)
            if value is not None and value < 0:
                raise serializers.ValidationError({field: 'El importe no puede ser negativo.'})
        return attrs
