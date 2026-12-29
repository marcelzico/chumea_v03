{% extends "patients/base_patients.html" %}

{% block title %}{% if object %}Modifier{% else %}Nouveau{% endif %} patient{% endblock %}

{% block patients_content %}
<div class="container py-4">
  <h1 class="h3 mb-4">{% if object %}Modifier le patient{% else %}Nouveau patient{% endif %}</h1>

  <form method="post" novalidate>
    {% csrf_token %}
    <div class="row g-3">
      <div class="col-12 col-md-6">
        <label class="form-label" for="{{ form.nom.id_for_label }}">Nom *</label>
        {{ form.nom }}
        {% if form.nom.errors %}<div class="text-danger small">{{ form.nom.errors|join:", " }}</div>{% endif %}
      </div>
      <div class="col-12 col-md-6">
        <label class="form-label" for="{{ form.prenom.id_for_label }}">Prénom *</label>
        {{ form.prenom }}
        {% if form.prenom.errors %}<div class="text-danger small">{{ form.prenom.errors|join:", " }}</div>{% endif %}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.genre.id_for_label }}">Genre *</label>
        {{ form.genre }}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.date_naissance.id_for_label }}">Date de naissance *</label>
        {{ form.date_naissance }}
        {% if form.date_naissance.errors %}<div class="text-danger small">{{ form.date_naissance.errors|join:", " }}</div>{% endif %}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.groupe_sanguin.id_for_label }}">Groupe sanguin</label>
        {{ form.groupe_sanguin }}
      </div>
      <div class="col-12">
        <label class="form-label" for="{{ form.lieu_naissance.id_for_label }}">Lieu de naissance</label>
        {{ form.lieu_naissance }}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.commune.id_for_label }}">Commune</label>
        {{ form.commune }}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.fokontany.id_for_label }}">Fokontany (référentiel)</label>
        {{ form.fokontany }}
      </div>
      <div class="col-12 col-md-4">
        <label class="form-label" for="{{ form.fokontany_libre.id_for_label }}">Fokontany (saisie libre)</label>
        {{ form.fokontany_libre }}
        <div class="form-text">Utiliser si le fokontany n'est pas dans le référentiel.</div>
      </div>
      <div class="col-12">
        <label class="form-label" for="{{ form.adresse_exacte.id_for_label }}">Adresse exacte</label>
        {{ form.adresse_exacte }}
      </div>
      <div class="col-12 col-md-6">
        <label class="form-label" for="{{ form.telephone.id_for_label }}">Téléphone</label>
        {{ form.telephone }}
      </div>
      <div class="col-12">
        <div class="form-check">
          {{ form.forcer_incoherence }}
          <label class="form-check-label" for="{{ form.forcer_incoherence.id_for_label }}">
            {{ form.forcer_incoherence.label }}
          </label>
        </div>
      </div>
    </div>

    {% if form.non_field_errors %}
      <div class="alert alert-danger mt-3">{{ form.non_field_errors|join:" " }}</div>
    {% endif %}

    <div class="d-flex gap-2 mt-4">
      <button type="submit" class="btn btn-primary">Enregistrer</button>
      <a href="{% url 'patients:administrator:list' %}" class="btn btn-outline-secondary">Annuler</a>
    </div>
  </form>
</div>
{% endblock %}
