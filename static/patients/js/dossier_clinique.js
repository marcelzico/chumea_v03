/* Dossier clinique patient — comportements UI
   - Tiroir mobile
   - Navigation par module (masquer/montrer + scroll)
   - Masquage auto des modules non actifs pour éviter la surcharge
*/
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    const sidebar = document.getElementById('dossierSidebar');
    const toggleBtn = document.getElementById('dossierMobileToggle');
    const navLinks = sidebar ? sidebar.querySelectorAll('.nav-link[data-module]') : [];

    // ---- Tiroir mobile ----
    if (toggleBtn && sidebar) {
      toggleBtn.addEventListener('click', function () {
        sidebar.classList.toggle('open');
      });
      // Fermer au clic en dehors
      document.addEventListener('click', function (e) {
        if (!sidebar.classList.contains('open')) return;
        if (sidebar.contains(e.target) || toggleBtn.contains(e.target)) return;
        sidebar.classList.remove('open');
      });
    }

    // ---- Navigation par module ----
    function activateModule(moduleId) {
      // Met à jour les liens actifs
      navLinks.forEach(function (link) {
        link.classList.toggle('active', link.dataset.module === moduleId);
      });

      // Affiche la section correspondante (les sections futures ont d-none)
      document.querySelectorAll('.dossier-section').forEach(function (sec) {
        if (sec.id === moduleId) {
          sec.classList.remove('d-none');
        } else if (sec.dataset.future === 'true' || sec.id === moduleId) {
          // placeholder
        }
      });

      // Scroll vers la section (comportement fluide)
      const target = document.getElementById(moduleId);
      if (target) {
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }

      // Fermer le tiroir sur mobile après sélection
      if (sidebar) sidebar.classList.remove('open');
    }

    navLinks.forEach(function (link) {
      link.addEventListener('click', function (e) {
        e.preventDefault();
        const moduleId = link.dataset.module;
        if (!moduleId) return;
        // Mise à jour de l'URL (sans recharger)
        history.replaceState(null, '', '#' + moduleId);
        activateModule(moduleId);
      });
    });

    // ---- Activation initiale depuis l'URL ----
    const initialHash = window.location.hash.replace('#', '');
    if (initialHash && document.getElementById(initialHash)) {
      activateModule(initialHash);
    }
  });
})();
