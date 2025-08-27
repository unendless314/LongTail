/**
 * Articles page JS: handle filters under CSP and sync export link
 */

function buildExportHref() {
  const exportBase = '/export/daily';
  const sort = document.getElementById('sort');
  const order = document.getElementById('order');
  const date = document.getElementById('date');
  const source = document.getElementById('source');

  const params = new URLSearchParams();
  // articles 篩選不含 confidence，固定 all
  params.set('confidence', 'all');

  // date -> date_filter 映射（'' 視為 all）
  const dateVal = date ? (date.value || '') : '';
  let dateFilter = 'all';
  if (dateVal === 'today') dateFilter = 'today';
  else if (dateVal === 'week') dateFilter = 'week';
  else if (dateVal === 'month') dateFilter = 'month';
  params.set('date_filter', dateFilter);

  // 來源（可選）
  const sourceVal = source ? source.value : '';
  if (sourceVal) params.set('source', sourceVal);

  return `${exportBase}?${params.toString()}`;
}

function reloadWithFilters() {
  const sort = document.getElementById('sort');
  const order = document.getElementById('order');
  const date = document.getElementById('date');
  const source = document.getElementById('source');

  const params = new URLSearchParams(window.location.search);
  params.set('page', '1');
  if (sort) params.set('sort', sort.value || 'published');
  if (order) params.set('order', order.value || 'desc');
  if (date) params.set('date', date.value || '');
  if (source) params.set('source', source.value || '');
  window.location.search = params.toString();
}

document.addEventListener('DOMContentLoaded', function () {
  // 初始化匯出連結
  const exportLink = document.getElementById('export-link');
  if (exportLink) exportLink.href = buildExportHref();

  // 綁定變更事件（替代 inline onchange 以符合 CSP）
  const sort = document.getElementById('sort');
  const order = document.getElementById('order');
  const date = document.getElementById('date');
  const source = document.getElementById('source');

  [sort, order, date, source].forEach((el) => {
    if (el) el.addEventListener('change', reloadWithFilters);
  });
});

