/* ============================================================
   Liste patients — actions groupées + sélection
   ============================================================ */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {

    // ---- Sélection ----
    const selectAll = document.getElementById('selectAllCheckbox');
    const checkboxes = document.querySelectorAll('.patient-checkbox');
    const actionBar = document.getElementById('bulkActionBar');
    const countEl = document.getElementById('bulkCount');

    const actionSelect = document.getElementById('bulkActionSelect');
    const medecinSelect = document.getElementById('bulkMedecinSelect');
    const groupeSelect = document.getElementById('bulkGroupeSelect');
    const applyBtn = document.getElementById('bulkApplyBtn');
    const cancelBtn = document.getElementById('bulkCancelBtn');

    // ---- Sélection : cases à cocher ----
    function selectionCourante() {
      const pks = [];
      document.querySelectorAll('.patient-checkbox:checked').forEach(function (cb) {
        pks.push(cb.value);
      });
      return pks;
    }

    function mettreAJourBarre() {
      const pks = selectionCourante();
      if (pks.length === 0) {
        actionBar.classList.add('d-none');
      } else {
        actionBar.classList.remove('d-none');
        countEl.textContent = pks.length;
      }
    }

    if (selectAll) {
      selectAll.addEventListener('change', function () {
        checkboxes.forEach(function (cb) {
          if (!cb.disabled) cb.checked = selectAll.checked;
        });
        mettreAJourBarre();
      });
    }

    checkboxes.forEach(function (cb) {
      cb.addEventListener('change', mettreAJourBarre);
    });

    // Désélectionner tout si l'utilisateur clique sur Annuler
    if (cancelBtn) {
      cancelBtn.addEventListener('click', function () {
        checkboxes.forEach(function (cb) { cb.checked = false; });
        if (selectAll) selectAll.checked = false;
        mettreAJourBarre();
      });
    }

    // ---- Affichage conditionnel des sous-selects selon l'action ----
    if (actionSelect) {
      actionSelect.addEventListener('change', function () {
        medecinSelect.classList.toggle('d-none', actionSelect.value !== 'assign_medecin');
        groupeSelect.classList.toggle('d-none', actionSelect.value !== 'change_groupe');
      });
    }

    // ---- Validation avant envoi ----
    if (applyBtn) {
      applyBtn.addEventListener('click', function () {
        const action = actionSelect.value;
        const pks = selectionCourante();

        if (!action) {
          alert("Veuillez choisir une action.");
          return;
        }
        if (pks.length === 0) {
          alert("Aucun patient sélectionné.");
          return;
        }

        // Validation spécifique à l'action
        if (action === 'assign_medecin' && !medecinSelect.value) {
          alert("Veuillez sélectionner un médecin référent.");
          return;
        }
        if (action === 'change_groupe' && !groupeSelect.value) {
          alert("Veuillez sélectionner un groupe sanguin.");
          return;
        }

        // Confirmation pour les actions destructives
        if (action === 'delete') {
          const ok = confirm(
            `Supprimer ${pks.length} patient(s) ?\n\n`
            + `Cette action est un soft delete (récupérable via l'admin Django).`
          );
          if (!ok) return;
        }

        // ---- Soumission ----
        // On utilise le formulaire caché autour du tableau
        document.getElementById('bulkActionInput').value = action;
        document.getElementById('bulkSelectionInput').value = pks.join(',');
        document.getElementById('bulkMedecinInput').value =
          action === 'assign_medecin' ? medecinSelect.value : '';
        document.getElementById('bulkGroupeInput').value =
          action === 'change_groupe' ? groupeSelect.value : '';

        document.getElementById('bulkForm').submit();
      });
    }
  });
})();


