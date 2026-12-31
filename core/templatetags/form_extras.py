# core/templatetags/form_extras.py
from django import template
register = template.Library()


@register.filter
def lookup(form, field_name):
    """Retourne le champ de formulaire correspondant au nom donné."""
    try:
        return form[field_name]
    except KeyError:
        return ''

