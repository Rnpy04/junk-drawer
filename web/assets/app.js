const panel = document.querySelector('#tool-panel');
const tabs = document.querySelector('#tool-tabs');

const tools = [
  { id: 'calendar', label: 'Persian calendar', description: 'Convert dates and find the difference between two dates.' },
  { id: 'text', label: 'Text toolkit', description: 'Clean, transform, analyze, and compare text.' },
  { id: 'data', label: 'Data lab', description: 'Convert small CSV and JSON datasets without uploading them.' },
  { id: 'image', label: 'Image studio', description: 'Resize and convert an image directly in your browser.' },
  { id: 'developer', label: 'Developer tools', description: 'Generate passwords, UUIDs, hashes, and Base64 text.' },
  { id: 'code', label: 'Code counter', description: 'Count lines in selected local source files.' },
  { id: 'clipboard', label: 'Clipboard', description: 'Copy text and, where supported, paste from your clipboard.' },
  { id: 'files', label: 'File helper', description: 'Inspect selected files and generate safe file names.' },
];

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' })[char]);
}

function result(message, type = '') {
  return `<div class="result ${type}" aria-live="polite">${message}</div>`;
}

function download(name, content, type = 'text/plain;charset=utf-8') {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

function g2j(gy, gm, gd) {
  const offsets = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
  let gy2 = gy + (gm > 2 ? 1 : 0);
  let days = 355666 + (365 * gy) + Math.floor((gy2 + 3) / 4) - Math.floor((gy2 + 99) / 100) + Math.floor((gy2 + 399) / 400) + gd + offsets[gm - 1];
  let jy = -1595 + (33 * Math.floor(days / 12053));
  days %= 12053;
  jy += 4 * Math.floor(days / 1461);
  days %= 1461;
  if (days > 365) { jy += Math.floor((days - 1) / 365); days = (days - 1) % 365; }
  const jm = days < 186 ? 1 + Math.floor(days / 31) : 7 + Math.floor((days - 186) / 30);
  const jd = 1 + (days < 186 ? days % 31 : (days - 186) % 30);
  return [jy, jm, jd];
}

function j2g(jy, jm, jd) {
  jy += 1595;
  let days = -355668 + (365 * jy) + (Math.floor(jy / 33) * 8) + Math.floor(((jy % 33) + 3) / 4) + jd + (jm < 7 ? (jm - 1) * 31 : ((jm - 7) * 30) + 186);
  let gy = 400 * Math.floor(days / 146097);
  days %= 146097;
  if (days > 36524) { gy += 100 * Math.floor(--days / 36524); days %= 36524; if (days >= 365) days++; }
  gy += 4 * Math.floor(days / 1461);
  days %= 1461;
  if (days > 365) { gy += Math.floor((days - 1) / 365); days = (days - 1) % 365; }
  let gd = days + 1;
  const leap = gy % 4 === 0 && (gy % 100 !== 0 || gy % 400 === 0);
  const months = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let gm = 0;
  while (gm < 12 && gd > months[gm]) { gd -= months[gm]; gm++; }
  return [gy, gm + 1, gd];
}

function calendarTemplate() {
  const today = new Date().toISOString().slice(0, 10);
  return `<div class="workspace-intro"><div><h3>Persian calendar</h3><p>Gregorian ↔ Jalali date conversion and date difference.</p></div><span class="privacy-note">Runs locally</span></div>
    <div class="split">
      <div><label>Gregorian date<input id="gregorian-date" type="date" value="${today}"></label><div class="actions"><button class="button" id="convert-gregorian">Convert to Jalali</button></div>${result('Choose a date to begin.', '')}<div id="calendar-result"></div></div>
      <div><label>Jalali date (YYYY/MM/DD)<input id="jalali-date" value="1405/01/01" inputmode="numeric"></label><div class="actions"><button class="button" id="convert-jalali">Convert to Gregorian</button></div><div id="jalali-result"></div></div>
    </div>
    <hr>
    <div class="form-grid"><label>Start date<input id="date-start" type="date" value="${today}"></label><label>End date<input id="date-end" type="date" value="${today}"></label></div><div class="actions"><button class="button secondary" id="date-difference">Calculate difference</button></div><div id="difference-result"></div>`;
}

function mountCalendar() {
  document.querySelector('#convert-gregorian').addEventListener('click', () => {
    const input = document.querySelector('#gregorian-date').value;
    if (!input) return;
    const [y, m, d] = input.split('-').map(Number);
    const [jy, jm, jd] = g2j(y, m, d);
    document.querySelector('#calendar-result').innerHTML = result(`<strong>${jy}/${String(jm).padStart(2, '0')}/${String(jd).padStart(2, '0')}</strong><br>Jalali date`);
  });
  document.querySelector('#convert-jalali').addEventListener('click', () => {
    const match = document.querySelector('#jalali-date').value.trim().match(/^(\d{3,4})[/-](\d{1,2})[/-](\d{1,2})$/);
    const target = document.querySelector('#jalali-result');
    if (!match) { target.innerHTML = result('Use YYYY/MM/DD.', 'error'); return; }
    const [y, m, d] = match.slice(1).map(Number);
    if (m < 1 || m > 12 || d < 1 || d > 31) { target.innerHTML = result('Enter a valid Jalali date.', 'error'); return; }
    const [gy, gm, gd] = j2g(y, m, d);
    target.innerHTML = result(`<strong>${gy}-${String(gm).padStart(2, '0')}-${String(gd).padStart(2, '0')}</strong><br>Gregorian date`);
  });
  document.querySelector('#date-difference').addEventListener('click', () => {
    const a = new Date(`${document.querySelector('#date-start').value}T00:00:00`);
    const b = new Date(`${document.querySelector('#date-end').value}T00:00:00`);
    const target = document.querySelector('#difference-result');
    if (Number.isNaN(a) || Number.isNaN(b)) { target.innerHTML = result('Choose both dates.', 'error'); return; }
    target.innerHTML = result(`<strong>${Math.abs(Math.round((b - a) / 86400000)).toLocaleString()} days</strong><br>between the selected dates`);
  });
}

function textTemplate() {
  return `<div class="workspace-intro"><div><h3>Text toolkit</h3><p>Work with text entirely in your browser.</p></div><span class="privacy-note">Runs locally</span></div>
    <div class="split"><div><label>Text<textarea id="text-input" placeholder="Paste or type text here"></textarea></label><div class="actions"><button class="button" data-text-action="stats">Analyze</button><button class="button secondary" data-text-action="clean">Clean spaces</button><button class="button secondary" data-text-action="title">Title case</button><button class="button secondary" data-text-action="dedupe">Remove duplicate lines</button></div><div id="text-result"></div></div><div><label>Compare with<textarea id="text-compare" placeholder="Optional second text for a line-by-line diff"></textarea></label><div class="actions"><button class="button secondary" id="compare-text">Compare text</button><button class="button secondary" id="download-text">Download text</button></div><div id="diff-result"></div></div></div>`;
}

function mountText() {
  const input = document.querySelector('#text-input');
  const output = document.querySelector('#text-result');
  document.querySelectorAll('[data-text-action]').forEach(button => button.addEventListener('click', () => {
    const action = button.dataset.textAction;
    const value = input.value;
    if (action === 'stats') {
      const words = (value.trim().match(/\S+/g) || []).length;
      const lines = value ? value.split(/\r?\n/).length : 0;
      const unique = new Set(value.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).size;
      output.innerHTML = `<div class="stat-grid"><div class="stat"><strong>${value.length}</strong><span>characters</span></div><div class="stat"><strong>${words}</strong><span>words</span></div><div class="stat"><strong>${lines}</strong><span>lines</span></div><div class="stat"><strong>${unique}</strong><span>unique terms</span></div></div>`;
    }
    if (action === 'clean') { input.value = value.replace(/[ \t]+/g, ' ').replace(/ *\n */g, '\n').trim(); output.innerHTML = result('Extra spaces removed.', 'success'); }
    if (action === 'title') { input.value = value.toLowerCase().replace(/\b\w/g, char => char.toUpperCase()); output.innerHTML = result('Converted to title case.', 'success'); }
    if (action === 'dedupe') { input.value = [...new Set(value.split(/\r?\n/).map(line => line.trim()).filter(Boolean))].join('\n'); output.innerHTML = result('Duplicate non-empty lines removed.', 'success'); }
  }));
  document.querySelector('#compare-text').addEventListener('click', () => {
    const first = input.value.split(/\r?\n/); const second = document.querySelector('#text-compare').value.split(/\r?\n/); const max = Math.max(first.length, second.length); let html = '';
    for (let i = 0; i < max; i++) { if (first[i] === second[i]) html += `<span class="diff-line">  ${escapeHtml(first[i] || '')}</span>`; else { if (first[i] !== undefined) html += `<span class="diff-line diff-del">− ${escapeHtml(first[i])}</span>`; if (second[i] !== undefined) html += `<span class="diff-line diff-add">+ ${escapeHtml(second[i])}</span>`; } }
    document.querySelector('#diff-result').innerHTML = result(`<pre>${html}</pre>`);
  });
  document.querySelector('#download-text').addEventListener('click', () => download('text.txt', input.value));
}

function dataTemplate() {
  return `<div class="workspace-intro"><div><h3>Data lab</h3><p>Convert and inspect small CSV and JSON datasets.</p></div><span class="privacy-note">Runs locally</span></div>
    <div class="form-grid wide-first"><label>CSV or JSON<input id="data-file" type="file" accept=".csv,.json,text/csv,application/json"></label><label>Data<textarea id="data-input" placeholder="Paste CSV or JSON here"></textarea></label></div><div class="actions"><button class="button" id="csv-to-json">CSV → JSON</button><button class="button secondary" id="json-to-csv">JSON → CSV</button><button class="button secondary" id="download-data">Download result</button></div><div id="data-result"></div>`;
}

function parseCsv(text) {
  const rows = text.trim().split(/\r?\n/).map(line => line.split(',').map(cell => cell.trim()));
  if (rows.length < 2 || !rows[0].length) throw new Error('CSV needs a header row and at least one data row.');
  return rows.slice(1).map(row => Object.fromEntries(rows[0].map((header, index) => [header, row[index] ?? ''])));
}

function csvValue(value) { const text = String(value ?? ''); return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text; }
function toCsv(data) { if (!Array.isArray(data) || !data.every(row => row && typeof row === 'object' && !Array.isArray(row))) throw new Error('JSON must be an array of objects.'); const headers = [...new Set(data.flatMap(Object.keys))]; return [headers.join(','), ...data.map(row => headers.map(key => csvValue(row[key])).join(','))].join('\n'); }

function mountData() {
  const input = document.querySelector('#data-input'); const output = document.querySelector('#data-result'); let latest = '';
  document.querySelector('#data-file').addEventListener('change', event => { const file = event.target.files[0]; if (file) { const reader = new FileReader(); reader.onload = () => { input.value = String(reader.result); output.innerHTML = result(`${escapeHtml(file.name)} loaded locally.`, 'success'); }; reader.readAsText(file); } });
  document.querySelector('#csv-to-json').addEventListener('click', () => { try { latest = JSON.stringify(parseCsv(input.value), null, 2); output.innerHTML = result(`<pre>${escapeHtml(latest)}</pre>`); } catch (error) { output.innerHTML = result(escapeHtml(error.message), 'error'); } });
  document.querySelector('#json-to-csv').addEventListener('click', () => { try { latest = toCsv(JSON.parse(input.value)); output.innerHTML = result(`<pre>${escapeHtml(latest)}</pre>`); } catch (error) { output.innerHTML = result(escapeHtml(error.message), 'error'); } });
  document.querySelector('#download-data').addEventListener('click', () => { if (!latest) { output.innerHTML = result('Convert data first.', 'error'); return; } download(latest.trim().startsWith('[') ? 'data.json' : 'data.csv', latest, latest.trim().startsWith('[') ? 'application/json;charset=utf-8' : 'text/csv;charset=utf-8'); });
}

function imageTemplate() {
  return `<div class="workspace-intro"><div><h3>Image studio</h3><p>Resize or convert an image using your browser's canvas.</p></div><span class="privacy-note">Runs locally</span></div>
    <div class="form-grid"><label>Image<input id="image-file" type="file" accept="image/*"></label><label>Format<select id="image-format"><option value="image/png">PNG</option><option value="image/jpeg">JPEG</option><option value="image/webp">WebP</option></select></label><label>Maximum width (px)<input id="image-width" type="number" min="1" placeholder="Original width"></label><label>JPEG/WebP quality<input id="image-quality" type="number" min="0.1" max="1" step="0.1" value="0.9"></label></div><div class="actions"><button class="button" id="convert-image">Convert and download</button></div><div id="image-result"></div><img id="image-preview" class="image-preview" alt="Selected image preview" hidden>`;
}

function mountImage() {
  const fileInput = document.querySelector('#image-file'); const preview = document.querySelector('#image-preview'); const output = document.querySelector('#image-result'); let file;
  fileInput.addEventListener('change', event => { file = event.target.files[0]; if (!file) return; preview.src = URL.createObjectURL(file); preview.hidden = false; output.innerHTML = result(`${escapeHtml(file.name)} ready for local conversion.`, 'success'); });
  document.querySelector('#convert-image').addEventListener('click', () => { if (!file) { output.innerHTML = result('Choose an image first.', 'error'); return; } const image = new Image(); image.onload = () => { const maxWidth = Number(document.querySelector('#image-width').value); const ratio = maxWidth && image.width > maxWidth ? maxWidth / image.width : 1; const canvas = document.createElement('canvas'); canvas.width = Math.round(image.width * ratio); canvas.height = Math.round(image.height * ratio); canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height); const format = document.querySelector('#image-format').value; canvas.toBlob(blob => { const extension = format.split('/')[1].replace('jpeg', 'jpg'); download(`converted-image.${extension}`, blob, format); output.innerHTML = result(`Converted ${image.width}×${image.height} to ${canvas.width}×${canvas.height}.`, 'success'); }, format, Number(document.querySelector('#image-quality').value)); }; image.src = URL.createObjectURL(file); });
}

function developerTemplate() {
  return `<div class="workspace-intro"><div><h3>Developer tools</h3><p>Generate safe local values and transform text.</p></div><span class="privacy-note">Runs locally</span></div>
    <div class="form-grid"><label>Password length<input id="password-length" type="number" min="8" max="128" value="18"></label><label>Text for Base64 and SHA-256<textarea id="developer-text" placeholder="Type text here"></textarea></label></div><div class="actions"><button class="button" id="generate-password">Generate password</button><button class="button secondary" id="generate-uuid">Generate UUID</button><button class="button secondary" id="base64-encode">Base64 encode</button><button class="button secondary" id="base64-decode">Base64 decode</button><button class="button secondary" id="hash-text">SHA-256 hash</button></div><div id="developer-result"></div>`;
}

function mountDeveloper() {
  const output = document.querySelector('#developer-result'); const text = () => document.querySelector('#developer-text').value;
  document.querySelector('#generate-password').addEventListener('click', () => { const length = Math.min(128, Math.max(8, Number(document.querySelector('#password-length').value) || 18)); const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%*+-_'; const bytes = new Uint32Array(length); crypto.getRandomValues(bytes); output.innerHTML = result(`<pre>${[...bytes].map(number => chars[number % chars.length]).join('')}</pre>`, 'success'); });
  document.querySelector('#generate-uuid').addEventListener('click', () => { output.innerHTML = result(`<pre>${crypto.randomUUID()}</pre>`, 'success'); });
  document.querySelector('#base64-encode').addEventListener('click', () => { try { output.innerHTML = result(`<pre>${btoa(unescape(encodeURIComponent(text())))}</pre>`); } catch { output.innerHTML = result('Could not encode this text.', 'error'); } });
  document.querySelector('#base64-decode').addEventListener('click', () => { try { output.innerHTML = result(`<pre>${escapeHtml(decodeURIComponent(escape(atob(text()))))}</pre>`); } catch { output.innerHTML = result('Enter valid Base64 text.', 'error'); } });
  document.querySelector('#hash-text').addEventListener('click', async () => { const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text())); const hash = [...new Uint8Array(bytes)].map(byte => byte.toString(16).padStart(2, '0')).join(''); output.innerHTML = result(`<pre>${hash}</pre>`); });
}

function codeTemplate() {
  return `<div class="workspace-intro"><div><h3>Code counter</h3><p>Count total, blank, comment, and code lines in local files.</p></div><span class="privacy-note">Runs locally</span></div><label>Select source files<input id="code-files" type="file" multiple accept=".py,.js,.ts,.tsx,.jsx,.html,.css,.json,.md,.txt"></label><div class="actions"><button class="button" id="count-code">Count lines</button></div><div id="code-result"></div>`;
}

function mountCode() {
  document.querySelector('#count-code').addEventListener('click', async () => { const files = [...document.querySelector('#code-files').files]; const output = document.querySelector('#code-result'); if (!files.length) { output.innerHTML = result('Select one or more files.', 'error'); return; } let totals = { lines: 0, blank: 0, comment: 0, code: 0 }; const rows = []; for (const file of files) { const lines = (await file.text()).split(/\r?\n/); const stats = { lines: lines.length, blank: 0, comment: 0, code: 0 }; lines.forEach(line => { const value = line.trim(); if (!value) stats.blank++; else if (/^(#|\/\/|\/\*|\*|<!--)/.test(value)) stats.comment++; else stats.code++; }); Object.keys(totals).forEach(key => totals[key] += stats[key]); rows.push(`<tr><td>${escapeHtml(file.name)}</td><td>${stats.lines}</td><td>${stats.code}</td></tr>`); } output.innerHTML = `<div class="stat-grid"><div class="stat"><strong>${totals.lines}</strong><span>total lines</span></div><div class="stat"><strong>${totals.code}</strong><span>code lines</span></div><div class="stat"><strong>${totals.comment}</strong><span>comment lines</span></div><div class="stat"><strong>${totals.blank}</strong><span>blank lines</span></div></div><div class="result"><table><thead><tr><th>File</th><th>Lines</th><th>Code</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>`; });
}

function clipboardTemplate() {
  return `<div class="workspace-intro"><div><h3>Clipboard</h3><p>Copy prepared text or request a paste from the browser clipboard.</p></div><span class="privacy-note">Runs locally</span></div><label>Text<textarea id="clipboard-text" placeholder="Write text to copy"></textarea></label><div class="actions"><button class="button" id="copy-clipboard">Copy text</button><button class="button secondary" id="paste-clipboard">Paste text</button></div><div id="clipboard-result"></div>`;
}

function mountClipboard() {
  const text = document.querySelector('#clipboard-text'); const output = document.querySelector('#clipboard-result');
  document.querySelector('#copy-clipboard').addEventListener('click', async () => { try { await navigator.clipboard.writeText(text.value); output.innerHTML = result('Copied to your clipboard.', 'success'); } catch { output.innerHTML = result('Clipboard access was denied by the browser.', 'error'); } });
  document.querySelector('#paste-clipboard').addEventListener('click', async () => { try { text.value = await navigator.clipboard.readText(); output.innerHTML = result('Pasted from your clipboard.', 'success'); } catch { output.innerHTML = result('Clipboard access was denied by the browser.', 'error'); } });
}

function filesTemplate() {
  return `<div class="workspace-intro"><div><h3>File helper</h3><p>Inspect selected local files and create safe file names.</p></div><span class="privacy-note">Runs locally</span></div><div class="form-grid"><label>Select files<input id="helper-files" type="file" multiple></label><label>File name<input id="safe-name" placeholder="My file: final?.txt"></label></div><div class="actions"><button class="button" id="inspect-files">Inspect files</button><button class="button secondary" id="sanitize-name">Sanitize name</button></div><div id="file-result"></div>`;
}

function mountFiles() {
  const output = document.querySelector('#file-result');
  document.querySelector('#inspect-files').addEventListener('click', () => { const files = [...document.querySelector('#helper-files').files]; if (!files.length) { output.innerHTML = result('Select one or more files.', 'error'); return; } const size = files.reduce((total, file) => total + file.size, 0); output.innerHTML = result(`<strong>${files.length} file${files.length === 1 ? '' : 's'}</strong><br>${(size / 1024).toFixed(1)} KB total<br>${files.map(file => escapeHtml(file.name)).join('<br>')}`); });
  document.querySelector('#sanitize-name').addEventListener('click', () => { const input = document.querySelector('#safe-name'); input.value = input.value.replace(/[<>:"/\\|?*\x00-\x1F]/g, '-').replace(/\s+/g, ' ').trim().replace(/[. ]+$/, ''); output.innerHTML = result(`Safe name: <strong>${escapeHtml(input.value || 'untitled')}</strong>`, 'success'); });
}

const mounts = { calendar: mountCalendar, text: mountText, data: mountData, image: mountImage, developer: mountDeveloper, code: mountCode, clipboard: mountClipboard, files: mountFiles };
const templates = { calendar: calendarTemplate, text: textTemplate, data: dataTemplate, image: imageTemplate, developer: developerTemplate, code: codeTemplate, clipboard: clipboardTemplate, files: filesTemplate };

function selectTool(id) {
  const tool = tools.find(item => item.id === id) || tools[0];
  document.querySelectorAll('.tool-tab').forEach(button => button.setAttribute('aria-selected', String(button.dataset.tool === tool.id)));
  panel.innerHTML = templates[tool.id]();
  mounts[tool.id]();
}

tools.forEach((tool, index) => {
  const button = document.createElement('button');
  button.className = 'tool-tab'; button.type = 'button'; button.dataset.tool = tool.id; button.role = 'tab'; button.setAttribute('aria-selected', String(index === 0)); button.textContent = tool.label; button.addEventListener('click', () => selectTool(tool.id)); tabs.append(button);
});
selectTool('calendar');
