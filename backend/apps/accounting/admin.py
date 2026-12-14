from django.contrib import admin
from .models import Account, FiscalYear, JournalEntry, JournalLine


class JournalLineInline(admin.TabularInline):
    model = JournalLine
    extra = 0


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('number', 'date', 'description', 'status', 'source')
    list_filter = ('status', 'source')
    inlines = [JournalLineInline]


admin.site.register(Account)
admin.site.register(FiscalYear)
