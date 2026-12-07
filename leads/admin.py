from django.contrib import admin
from .models import Lead

@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'company', 'phone', 'object_type', 'source', 'status', 'pd_consent', 'marketing_consent', 'created_at')
    list_filter = ('status', 'source', 'pd_consent', 'marketing_consent', 'object_type', 'created_at')
    search_fields = ('name', 'company', 'phone', 'email', 'message', 'manager_notes')
    list_editable = ('status',)
    readonly_fields = ('pd_consent', 'marketing_consent', 'consent_timestamp', 'created_at', 'updated_at')
    fieldsets = (
        ('Контактная информация', {
            'fields': ('name', 'company', 'phone', 'email')
        }),
        ('Параметры объекта (B2B расчет)', {
            'fields': ('object_type', 'area_range', 'service_needed', 'timeline', 'estimated_cost', 'message')
        }),
        ('Согласия 152-ФЗ и 38-ФЗ', {
            'fields': ('pd_consent', 'marketing_consent', 'consent_timestamp')
        }),
        ('Статус и ведение лида (CRM)', {
            'fields': ('source', 'status', 'manager_notes', 'created_at', 'updated_at')
        }),
    )
