/* ============================================================
   Formulaire patient — anti-doublon + cascade géographique
   ============================================================
   Dépend de :
   - Bootstrap 5 (pour l'affichage des alerts, pas critique)
   - endpoints API :
       GET /api/geographie/cascade/provinces/
       GET /api/geographie/cascade/regions/?province=<pk>
       GET /api/geographie/cascade/districts/?region=<pk>
       GET /api/geographie/cascade/communes/?district=<pk>
       GET /api/geographie/cascade/fokontany/?commune=<pk>
       GET /api/patients/verifier-doublon/?nom=&prenom=&date_naissance=&genre=
*/

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {

    // =========================================================
    // 1) CASCADE GÉOGRAPHIQUE
    // =========================================================
    const el = (id) => document.getElementById(id);

    const selProvince = el('id_filtre_province');
    const selRegion   = el('id_filtre_region');
    const selDistrict = el('id_filtre_district');
    const selCommune  = el('id_commune');
    const selFokontany = el('id_fokontany');

    // URLs récupérées depuis le <form data-*>
    const form = el('patient-form');
    const apiBase = '/api/geographie/cascade/';

    // ---- Helpers ----
    function viderSelect(select, placeholder) {
      if (!select) return;
      select.innerHTML = '';
      const opt = document.createElement('option');
      opt.value = '';
      opt.textContent = placeholder || '— Sélectionner —';
      select.appendChild(opt);
      select.disabled = true;
    }

    function remplirSelect(select, results, placeholder) {
      if (!select) return;
      select.innerHTML = '';
      const opt = document.createElement('option');
      opt.value = '';
      opt.textContent = placeholder || '— Sélectionner —';
      select.appendChild(opt);

      results.forEach(function (item) {
        const option = document.createElement('option');
        option.value = item.id;
        option.textContent = item.nom;
        select.appendChild(option);
      });

      select.disabled = results.length === 0;
    }

    async function fetchJSON(url) {
      const resp = await fetch(url, {
        headers: { 'Accept': 'application/json' },
        credentials: 'same-origin',
      });
      if (!resp.ok) {
        console.warn('API error', url, resp.status);
        return { results: [] };
      }
      return resp.json();
    }

    // ---- Cascade handlers ----
    if (selProvince) {
      selProvince.addEventListener('change', async function () {
        viderSelect(selRegion, '— Sélectionner une région —');
        viderSelect(selDistrict, '— Sélectionner un district —');
        viderSelect(selCommune, '— Sélectionner une commune —');
        viderSelect(selFokontany, '— Sélectionner un fokontany —');

        const provincePk = selProvince.value;
        if (!provincePk) return;

        const data = await fetchJSON(apiBase + 'regions/?province=' + encodeURIComponent(provincePk));
        remplirSelect(selRegion, data.results, '— Sélectionner une région —');
      });
    }

    if (selRegion) {
      selRegion.addEventListener('change', async function () {
        viderSelect(selDistrict, '— Sélectionner un district —');
        viderSelect(selCommune, '— Sélectionner une commune —');
        viderSelect(selFokontany, '— Sélectionner un fokontany —');

        const regionPk = selRegion.value;
        if (!regionPk) return;

        const data = await fetchJSON(apiBase + 'districts/?region=' + encodeURIComponent(regionPk));
        remplirSelect(selDistrict, data.results, '— Sélectionner un district —');
      });
    }

    if (selDistrict) {
      selDistrict.addEventListener('change', async function () {
        viderSelect(selCommune, '— Sélectionner une commune —');
        viderSelect(selFokontany, '— Sélectionner un fokontany —');

        const districtPk = selDistrict.value;
        if (!districtPk) return;

        const data = await fetchJSON(apiBase + 'communes/?district=' + encodeURIComponent(districtPk));
        remplirSelect(selCommune, data.results, '— Sélectionner une commune —');
      });
    }

    if (selCommune) {
      selCommune.addEventListener('change', async function () {
        viderSelect(selFokontany, '— Sélectionner un fokontany —');

        const communePk = selCommune.value;
        if (!communePk) return;

        const data = await fetchJSON(apiBase + 'fokontany/?commune=' + encodeURIComponent(communePk));
        remplirSelect(selFokontany, data.results, '— Sélectionner un fokontany —');
      });
    }

    // ---- Initialisation en mode édition ----
    // Si le formulaire contient déjà des valeurs (mode édition), on peuple
    // la cascade à l'envers. On le fait en JS car les querysets vides côté
    // Python ont besoin d'être rechargés.
    async function initialiserCascadeEdition() {
      if (!selProvince || !selProvince.value) return;

      // 1) Regions de la province
      const provincePk = selProvince.value;
      const regionData = await fetchJSON(apiBase + 'regions/?province=' + encodeURIComponent(provincePk));
      const regionActuelle = selRegion ? selRegion.value : null;
      remplirSelect(selRegion, regionData.results, '— Sélectionner une région —');
      if (regionActuelle && selRegion) selRegion.value = regionActuelle;

      // 2) Districts de la région
      if (selRegion && selRegion.value) {
        const districtData = await fetchJSON(apiBase + 'districts/?region=' + encodeURIComponent(selRegion.value));
        const districtActuel = selDistrict ? selDistrict.value : null;
        remplirSelect(selDistrict, districtData.results, '— Sélectionner un district —');
        if (districtActuel && selDistrict) selDistrict.value = districtActuel;

        // 3) Communes du district
        if (selDistrict && selDistrict.value) {
          const communeData = await fetchJSON(apiBase + 'communes/?district=' + encodeURIComponent(selDistrict.value));
          const communeActuelle = selCommune ? selCommune.value : null;
          remplirSelect(selCommune, communeData.results, '— Sélectionner une commune —');
          if (communeActuelle && selCommune) selCommune.value = communeActuelle;

          // 4) Fokontany de la commune
          if (selCommune && selCommune.value) {
            const fokontanyData = await fetchJSON(apiBase + 'fokontany/?commune=' + encodeURIComponent(selCommune.value));
            const fokontanyActuel = selFokontany ? selFokontany.value : null;
            remplirSelect(selFokontany, fokontanyData.results, '— Sélectionner un fokontany —');
            if (fokontanyActuel && selFokontany) selFokontany.value = fokontanyActuel;
          }
        }
      }
    }

    // Lance l'init si on est en mode édition
    if (selProvince && selProvince.value) {
      initialiserCascadeEdition();
    } else {
      // Mode création : les selects Commune et Fokontany sont vides
      if (selCommune) selCommune.disabled = true;
      if (selFokontany) selFokontany.disabled = true;
    }

    // =========================================================
    // 2) ANTI-DOUBLON TEMPS RÉEL
    // =========================================================
    const inputNom = el('id_nom');
    const inputPrenom = el('id_prenom');
    const inputDateNaissance = el('id_date_naissance');
    const inputGenre = el('id_genre');

    const alertBox = el('doublon-alert');
    const alertTitre = el('doublon-titre');
    const alertListe = el('doublon-liste');

    let doublonTimer = null;
    const doublonUrl = form ? form.dataset.verifierDoublonUrl : '';
    const patientCourantPk = form ? form.dataset.patientCourantPk : '';

    function masquerAlerte() {
      if (alertBox) alertBox.classList.add('d-none');
    }

    function afficherAlerte(count, results) {
      if (!alertBox) return;
      if (count === 0) {
        masquerAlerte();
        return;
      }

      alertTitre.textContent =
        count + ' patient' + (count > 1 ? 's' : '') +
        ' similaire' + (count > 1 ? 's' : '') + ' trouvé' + (count > 1 ? 's' : '');

      alertListe.innerHTML = '';
      results.forEach(function (p) {
        // Ne pas signaler le patient en cours d'édition comme doublon de lui-même
        if (patientCourantPk && p.id === patientCourantPk) return;

        const a = document.createElement('a');
        a.href = p.url_detail;
        a.target = '_blank';
        a.rel = 'noopener';
        a.className = 'd-block text-decoration-none mb-1';
        a.innerHTML =
          '<strong>' + escapeHtml(p.nom_complet) + '</strong>' +
          ' <span class="badge bg-secondary ms-1">' + escapeHtml(p.numero_patient) + '</span>' +
          '<span class="ms-2 text-muted small">' +
            escapeHtml(p.date_naissance_affiche) + ' · ' +
            escapeHtml(p.genre_affiche) + ' · ' +
            p.age + ' ans' +
          '</span>';
        alertListe.appendChild(a);
      });

      alertBox.classList.remove('d-none');
    }

    function escapeHtml(str) {
      if (str == null) return '';
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
    }

    async function verifierDoublon() {
      const params = new URLSearchParams();
      if (inputNom && inputNom.value.trim()) params.set('nom', inputNom.value.trim());
      if (inputPrenom && inputPrenom.value.trim()) params.set('prenom', inputPrenom.value.trim());
      if (inputDateNaissance && inputDateNaissance.value) params.set('date_naissance', inputDateNaissance.value);
      if (inputGenre && inputGenre.value) params.set('genre', inputGenre.value);

      const data = await fetchJSON(doublonUrl + '?' + params.toString());
      if (data.error) {
        masquerAlerte();
        return;
      }
      afficherAlerte(data.count || 0, data.results || []);
    }

    function planifierVerification() {
      if (doublonTimer) clearTimeout(doublonTimer);
      doublonTimer = setTimeout(verifierDoublon, 400);   // debounce 400ms
    }

    [inputNom, inputPrenom, inputDateNaissance, inputGenre].forEach(function (input) {
      if (!input) return;
      input.addEventListener('input', planifierVerification);
      input.addEventListener('change', planifierVerification);
    });
  });
})();

