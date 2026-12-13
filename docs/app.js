document.querySelectorAll('.code-window').forEach((frame) => {
  const code = frame.querySelector('pre code');
  const toolbar = document.createElement('div');
  toolbar.className = 'code-toolbar';
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'copy';
  const label = frame.classList.contains('prompt') ? 'Copiar prompt'
    : frame.classList.contains('editor') ? 'Copiar código' : 'Copiar texto';
  button.textContent = label;
  button.setAttribute('aria-label', `${label}: ${frame.querySelector('.window-title').textContent}`);
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      document.getElementById('copy-status').textContent = 'Texto copiado.';
      button.textContent = 'Copiado';
      setTimeout(() => { button.textContent = label; }, 1800);
    } catch {
      document.getElementById('copy-status').textContent = 'Selecione o texto e copie manualmente.';
    }
  });
  toolbar.appendChild(button);
  frame.appendChild(toolbar);
});

// Sem JavaScript, os painéis continuam visíveis como seções comuns.
const groups = [];
document.querySelectorAll('[data-tabs]').forEach((group) => {
  const panels = [...group.querySelectorAll(':scope > [data-label]')];
  const list = document.createElement('div');
  list.setAttribute('role', 'tablist');
  list.setAttribute('aria-label', group.dataset.tabs);
  group.prepend(list);

  function select(index) {
    panels.forEach((panel, i) => {
      panel.hidden = i !== index;
      tabs[i].tabIndex = i === index ? 0 : -1;
      tabs[i].setAttribute('aria-selected', String(i === index));
    });
  }

  function choose(index) {
    select(index);
    for (const child of groups) {
      if (panels[index].contains(child.group)) child.select(0);
    }
    const hash = '#' + panels[index].id;
    if (location.hash !== hash) history.pushState(null, '', hash);
    tabs[index].focus({preventScroll: true});
  }

  const tabs = panels.map((panel, i) => {
    const tab = document.createElement('button');
    tab.type = 'button';
    tab.id = 'tab-' + panel.id;
    tab.textContent = panel.dataset.label;
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panel.id);
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    panel.tabIndex = 0;
    tab.addEventListener('click', () => choose(i));
    tab.addEventListener('keydown', (event) => {
      const n = panels.length;
      const next = {ArrowLeft: (i + n - 1) % n, ArrowRight: (i + 1) % n,
        Home: 0, End: n - 1}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      choose(next);
    });
    list.append(tab);
    return tab;
  });
  select(0);
  groups.push({group, panels, select});
});

function showLinkedPanel() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target || !target.closest('#web')) return;
  for (const {group, panels, select} of groups) {
    const index = panels.findIndex(panel => panel.contains(target));
    if (index >= 0) select(index);
    else if (target.contains(group)) select(0);
  }
  document.getElementById('web').scrollIntoView({behavior: 'instant'});
  if (target.matches('[role="tabpanel"]')) target.focus({preventScroll: true});
}
window.addEventListener('hashchange', showLinkedPanel);
showLinkedPanel();
