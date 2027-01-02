(function () {
  const sidebar = document.getElementById('dossierSidebar');
  const toggle = document.getElementById('dossierMobileToggle');
  const backdrop = document.getElementById('dossierSidebarBackdrop');
  if (!sidebar || !toggle) return;

  function close() {
    sidebar.classList.remove('open');
    if (backdrop) backdrop.classList.remove('show');
  }
  function open() {
    sidebar.classList.add('open');
    if (backdrop) backdrop.classList.add('show');
  }

  toggle.addEventListener('click', () => {
    if (sidebar.classList.contains('open')) close(); else open();
  });
  if (backdrop) backdrop.addEventListener('click', close);

  sidebar.querySelectorAll('[data-module]').forEach(link => {
    link.addEventListener('click', () => {
      sidebar.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
      link.classList.add('active');
      if (window.innerWidth < 992) close();
    });
  });
})();
