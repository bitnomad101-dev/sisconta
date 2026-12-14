from django.contrib import admin
from .models import Tax, TaxScale, TaxBracket, TaxDeclaration


class BracketInline(admin.TabularInline):
    model = TaxBracket
    extra = 1


@admin.register(TaxScale)
class TaxScaleAdmin(admin.ModelAdmin):
    inlines = [BracketInline]


admin.site.register(Tax)
admin.site.register(TaxDeclaration)
