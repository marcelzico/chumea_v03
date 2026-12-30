# audit/admin.py
"""
Admin Django du journal d'audit — LECTURE SEULE.

Le journal est append-only : ni ajout, ni modification, ni suppression
via l'admin. Seule la consultation et l'export CSV sont permis.
"""

import csv

from django.contrib import admin
from django.http import HttpResponse

from audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = (
        'timestamp', 'acteur_email', 'action', 'categorie',
        'niveau', 'cible_type', 'cible_libelle',
    )
    list_filter = ('categorie', 'niveau', 'action', 'cible_type', 'timestamp')
    search_fields = (
        'acteur_email', 'acteur_nom_complet',
        'cible_libelle', 'action',
    )
    readonly_fields = (
        'id', 'timestamp',
        'acteur', 'acteur_email', 'acteur_nom_complet',
        'action', 'categorie', 'niveau',
        'cible_type', 'cible_id', 'cible_libelle',
        'metadata', 'ip_address', 'user_agent',
    )
    date_hierarchy = 'timestamp'
    ordering = ('-timestamp',)

    # ---- Interdictions ----
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    # ---- Export CSV ----
    actions = ['exporter_csv']

    @admin.action(description="Exporter les entrées sélectionnées en CSV")
    def exporter_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="audit_log.csv"'
        response.write('\ufeff')  # BOM UTF-8

        writer = csv.writer(response)
        writer.writerow([
            'timestamp', 'acteur_email', 'acteur_nom_complet',
            'action', 'categorie', 'niveau',
            'cible_type', 'cible_id', 'cible_libelle',
            'ip_address', 'metadata',
        ])
        for log in queryset:
            writer.writerow([
                log.timestamp.isoformat(),
                log.acteur_email,
                log.acteur_nom_complet,
                log.action,
                log.categorie,
                log.niveau,
                log.cible_type,
                log.cible_id,
                log.cible_libelle,
                log.ip_address or '',
                log.metadata,
            ])
        return response


