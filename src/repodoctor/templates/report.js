const query = document.querySelector('#query');
const buttons = document.querySelectorAll('button[data-level]');
const findings = [...document.querySelectorAll('.finding')];
let level = '';
function filter() {
  const term = query.value.toLowerCase().trim();
  let visible = 0;
  for (const row of findings) {
    row.hidden = (level && level !== row.dataset.severity) || !row.textContent.toLowerCase().includes(term);
    if (!row.hidden) visible++;
  }
  document.querySelector('#empty').hidden = visible > 0;
  document.querySelector('#count').textContent = visible + ' of ' + findings.length;
}
for (const button of buttons) {
  button.onclick = () => {
    level = button.dataset.level;
    for (const other of buttons) other.setAttribute('aria-pressed', String(button === other));
    filter();
  };
}
query.addEventListener('input', filter);
filter();

const theme = document.querySelector('#theme');
function setTheme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  theme.textContent = dark ? 'Light mode' : 'Dark mode';
  theme.setAttribute('aria-pressed', String(dark));
}
setTheme(window.matchMedia('(prefers-color-scheme: dark)').matches);
theme.onclick = () => setTheme(document.documentElement.dataset.theme !== 'dark');
