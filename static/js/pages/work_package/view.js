/* ═══════════════════════════════════════════════════════════════
   اسکریپت استخراج‌شده از templates/work_package/view.html
   رفتار عیناً حفظ شده است — فقط از قالب جدا شد.
   ═══════════════════════════════════════════════════════════════ */

const PAGE_DATA = (() => {
  const el = document.getElementById('page-data');
  return el ? JSON.parse(el.textContent) : {};
})();

const PACKAGE_ID = PAGE_DATA.packageId;

function postJSON(url, body) {
return fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body || {}),
}).then(r => r.json());
}

function escapeHtml(s) {
if (!s) return '';
return String(s).replace(/[&<>"']/g, c => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
}[c]));
}

// ★ تبدیل ارقام لاتین به فارسی برای نمایش عددی
function toFa(value) {
if (value === null || value === undefined || value === '') return '—';
return String(value).replace(/[0-9]/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
}

// ═══════════════════════════════════════════════════════════
// ★ انتخاب‌گر گیرندگان با جستجو
// ═══════════════════════════════════════════════════════════
const selectedAssignees = [];

document.addEventListener('DOMContentLoaded', () => {
const input = document.getElementById('assignee_search');
const results = document.getElementById('assignee_results');
if (!input || !results) return;

let timer = null;

input.addEventListener('input', function() {
    const q = this.value.trim();
    clearTimeout(timer);
    if (q.length < 2) {
        results.style.display = 'none';
        return;
    }
    timer = setTimeout(async () => {
        try {
            const res = await fetch('/work-package/search-users', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({q: q}),
            });
            const data = await res.json();
            renderAssigneeResults(data.users || []);
        } catch (e) { console.error(e); }
    }, 250);
});

document.addEventListener('click', (e) => {
    if (!e.target.closest('#assignee_search') && !e.target.closest('#assignee_results')) {
        results.style.display = 'none';
    }
});
});

function renderAssigneeResults(users) {
const results = document.getElementById('assignee_results');
if (!users.length) {
    results.innerHTML = '<div class="p-3 text-muted small">نتیجه‌ای یافت نشد.</div>';
    results.style.display = 'block';
    return;
}

let html = '';
for (const u of users) {
    if (selectedAssignees.find(s => s.id === u.id)) continue;
    const roleLabel = {
        'admin': 'مدیر نرم‌افزار',
        'manager': 'مدیر',
        'supervisor': 'سرپرست',
        'expert': 'کارشناس',
        'doc_controller': 'کنترل مستندات'
    }[u.role] || u.role;

    html += `<button type="button" class="user-picker-item"
                   onclick='addAssignee(${JSON.stringify(u).replace(/'/g, "&apos;")})'>
        <div>
            <strong>${escapeHtml(u.full_name)}</strong>
            <small class="text-muted ms-2">${escapeHtml(u.username || '')}</small>
        </div>
        <span class="badge bg-secondary">${roleLabel}</span>
    </button>`;
}
if (!html) {
    html = '<div class="p-3 text-muted small">همه انتخاب شده‌اند.</div>';
}
results.innerHTML = html;
results.style.display = 'block';
}

function addAssignee(user) {
if (selectedAssignees.find(s => s.id === user.id)) return;
selectedAssignees.push(user);
document.getElementById('assignee_search').value = '';
document.getElementById('assignee_results').style.display = 'none';
renderSelectedAssignees();
updatePrimaryOptions();
}

function removeAssignee(userId) {
const idx = selectedAssignees.findIndex(s => s.id === userId);
if (idx >= 0) {
    selectedAssignees.splice(idx, 1);
    renderSelectedAssignees();
    updatePrimaryOptions();
}
}

function renderSelectedAssignees() {
const container = document.getElementById('assignee-chips');
if (!container) return;

if (selectedAssignees.length === 0) {
    container.innerHTML = '<span class="text-muted small">هنوز کسی انتخاب نشده...</span>';
    return;
}

let html = '';
for (const s of selectedAssignees) {
    html += `<span class="user-chip">
        ${escapeHtml(s.full_name)}
        <i class="fa-solid fa-times chip-remove" onclick="removeAssignee(${s.id})"></i>
    </span>`;
}
container.innerHTML = html;
}

function updatePrimaryOptions() {
const select = document.getElementById('route_primary');
if (!select) return;
select.innerHTML = '<option value="">— اولین گیرنده —</option>';
for (const s of selectedAssignees) {
    select.innerHTML += `<option value="${s.id}">${escapeHtml(s.full_name)}</option>`;
}
}

// ═══ ارسال ارجاع ═══
async function submitRoute() {
if (selectedAssignees.length === 0) {
    document.getElementById('route-result').innerHTML =
        '<span class="text-danger small">حداقل یک گیرنده انتخاب کنید</span>';
    return;
}

const toIds = selectedAssignees.map(s => s.id);
const role = document.getElementById('route_role').value;
const dueDays = parseInt(document.getElementById('route_due_days').value || '3');
const priority = document.getElementById('route_priority').value;
const instruction = document.getElementById('route_instruction').value.trim() || null;
const primaryId = document.getElementById('route_primary').value;

try {
    const data = await postJSON(`/work-package/${PACKAGE_ID}/route`, {
        to_user_ids: toIds,
        role: role,
        instruction: instruction,
        due_days: dueDays,
        priority: priority,
        primary_user_id: primaryId ? parseInt(primaryId) : null,
    });
    if (!data.ok) throw new Error(data.message || data.error || 'خطا');
    document.getElementById('route-result').innerHTML =
        '<span class="text-success small">✅ ارجاع با موفقیت ثبت شد</span>';
    setTimeout(() => location.reload(), 800);
} catch (e) {
    document.getElementById('route-result').innerHTML =
        `<span class="text-danger small">${e.message}</span>`;
}
}

function openRouteTab() {
const tab = document.querySelector('[data-bs-target="#tab-assignments"]');
if (tab) new bootstrap.Tab(tab).show();
}

// ═══ اقدامات روی ارجاع ═══
async function doAction(aid, action) {
try {
    const data = await postJSON(`/work-package/assignments/${aid}/${action}`, {});
    if (!data.ok) throw new Error(data.message || data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══ انتخاب‌گر سرپرستان (مودال بازگشت) ═══
const selectedSupervisors = [];

document.addEventListener('DOMContentLoaded', () => {
const input = document.getElementById('supervisor_search');
const results = document.getElementById('supervisor_results');
if (!input || !results) return;

let timer = null;

input.addEventListener('input', function() {
    const q = this.value.trim();
    clearTimeout(timer);
    if (q.length < 2) {
        results.style.display = 'none';
        return;
    }
    timer = setTimeout(async () => {
        try {
            const res = await fetch('/work-package/search-users', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({q: q}),
            });
            const data = await res.json();
            renderSupervisorResults(data.users || []);
        } catch (e) { console.error(e); }
    }, 250);
});

document.addEventListener('click', (e) => {
    if (!e.target.closest('#supervisor_search') && !e.target.closest('#supervisor_results')) {
        results.style.display = 'none';
    }
});
});

function renderSupervisorResults(users) {
const results = document.getElementById('supervisor_results');
if (!users.length) {
    results.innerHTML = '<div class="p-3 text-muted small">نتیجه‌ای یافت نشد.</div>';
    results.style.display = 'block';
    return;
}
let html = '';
for (const u of users) {
    if (selectedSupervisors.find(s => s.id === u.id)) continue;
    const roleLabel = {
        'admin': 'مدیر',
        'manager': 'مدیر',
        'supervisor': 'سرپرست',
        'expert': 'کارشناس',
        'doc_controller': 'کنترل مستندات'
    }[u.role] || u.role;
    html += `<button type="button" class="user-picker-item"
                   onclick='addSupervisor(${JSON.stringify(u).replace(/'/g, "&apos;")})'>
        <div>
            <strong>${escapeHtml(u.full_name)}</strong>
            <small class="text-muted ms-2">${escapeHtml(u.username || '')}</small>
        </div>
        <span class="badge bg-secondary">${roleLabel}</span>
    </button>`;
}
if (!html) {
    html = '<div class="p-3 text-muted small">همه انتخاب شده‌اند.</div>';
}
results.innerHTML = html;
results.style.display = 'block';
}

function addSupervisor(user) {
if (selectedSupervisors.find(s => s.id === user.id)) return;
selectedSupervisors.push(user);
document.getElementById('supervisor_search').value = '';
document.getElementById('supervisor_results').style.display = 'none';
renderSelectedSupervisors();
}

function removeSupervisor(userId) {
const idx = selectedSupervisors.findIndex(s => s.id === userId);
if (idx >= 0) {
    selectedSupervisors.splice(idx, 1);
    renderSelectedSupervisors();
}
}

function renderSelectedSupervisors() {
const container = document.getElementById('selected_supervisors');
if (!container) return;
if (selectedSupervisors.length === 0) {
    container.innerHTML = '<span class="text-muted small">هنوز کسی انتخاب نشده.</span>';
    return;
}
let html = '';
for (const s of selectedSupervisors) {
    html += `<span class="user-chip">
        ${escapeHtml(s.full_name)}
        <i class="fa-solid fa-times chip-remove" onclick="removeSupervisor(${s.id})"></i>
    </span>`;
}
container.innerHTML = html;
}

// ═══ ارسال به مدیریت ═══
async function sendToManagement() {
if (!confirm('سند به دفتر مدیریت ارسال شود؟')) return;
const today = new Date();
const dateStr = today.getFullYear() + '/' +
                String(today.getMonth()+1).padStart(2,'0') + '/' +
                String(today.getDate()).padStart(2,'0');
try {
    const data = await postJSON(`/work-package/${PACKAGE_ID}/change-stage`, {
        stage: 'sent_to_management',
        extra_fields: { date_sent_to_management: dateStr }
    });
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══ بازگشت از مدیریت ═══
function openReturnFromManagement() {
document.getElementById('ret_group_id').value = String(PAGE_DATA.groupId || 0);
document.getElementById('ret_priority').value = PAGE_DATA.priority || 'normal';
document.getElementById('ret_confidentiality').value = PAGE_DATA.confidentiality || 'internal';
if (document.getElementById('ret_group_id').value !== "0") {
    onGroupChange();
}
new bootstrap.Modal(document.getElementById('returnModal')).show();
}

async function onGroupChange() {
const groupId = document.getElementById('ret_group_id').value;
const subSelect = document.getElementById('ret_subgroup_id');
subSelect.innerHTML = '<option value="0">در حال بارگذاری...</option>';
if (groupId === "0") {
    subSelect.innerHTML = '<option value="0">— بدون زیرگروه —</option>';
    onSubgroupChange();
    return;
}
try {
    const res = await fetch(`/documents/api/groups/${groupId}/subgroups`);
    const data = await res.json();
    subSelect.innerHTML = '<option value="0">— بدون زیرگروه —</option>';
    (data.subgroups || []).forEach(sg => {
        subSelect.innerHTML += `<option value="${sg.id}">${sg.title}</option>`;
    });
    onSubgroupChange();
} catch (e) {
    subSelect.innerHTML = '<option value="0">خطا</option>';
}
}

function onSubgroupChange() {
const groupId = document.getElementById('ret_group_id').value;
const subgroupId = document.getElementById('ret_subgroup_id').value;
const slaText = document.getElementById('sla_text');
slaText.textContent = 'در حال محاسبه...';

fetch('/work-package/preview-sla', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        group_id: groupId !== "0" ? parseInt(groupId) : null,
        subgroup_id: subgroupId !== "0" ? parseInt(subgroupId) : null,
    }),
})
.then(r => r.json())
.then(data => {
    if (data.ok) {
        const sourceLabel = {
            'subgroup': 'زیرگروه', 'group': 'گروه', 'default': 'پیش‌فرض'
        }[data.sla_source] || data.sla_source;
        slaText.innerHTML = `
            <strong>${data.sla_days}</strong> روز کاری
            (منبع: ${sourceLabel})
            — سررسید: <strong>${data.response_due_date_jalali}</strong>
        `;
    } else {
        slaText.textContent = 'خطا در محاسبه';
    }
})
.catch(() => { slaText.textContent = 'خطا در محاسبه'; });
}

async function submitReturnFromManagement() {
const date = document.getElementById('ret_date').value.trim();
const instruction = document.getElementById('ret_instruction').value.trim();
const action = document.querySelector('input[name="mgmt_action"]:checked').value;

if (!date) { alert('تاریخ بازگشت الزامی است'); return; }
if (!instruction) { alert('دستور مدیریت الزامی است'); return; }

const letterDate = document.getElementById('ret_letter_date').value.trim();
const groupId = document.getElementById('ret_group_id').value;
const subgroupId = document.getElementById('ret_subgroup_id').value;
const priority = document.getElementById('ret_priority').value;
const confidentiality = document.getElementById('ret_confidentiality').value;
const supervisors = selectedSupervisors.map(s => s.id);

if (action === 'route_to_supervisor' && supervisors.length === 0) {
    alert('برای ارجاع به سرپرست، حداقل یک سرپرست انتخاب کنید');
    return;
}

try {
    const data = await postJSON(`/work-package/${PACKAGE_ID}/return-from-management`, {
        date_returned_from_management: date,
        management_date_on_letter: letterDate || null,
        management_instruction: instruction,
        management_action: action,
        group_id: groupId !== "0" ? parseInt(groupId) : null,
        subgroup_id: subgroupId !== "0" ? parseInt(subgroupId) : null,
        priority: priority,
        confidentiality: confidentiality,
        supervisor_ids: supervisors,
    });
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══ نواقص ═══
document.getElementById('deficiency-form')?.addEventListener('submit', async (ev) => {
ev.preventDefault();
const form = ev.target;
try {
    const data = await postJSON(`/work-package/${PACKAGE_ID}/deficiencies`, {
        mode: form.querySelector('[name="mode"]').value,
        reference_no: form.querySelector('[name="reference_no"]').value || null,
        request_date: form.querySelector('[name="request_date"]').value || null,
        due_date: form.querySelector('[name="due_date"]').value || null,
        items: form.querySelector('[name="items"]').value || '',
    });
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) {
    document.getElementById('deficiency-result').innerHTML =
        `<div class="alert alert-danger">${e.message}</div>`;
}
});

async function toggleDeficiencyItem(itemId, received) {
try {
    const data = await postJSON(`/work-package/deficiency/items/${itemId}/toggle`, {received});
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══ آپلود ═══
document.getElementById('upload-form')?.addEventListener('submit', async (ev) => {
ev.preventDefault();
const fileInput = document.getElementById('file-input');
if (!fileInput.files[0]) return;
const fd = new FormData();
fd.append('file', fileInput.files[0]);
fd.append('kind', document.getElementById('kind-input').value);

const progress = document.getElementById('progress');
progress.style.display = 'block';
progress.value = 0;

try {
    const res = await fetch(`/work-package/${PACKAGE_ID}/attachments/upload`, {
        method: 'POST', body: fd,
    });
    progress.style.display = 'none';
    const data = await res.json();
    if (!res.ok || !data.ok) {
        document.getElementById('upload-result').innerHTML =
            `<div class="alert alert-danger">${data.message || data.error || 'خطا'}</div>`;
        return;
    }
    location.reload();
} catch (e) {
    progress.style.display = 'none';
    document.getElementById('upload-result').innerHTML =
        `<div class="alert alert-danger">${e.message}</div>`;
}
});

async function delAttachment(id) {
if (!confirm('حذف شود؟')) return;
try {
    const data = await postJSON(`/work-package/attachments/${id}/delete`, {});
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══ پیش‌نمایش ═══
function openPreview(id, mime, name) {
const modalEl = document.getElementById('previewModal');
document.getElementById('previewModalTitle').textContent = 'پیش‌نمایش: ' + name;
const body = document.getElementById('previewModalBody');
const url = `/work-package/attachments/${id}/preview`;
let content = '';
if (mime.startsWith('image/')) {
    content = `<img src="${url}" style="max-width:100%;max-height:75vh;border-radius:8px;">`;
} else if (mime === 'application/pdf') {
    content = `<div class="text-center py-5">
        <i class="fa-solid fa-file-pdf text-danger" style="font-size:5rem;"></i>
        <h4 class="mt-3">فایل PDF آماده مشاهده است</h4>
        <a href="${url}" target="_blank" class="btn btn-primary btn-lg mt-3">
            <i class="fa-solid fa-up-right-from-square"></i> باز کردن در تب جدید
        </a></div>`;
} else if (mime.startsWith('video/')) {
    content = `<video controls src="${url}" style="max-width:100%;max-height:75vh;"></video>`;
} else if (mime.startsWith('audio/')) {
    content = `<audio controls src="${url}" style="width:100%;"></audio>`;
} else if (mime.startsWith('text/')) {
    content = `<iframe src="${url}" style="width:100%;height:75vh;border:none;"></iframe>`;
} else {
    content = `<div class="text-center py-5">
        <i class="fa-solid fa-file text-secondary" style="font-size:5rem;"></i>
        <h4 class="mt-3">پیش‌نمایش امکان‌پذیر نیست</h4>
        <a href="/work-package/attachments/${id}/download" class="btn btn-success btn-lg mt-3">
            <i class="fa-solid fa-download"></i> دانلود
        </a></div>`;
}
body.innerHTML = content;
new bootstrap.Modal(modalEl).show();
}

// ═══ مدیریت WPها ═══
let currentWps = [];

function openWpEditor() {
fetch(`/work-package/${PACKAGE_ID}/wps.json`)
    .then(r => r.json())
    .then(data => {
        currentWps = (data.wps || []).map(w => w.work_package_code);
        renderCurrentWps();
        new bootstrap.Modal(document.getElementById('wpEditorModal')).show();
    });
}

function renderCurrentWps() {
const container = document.getElementById('current_wps_list');
if (currentWps.length === 0) {
    container.innerHTML = '<span class="text-muted small">هیچ WP متصلی وجود ندارد.</span>';
    return;
}
container.innerHTML = currentWps.map(wp => `
    <span class="user-chip">
        ${wp}
        <i class="fa-solid fa-times chip-remove" onclick="removeWpFromList('${wp}')"></i>
    </span>
`).join('');
}

function removeWpFromList(wp) {
currentWps = currentWps.filter(w => w !== wp);
renderCurrentWps();
}

async function searchWpsToAdd() {
const query = document.getElementById('wp_search_input').value.trim();
if (query.length < 2) return;
try {
    const res = await fetch('/work-package/search', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({q: query}),
    });
    const data = await res.json();
    const container = document.getElementById('wp_search_results');
    if (!data.results || data.results.length === 0) {
        container.innerHTML = '<div class="alert alert-info small">نتیجه‌ای یافت نشد.</div>';
        return;
    }
    const uniqueWps = {};
    for (const r of data.results) {
        if (!uniqueWps[r.work_package_code]) {
            uniqueWps[r.work_package_code] = {
                work_package_code: r.work_package_code,
                sample_subject: r.subject,
                sample_dfc: r.dfc_code,
            };
        }
    }
    let html = '';
    for (const wp in uniqueWps) {
        const info = uniqueWps[wp];
        const isAlready = currentWps.includes(wp);
        html += `<div class="d-flex justify-content-between align-items-center border rounded p-2 mb-1 ${isAlready ? 'bg-light' : ''}">
            <div>
                <strong style="font-family: monospace;">${wp}</strong>
                <div class="small">${escapeHtml(info.sample_subject || '-')}</div>
            </div>
            ${isAlready
                ? '<span class="badge bg-success">قبلاً متصل</span>'
                : `<button class="btn btn-sm btn-outline-primary" onclick="addWpToList('${wp}')">
                    <i class="fa-solid fa-plus"></i> افزودن
                   </button>`}
        </div>`;
    }
    container.innerHTML = html;
} catch (e) { console.error(e); }
}

function addWpToList(wp) {
if (!currentWps.includes(wp)) {
    currentWps.push(wp);
    renderCurrentWps();
}
document.getElementById('wp_search_input').value = '';
document.getElementById('wp_search_results').innerHTML = '';
}

async function saveWpLinks() {
try {
    const data = await postJSON(`/work-package/${PACKAGE_ID}/link-wps`, {
        wp_codes: currentWps,
        primary_wp: currentWps[0] || null,
    });
    if (!data.ok) throw new Error(data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

// ═══════════════════════════════════════════════════════════
// ★ چرخه‌ی عمر سند: بستن / بایگانی / بازگشایی
// ═══════════════════════════════════════════════════════════
function _openModal(id) {
    const el = document.getElementById(id);
    if (el) new bootstrap.Modal(el).show();
}

function openCloseModal() { _openModal('closeModal'); }
function openArchiveModal() { _openModal('archiveModal'); }
function openReopenModal() { _openModal('reopenModal'); }

function _fieldVal(id) {
    const el = document.getElementById(id);
    return el ? el.value.trim() : '';
}

async function submitClose() {
    if (!_fieldVal('close_final_response')) {
        alert('متن پاسخ نهایی را وارد کنید');
        return;
    }
    try {
        const data = await postJSON(`/work-package/${PACKAGE_ID}/close`, {
            final_response: _fieldVal('close_final_response'),
            final_result: _fieldVal('close_final_result') || null,
            final_result_notes: _fieldVal('close_final_result_notes') || null,
            response_letter_number: _fieldVal('close_response_letter_number') || null,
            response_letter_date: _fieldVal('close_response_letter_date') || null,
            date_sent_response: _fieldVal('close_date_sent_response') || null,
        });
        if (!data.ok) throw new Error(data.error || 'خطا در بستن سند');
        location.reload();
    } catch (e) { alert('خطا: ' + e.message); }
}

async function submitArchive() {
    try {
        const data = await postJSON(`/work-package/${PACKAGE_ID}/archive`, {
            reason: _fieldVal('archive_reason') || null,
        });
        if (!data.ok) throw new Error(data.error || 'خطا در بایگانی');
        location.reload();
    } catch (e) { alert('خطا: ' + e.message); }
}

async function submitReopen() {
    try {
        const data = await postJSON(`/work-package/${PACKAGE_ID}/reopen`, {
            reason: _fieldVal('reopen_reason') || null,
            target_stage: _fieldVal('reopen_target_stage') || 'in_progress',
        });
        if (!data.ok) throw new Error(data.error || 'خطا در بازگشایی');
        // اطلاع‌رسانی مهلت پاسخ جدید (SLA بازتنظیم می‌شود)
        if (data.response_due_date) {
            alert('سند بازگشایی شد.\nمهلت پاسخ جدید: ' + data.response_due_date);
        }
        location.reload();
    } catch (e) { alert('خطا: ' + e.message); }
}

// ═══ محاسبه‌ی مجدد مهلت پاسخ (SLA) ═══
async function recalcSla() {
    const btn = document.getElementById('recalc-sla-btn');
    const box = document.getElementById('recalc-sla-result');
    if (!btn || !box) return;

    btn.disabled = true;
    box.innerHTML = '<div class="alert alert-info py-1 px-2 mb-2 small">'
        + 'در حال محاسبه‌ی مجدد…</div>';
    try {
        const data = await postJSON(`/work-package/${PACKAGE_ID}/recalc-sla`, {});
        if (!data.ok) throw new Error(data.error || 'خطا در محاسبه‌ی مجدد');

        // ★ همیشه نسخه‌ی شمسی نمایش داده می‌شود، نه تاریخ میلادی سرور
        const due = data.response_due_date_jalali || '—';
        const start = data.sla_start_date_jalali || '—';
        const days = data.sla_effective_days ?? data.sla_days ?? '—';
        box.innerHTML = '<div class="alert alert-success py-1 px-2 mb-2 small">'
            + 'مهلت پاسخ بازمحاسبه شد: ' + toFa(days) + ' روز کاری — سررسید ' + due
            + '</div>';

        applySlaResult(data, due, start, days);
    } catch (e) {
        box.innerHTML = '<div class="alert alert-danger py-1 px-2 mb-2 small">'
            + 'خطا: ' + e.message + '</div>';
    } finally {
        btn.disabled = false;
    }
}

/**
 * ★ اعمال نتیجه‌ی محاسبه‌ی مجدد روی کارت SLA
 * جدول، متریک‌ها، نوار پیشرفت و حلقه‌ی هدر را همگام می‌کند.
 */
function applySlaResult(data, due, start, days) {
    const card = document.querySelector('.info-card-sla');
    if (!card) return;

    // ---- جدول سررسید/شروع ----
    card.querySelectorAll('.info-table tr').forEach((row) => {
        const th = row.querySelector('th');
        if (!th) return;
        const label = th.textContent.trim();
        if (label === 'سررسید') row.querySelector('td').textContent = due;
        if (label === 'شروع' && start !== '—') {
            row.querySelector('td').textContent = start;
        }
        if (label === 'وضعیت') {
            const cell = row.querySelector('td');
            if (data.is_overdue) {
                cell.innerHTML = '<span class="badge badge-soft-danger">'
                    + '<i class="fa-solid fa-triangle-exclamation"></i> '
                    + toFa(data.overdue_days || 0) + ' روز دیرکرد</span>';
            } else {
                cell.innerHTML = '<span class="badge badge-soft-success">'
                    + '<i class="fa-solid fa-circle-check"></i> به‌موقع</span>';
            }
        }
    });

    // ---- متریک‌ها ----
    const metrics = card.querySelectorAll('.sla-metric');
    if (metrics.length >= 3) {
        const val = (i) => metrics[i].querySelector('.sla-metric-value');
        val(0).innerHTML = toFa(days) + ' <small>روز کاری</small>';
        if (data.sla_status && data.sla_status.available) {
            val(1).innerHTML = toFa(data.sla_status.elapsed) + ' <small>روز کاری</small>';
            val(2).innerHTML = toFa(data.sla_status.remaining) + ' <small>روز کاری</small>';
            val(2).className = 'sla-metric-value sla-metric-' + data.sla_status.state;
        }
    }

    // ---- نوار پیشرفت ----
    const st = data.sla_status;
    if (st && st.available) {
        const gauge = card.querySelector('.sla-gauge');
        if (gauge) {
            gauge.className = 'sla-gauge sla-gauge-' + st.state;
            const fill = gauge.querySelector('.sla-gauge-fill');
            if (fill) fill.style.width = st.percent + '%';
            const pct = gauge.querySelector('.sla-gauge-pct');
            if (pct) pct.textContent = toFa(st.percent) + '٪ سپری‌شده';
            const state = gauge.querySelector('.sla-gauge-state');
            if (state) state.lastChild.textContent = ' ' + st.state_label;
            const mid = gauge.querySelector('.sla-gauge-legend-mid');
            if (mid) {
                mid.innerHTML = st.state === 'overdue'
                    ? '<strong>' + toFa(st.overdue) + '</strong> روز دیرکرد'
                    : '<strong>' + toFa(st.remaining) + '</strong> روز باقی‌مانده';
            }
            const legend = gauge.querySelectorAll('.sla-gauge-legend span');
            if (legend.length >= 3) {
                legend[0].innerHTML = '<i class="fa-solid fa-play"></i> ' + start;
                legend[2].innerHTML = '<i class="fa-solid fa-flag-checkered"></i> ' + due;
            }
        }

        // ---- حلقه‌ی هدر ----
        const dial = document.querySelector('.pkg-sla-dial');
        if (dial) {
            dial.className = 'pkg-sla-dial sla-dial-' + st.state;
            const dv = dial.querySelector('.pkg-sla-dial-value');
            if (dv) dv.innerHTML = toFa(st.percent) + '<small>٪</small>';
            const dl = dial.querySelector('.pkg-sla-dial-label');
            if (dl) dl.textContent = st.state_label;
            const df = dial.querySelector('.pkg-sla-dial-foot');
            if (df) {
                df.textContent = st.state === 'overdue'
                    ? toFa(st.overdue) + ' روز دیرکرد'
                    : toFa(st.remaining) + ' روز باقی‌مانده';
            }
        }
    }
}

document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('recalc-sla-btn')
        ?.addEventListener('click', recalcSla);
});

// ═══ بازکردن تب بر اساس hash ═══
document.addEventListener('DOMContentLoaded', () => {
    const hash = window.location.hash;
    if (!hash || !hash.startsWith('#tab-')) return;
    const btn = document.querySelector('[data-bs-target="' + hash + '"]');
    if (btn && window.bootstrap) new bootstrap.Tab(btn).show();
});
