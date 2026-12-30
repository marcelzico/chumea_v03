# utilisateur/admin.py

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Utilisateur, Profil


class ProfilInline(admin.TabularInline):
    model = Profil
    extra = 0
    fields = (
        'titre', 'profil', 'service', 'specialite',
        'actif', 'date_debut', 'date_fin',
    )
    autocomplete_fields = ('service',)


@admin.register(Utilisateur)
class UtilisateurAdmin(BaseUserAdmin):
    list_display = (
        'email', 'nom', 'prenom',
        'is_active', 'is_staff', 'is_superuser',
        'visible_pour_admin', 'is_deleted',
    )
    list_filter = (
        'is_active', 'is_staff', 'is_superuser',
        'visible_pour_admin', 'is_deleted',
    )
    search_fields = ('email', 'nom', 'prenom')
    ordering = ('nom', 'prenom')
    inlines = [ProfilInline]

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Identité', {'fields': ('nom', 'prenom', 'telephone')}),
        ('Permissions Django (admin technique)', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'description': (
                "Ces champs ne concernent QUE l'admin Django (/admin/). "
                "Les permissions métier CHUMEA sont portées par les profils."
            ),
        }),
        ('Visibilité CHUMEA', {
            'fields': ('visible_pour_admin',),
            'description': (
                "Décocher pour cacher l'utilisateur dans "
                "/administration/utilisateurs/ (recommandé pour les superusers)."
            ),
        }),
        ('Soft delete', {
            'fields': ('is_deleted',),
            'description': (
                "Cocher pour marquer l'utilisateur comme supprimé. "
                "Il n'apparaîtra plus dans l'interface CHUMEA mais restera "
                "en base — décocher pour le restaurer."
            ),
        }),
        ('Dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email', 'nom', 'prenom',
                'password1', 'password2',
                'is_active', 'is_staff',
                'visible_pour_admin',
            ),
        }),
    )

    # ---- Actions personnalisées ----
    actions = ['action_restaurer', 'action_soft_delete']

    @admin.action(description="Restaurer les utilisateurs sélectionnés (annuler le soft delete)")
    def action_restaurer(self, request, queryset):
        count = queryset.update(is_deleted=False, is_active=True)
        self.message_user(
            request,
            f"{count} utilisateur(s) restauré(s).",
        )

    @admin.action(description="Marquer comme supprimés (soft delete)")
    def action_soft_delete(self, request, queryset):
        count = queryset.update(is_deleted=True, is_active=False)
        self.message_user(
            request,
            f"{count} utilisateur(s) marqué(s) comme supprimés. "
            "Ils n'apparaîtront plus dans l'interface CHUMEA.",
        )
        
    def get_queryset(self, request):
        """
        L'admin Django doit voir TOUS les utilisateurs, y compris les
        soft-deleted, pour pouvoir les restaurer. On utilise donc
        `all_objects` au lieu du manager par défaut (`objects`).
        """
        return Utilisateur.all_objects.all()

@admin.register(Profil)
class ProfilAdmin(admin.ModelAdmin):
    list_display = (
        'utilisateur', 'titre', 'profil', 'service',
        'specialite', 'actif', 'is_deleted',
    )
    list_filter = ('profil', 'service', 'actif', 'titre', 'is_deleted')
    search_fields = (
        'utilisateur__email', 'utilisateur__nom', 'utilisateur__prenom',
    )
    autocomplete_fields = ('utilisateur', 'service')

    def get_queryset(self, request):
        """Voir tous les profils, y compris soft-deleted."""
        return Profil.all_objects.select_related('utilisateur', 'service').all()


