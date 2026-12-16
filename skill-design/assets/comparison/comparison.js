// Open index.html directly. No requests, persistent storage or third-party scripts.
'use strict';

const $ = id => document.getElementById(id);
const styles = {
  soft: 'Мягкая', precise: 'Точная', expressive: 'Выразительная',
  focused: 'Фокусная', compact: 'Компактная'
};
const accents = {
  blue: 'Синий', green: 'Зелёный', violet: 'Фиолетовый', teal: 'Бирюзовый',
  rose: 'Розовый', red: 'Красный', graphite: 'Графитовый'
};
const categories = ['Команда', 'Сервисы', 'Продвижение'];
const original = [
  { day: 22, category: 0, name: 'Разработка', amount: 24000 },
  { day: 17, category: 2, name: 'Рекламная кампания', amount: 18000 },
  { day: 12, category: 0, name: 'Дизайн', amount: 16000 },
  { day: 8, category: 1, name: 'Облачный сервер', amount: 9000 },
  { day: 3, category: 1, name: 'Подписки', amount: 5000 }
];
const limit = 120000;
const format = new Intl.NumberFormat('ru-RU');
const money = n => format.format(n) + '\u00a0₽';
let expenses = [...original];
let style = 'soft';
let accent = 'blue';
let compare = false;
let activePanel = 0;
const dialog = document.querySelector('dialog');
const form = dialog.querySelector('form');
const remaining = () => limit - expenses.reduce((sum, item) => sum + item.amount, 0);

for (const [key, name] of Object.entries(styles)) {
  const button = document.createElement('button');
  button.textContent = name;
  button.value = key;
  button.onclick = () => {
    if ($('alternative').value === key) $('alternative').value = style;
    style = key;
    render();
  };
  $('styles').append(button);
  $('alternative').add(new Option(name, key));
}
$('alternative').value = 'precise';
for (const [key, name] of Object.entries(accents)) {
  const button = document.createElement('button');
  button.dataset.designAccent = key;
  button.title = name;
  button.setAttribute('aria-label', name);
  button.onclick = () => { accent = key; render(); };
  $('accents').append(button);
}
categories.forEach((name, i) => $('category').add(new Option(name, i)));
const narrowScreen = matchMedia('(max-width: 640px)');
function toolbar(expanded) {
  $('toolbar').hidden = narrowScreen.matches && !expanded;
  $('options').setAttribute('aria-expanded', !$('toolbar').hidden);
}
$('options').onclick = () => toolbar($('toolbar').hidden);
narrowScreen.addEventListener('change', () => toolbar(compare));
toolbar(false);
$('compare').onclick = () => {
  compare = !compare;
  if (compare) toolbar(true);
  render();
};
$('alternative').onchange = $('theme').onchange = $('width').onchange = render;
$('reset').onclick = () => {
  expenses = [...original];
  form.reset();
  render();
  $('styles').querySelector('[aria-pressed=true]').focus();
  $('status').textContent = 'Исходные данные восстановлены.';
};
$('download').onclick = () => {
  const file = new Blob([JSON.stringify({style, theme: $('theme').value, accent}, null, 2) + '\n'],
    {type: 'application/json'});
  const link = document.createElement('a');
  link.href = URL.createObjectURL(file);
  link.download = 'design.config.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};

function appearance(node, variant) {
  node.dataset.designStyle = variant;
  node.dataset.designTheme = $('theme').value;
  node.dataset.designAccent = accent;
}

const addButton = `<button class="primary add">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>Добавить расход</button>`;
const title = '<h3>Бюджет проекта</h3>';
const logTitle = '<h4>История расходов</h4>';

function chart(fraction) {
  // The text gives the exact amounts. This is a visual aid for the spent share.
  const percent = fraction < 1 ? Math.min(99.9, Math.round(1000 * fraction) / 10) : 100;
  const filled = fraction < 1 ? Math.min(79, Math.round(80 * fraction)) : 80;
  const ticks = Array.from({length: 80}, (_, i) =>
    `<path d="M100 6v24" transform="rotate(${i * 4.5} 100 100)"
      stroke="${i < filled ? 'var(--design-accent)' : 'var(--design-border)'}"/>`
  ).join('');
  return `<div class="chart" aria-hidden="true">
    <svg viewBox="0 0 200 200" stroke-width="3.6" stroke-linecap="round">${ticks}</svg>
    <div><strong>${format.format(percent)}%</strong>потрачено</div>
  </div>`;
}

function table(items, grouped = false) {
  const entry = document.createElement('span');
  entry.className = 'entry';
  function label(name) {
    entry.textContent = name;
    return entry.outerHTML;
  }
  const rows = items.map(item => `<tr>
    <td>${label(item.name)}
      ${grouped ? '' : `<small>${categories[item.category]}</small>`}</td>
    <td>${item.day} ноя</td><td>${money(item.amount)}</td>
  </tr>`).join('');
  return `<table><thead class="sr"><tr><th>Расход</th><th>Дата</th><th>Сумма</th></tr></thead>
    <tbody>${rows}</tbody></table>`;
}

function groups() {
  return categories.map((name, i) => {
    const items = expenses.filter(item => item.category === i);
    const total = items.reduce((sum, item) => sum + item.amount, 0);
    return `<section class="category"><h4>${name}<span>${money(total)}</span></h4>
      ${table(items, true)}</section>`;
  }).join('');
}

function composition(variant) {
  const balance = remaining(), spent = limit - balance;
  const summary = `<dl><div><dt>Потрачено</dt><dd>${money(spent)}</dd></div>
    <div><dt>Лимит</dt><dd>${money(limit)}</dd></div></dl>`;
  const balanceText = `<div class="balance">Осталось<strong>${money(balance)}</strong></div>`;
  const progress = `<div class="progress" aria-hidden="true"><i style="width:${100 * spent / limit}%"></i></div>`;
  const last = expenses.length > original.length ?
    `<p class="result">Добавлен расход на ${money(expenses[0].amount)}</p>` : '';
  const action = balance > 0 ? addButton : '<p class="result">Лимит исчерпан</p>';
  switch (variant) {
    case 'soft':
      return `${title}<div class="split">
        <div class="card overview">${balanceText}${chart(spent / limit)}${summary}${action}${last}</div>
        <div class="card groups">${groups()}</div>
      </div>`;
    case 'precise':
      return `<div class="row">${title}${action}</div>${last}
        <div class="ledger">${balanceText}${summary}</div>
        <div class="card log">${logTitle}${table(expenses)}</div>`;
    case 'expressive':
      return `<div class="poster"><div><h3>Осталось<br>${money(balance)}</h3>
        <p>Потрачено ${money(spent)} из ${money(limit)}</p>${action}${last}</div>
        ${chart(spent / limit)}</div>${logTitle}${table(expenses)}`;
    case 'focused':
      return `<div class="card focus">${title}${balanceText}${action}${last}${summary}</div>
        ${logTitle}${table(expenses)}`;
    case 'compact':
      return `<div class="card mini">${title}${balanceText}${progress}${summary}${action}${last}
        <details><summary>История расходов (${expenses.length})</summary>${table(expenses)}</details></div>`;
  }
}

function render() {
  for (const b of $('styles').children) b.setAttribute('aria-pressed', b.value === style);
  for (const b of $('accents').children) b.setAttribute('aria-pressed', b.dataset.designAccent === accent);
  $('other').hidden = !compare;
  $('compare').setAttribute('aria-pressed', compare);
  for (const option of $('alternative').options) option.disabled = option.value === style;
  $('reset').hidden = expenses.length === original.length;
  const container = $('previews');
  const expanded = !!container.querySelector('details[open]');
  container.classList.toggle('pair', compare);
  container.replaceChildren();
  const variants = compare ? [style, $('alternative').value] : [style];
  variants.forEach((variant, i) => {
    const panel = document.createElement('section');
    panel.className = 'preview';
    panel.style.maxWidth = $('width').value === 'auto' ? 'none' : $('width').value;
    appearance(panel, variant);
    panel.innerHTML = `<div class="project">
      <h2 tabindex="-1">
        <svg viewBox="0 0 36 36" aria-hidden="true"><circle cx="18" cy="18" r="15"/>
          <ellipse cx="18" cy="18" rx="8" ry="15" transform="rotate(40 18 18)"/>
          <ellipse cx="18" cy="18" rx="15" ry="7" transform="rotate(40 18 18)"/>
        </svg>
        Сфера <span>Ноябрь 2026</span>
      </h2>
      <span class="tag">${styles[variant]}</span></div>
      <div class="budget">${composition(variant)}</div>`;
    if (expanded && panel.querySelector('details')) panel.querySelector('details').open = true;
    const add = panel.querySelector('.add');
    if (add) add.onclick = () => {
      activePanel = i;
      appearance(dialog, variant);
      $('available').textContent = `Доступно ${money(remaining())}. Заполните все поля.`;
      clearError($('amount'));
      clearError($('description'));
      dialog.showModal();
    };
    container.append(panel);
  });
}

function clearError(input) {
  input.removeAttribute('aria-invalid');
  $(input.id + '-error').textContent = '';
}
function setError(input, message) {
  input.setAttribute('aria-invalid', 'true');
  $(input.id + '-error').textContent = message;
}
for (const input of form.querySelectorAll('input')) input.oninput = () => clearError(input);
$('cancel').onclick = () => dialog.close();
form.onsubmit = event => {
  event.preventDefault();
  const name = $('description').value.trim();
  const raw = $('amount').value.trim().replace(/\s/g, '');
  const amount = Number(raw);
  if (!name) setError($('description'), 'Укажите название расхода.');
  if (!/^\d+$/.test(raw) || amount < 1 || amount > remaining()) {
    setError($('amount'), `Введите целую сумму от 1 до ${money(remaining())}.`);
  }
  const invalid = form.querySelector('[aria-invalid=true]');
  if (invalid) {
    invalid.focus();
    return;
  }
  expenses.unshift({day: 24, category: Number($('category').value), name, amount});
  form.reset();
  dialog.close();
  render();
  const panel = $('previews').children[activePanel];
  (panel.querySelector('.add') || panel.querySelector('h2')).focus();
  $('status').textContent = `Добавлен расход ${money(amount)}. Осталось ${money(remaining())}.`;
};
render();
