/* ============================================================
   Dashboard administrateur — graphiques Chart.js
   ============================================================ */
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    if (typeof Chart === 'undefined') {
      console.warn('Chart.js non chargé');
      return;
    }

    const COULEURS = {
      primaire: '#0d6efd',
      succes: '#198754',
      info: '#0dcaf0',
      warning: '#ffc107',
      danger: '#dc3545',
      gris: '#6c757d',
      palette: [
        '#0d6efd', '#6610f2', '#6f42c1', '#d63384',
        '#dc3545', '#fd7e14', '#ffc107', '#198754',
        '#20c997', '#0dcaf0',
      ],
    };

    function lireJSON(id) {
      const el = document.getElementById(id);
      if (!el) return null;
      try {
        return JSON.parse(el.textContent);
      } catch (e) {
        console.warn('JSON invalide pour', id, e);
        return null;
      }
    }

    // ---- Graphique 1 : patients par mois (bar) ----
    const dataMois = lireJSON('data-patients-par-mois');
    if (dataMois && dataMois.length > 0) {
      new Chart(document.getElementById('chartPatientsParMois'), {
        type: 'bar',
        data: {
          labels: dataMois.map(d => d.label),
          datasets: [{
            label: 'Patients créés',
            data: dataMois.map(d => d.total),
            backgroundColor: COULEURS.primaire,
            borderRadius: 4,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
          },
          scales: {
            y: {
              beginAtZero: true,
              ticks: { precision: 0 },
            },
          },
        },
      });
    }

    // ---- Graphique 2 : répartition par genre (doughnut) ----
    const dataGenre = lireJSON('data-repartition-genre');
    if (dataGenre) {
      new Chart(document.getElementById('chartRepartitionGenre'), {
        type: 'doughnut',
        data: {
          labels: dataGenre.map(d => d.label),
          datasets: [{
            data: dataGenre.map(d => d.total),
            backgroundColor: [COULEURS.primaire, '#d63384', COULEURS.gris],
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: 'bottom' },
          },
        },
      });
    }

    // ---- Graphique 3 : tranches d'âge (bar) ----
    const dataTranches = lireJSON('data-tranches-age');
    if (dataTranches) {
      new Chart(document.getElementById('chartTranchesAge'), {
        type: 'bar',
        data: {
          labels: dataTranches.map(d => d.label),
          datasets: [{
            label: "Nombre de patients",
            data: dataTranches.map(d => d.total),
            backgroundColor: COULEURS.succes,
            borderRadius: 4,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0 } },
          },
        },
      });
    }

    // ---- Graphique 4 : top communes (bar horizontal) ----
    const dataCommunes = lireJSON('data-top-communes');
    if (dataCommunes && dataCommunes.length > 0) {
      new Chart(document.getElementById('chartTopCommunes'), {
        type: 'bar',
        data: {
          labels: dataCommunes.map(d => d.commune),
          datasets: [{
            label: 'Patients',
            data: dataCommunes.map(d => d.total),
            backgroundColor: COULEURS.info,
            borderRadius: 4,
          }],
        },
        options: {
          indexAxis: 'y',
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            x: { beginAtZero: true, ticks: { precision: 0 } },
          },
        },
      });
    }

    // ---- Graphique 5 : groupes sanguins (doughnut) ----
    const dataGroupes = lireJSON('data-groupes-sanguins');
    if (dataGroupes) {
      new Chart(document.getElementById('chartGroupesSanguins'), {
        type: 'doughnut',
        data: {
          labels: dataGroupes.map(d => d.groupe),
          datasets: [{
            data: dataGroupes.map(d => d.total),
            backgroundColor: COULEURS.palette,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: 'right' },
          },
        },
      });
    }
  });
})();

