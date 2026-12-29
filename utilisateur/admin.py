from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from core.admin import BaseModelAdmin
from .models import (
    Profil, Utilisateur
)


class UtilisateurChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Utilisateur


class UtilisateurCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilisateur
        fields = ('email', 'nom', 'prenom',)


@admin.register(Utilisateur)
class UtilisateurAdmin(BaseUserAdmin, BaseModelAdmin):
    form = UtilisateurChangeForm
    add_form = UtilisateurCreationForm
    model = Utilisateur

    list_display = ('email', 'nom', 'prenom', 'is_active', 'is_staff', 'is_deleted')
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    search_fields = ('email', 'nom', 'prenom')
    ordering = ('nom', 'prenom')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Identité', {'fields': ('nom', 'prenom', 'telephone')}),
        ('Profil', {'fields': ('profil', 'specialite')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'nom', 'prenom', 'password1', 'password2'),
        }),
    )


@admin.register(Profil)
class ProfilAdmin(BaseModelAdmin):
    list_display = ('identifiant_service', 'profil', 'service', 'utilisateur', 'is_deleted')
    search_fields = ('profil', 'identifiant_service', 'service')


