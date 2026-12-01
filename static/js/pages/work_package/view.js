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
async function doAction(aid, action, payload) {
try {
    const data = await postJSON(`/work-package/assignments/${aid}/${action}`, payload || {});
    if (!data.ok) throw new Error(data.message || data.error || 'خطا');
    location.reload();
} catch (e) { alert('خطا: ' + e.message); }
}

function doReturn(aid) {
const reason = prompt('دلیل بازگشت به ارجاع‌دهنده:');
if (!reason || !reason.trim()) return;
doAction(aid, 'return', { reason: reason.trim() });
}

function doCancel(aid) {
if (!confirm('ارجاع لغو شود؟')) return;
const reason = prompt('دلیل لغو (اختیاری):') || '';
doAction(aid, 'cancel', { reason: reason.trim() });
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
    _createModal(document.getElementById('returnModal')).show();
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
    const res = await fetch(`/search/api/subgroups?group_id=${groupId}`);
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
let _previewModal = null;

/**
 * مودال دستی — همان نشانه‌های ظاهری بوت‌استرپ را شبیه‌سازی می‌کند.
 *
 * دارایی‌های بوت‌استرپ اکنون محلی‌اند، ولی پیش‌تر نبودشان کل پیش‌نمایش را
 * از کار انداخت. این پشتیبان تضمین می‌کند هیچ مودالی به‌خاطر یک بستهٔ
 * گم‌شده بی‌صدا از کار نیفتد.
 */
function _manualModal(el) {
    const self = {
        show() {
            el.style.display = 'block';
            el.removeAttribute('aria-hidden');
            el.setAttribute('aria-modal', 'true');
            el.setAttribute('role', 'dialog');
            el.classList.add('show');
            document.body.classList.add('modal-open');
            if (!document.querySelector('.modal-backdrop')) {
                const backdrop = document.createElement('div');
                backdrop.className = 'modal-backdrop fade show';
                backdrop.setAttribute('data-preview-backdrop', '1');
                document.body.appendChild(backdrop);
            }
        },
        hide() {
            el.style.display = 'none';
            el.classList.remove('show');
            el.setAttribute('aria-hidden', 'true');
            document.body.classList.remove('modal-open');
            const backdrop = document.querySelector('[data-preview-backdrop]');
            if (backdrop) backdrop.remove();
        },
    };

    // دکمه‌های `data-bs-dismiss="modal"` به Bootstrap JS وابسته‌اند؛ در حالت
    // پشتیبان دوباره به بستن وصل می‌شوند تا کاربر در مودال گیر نکند.
    el.addEventListener('click', (event) => {
        const trigger = event.target.closest('[data-bs-dismiss="modal"]');
        if (trigger) {
            event.preventDefault();
            self.hide();
        }
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && el.classList.contains('show')) self.hide();
    });

    return self;
}

/** مودال آمادهٔ نمایش: Bootstrap اگر هست، وگرنه پشتیبان دستی. */
function _createModal(el) {
    const Modal = window.bootstrap && window.bootstrap.Modal;
    if (typeof Modal === 'function') return new Modal(el);
    return _manualModal(el);
}

/**
 * نمونهٔ مودال پیش‌نمایش (یک‌بار ساخته و بازاستفاده می‌شود).
 *
 * رگرسیون واقعی: وقتی `bootstrap` تعریف نشده بود، ساخت مستقیم مودال استثنا
 * می‌داد و `openPreview` پیش از رسیدن به PDF.js می‌مرد؛ مودال برای همیشه
 * روی «در حال آماده‌سازی پیش‌نمایش…» می‌ماند.
 */
function _previewModalInstance(el) {
    if (!_previewModal) _previewModal = _createModal(el);
    return _previewModal;
}

/** خالی‌کردن محتوای مودال تا ویدیو/صدا در پس‌زمینه پخش نماند. */
function _clearPreviewBody() {
    const body = document.getElementById('previewModalBody');
    if (body) body.innerHTML = '';
}

function _guessKind(mime) {
    if (mime.indexOf('image/') === 0) return 'image';
    if (mime.indexOf('video/') === 0) return 'video';
    if (mime.indexOf('audio/') === 0) return 'audio';
    if (mime === 'application/pdf') return 'pdf';
    if (/wordprocessingml|spreadsheetml|presentationml/.test(mime)) return 'office';
    if (mime.indexOf('text/') === 0) return 'text';
    return 'none';
}

function openPreview(id, mime, name, kind) {
    const modalEl = document.getElementById('previewModal');
    if (!modalEl) return;

    document.getElementById('previewModalTitle').textContent = 'پیش‌نمایش: ' + name;
    const body = document.getElementById('previewModalBody');
    const url = '/work-package/attachments/' + id + '/preview';
    const dl = '/work-package/attachments/' + id + '/download';

    if (!kind) kind = _guessKind(mime || '');

    const openTab = '<a href="' + url + '" target="_blank" rel="noopener" '
        + 'class="btn btn-sm btn-outline-secondary">'
        + '<i class="fa-solid fa-up-right-from-square"></i> تب جدید</a>';
    const dlBtn = '<a href="' + dl + '" class="btn btn-sm btn-success">'
        + '<i class="fa-solid fa-download"></i> دانلود</a>';
    const bar = '<div class="d-flex justify-content-center gap-2 mt-2">'
        + openTab + dlBtn + '</div>';

    const frame = '<iframe src="' + url + '" title="پیش‌نمایش" '
        + 'style="width:100%;height:72vh;border:1px solid #e3e8ee;'
        + 'border-radius:8px;background:#fff;"></iframe>' + bar;

    let content = '';

    if (kind === 'image') {
        content = '<div class="text-center">'
            + '<img src="' + url + '" alt="" style="max-width:100%;'
            + 'max-height:72vh;border-radius:8px;">'
            + '<div class="d-flex justify-content-center gap-2 mt-3">'
            + openTab + dlBtn + '</div></div>';
    } else if (kind === 'pdf') {
        content = '<div id="pdfPreviewHost" class="pdf-host">'
            + _pdfStatusHtml('loading') + '</div>' + bar;
    } else if (kind === 'office' || kind === 'text') {
        content = frame;
    } else if (kind === 'video') {
        content = '<div class="text-center"><video controls preload="metadata" src="'
            + url + '" style="max-width:100%;max-height:72vh;'
            + 'border-radius:8px;"></video>'
            + '<div class="d-flex justify-content-center gap-2 mt-3">'
            + openTab + dlBtn + '</div></div>';
    } else if (kind === 'audio') {
        content = '<div class="py-5"><div class="text-center mb-4">'
            + '<i class="fa-solid fa-file-audio text-primary" '
            + 'style="font-size:4rem;"></i></div>'
            + '<audio controls preload="metadata" src="' + url
            + '" style="width:100%;"></audio>' + bar + '</div>';
    } else {
        content = '<div class="text-center py-5">'
            + '<i class="fa-solid fa-file text-secondary" style="font-size:4rem;"></i>'
            + '<h5 class="mt-3">پیش‌نمایش مرورگری برای این نوع فایل پشتیبانی نمی‌شود</h5>'
            + '<p class="text-muted small">برای دیدن محتوا، فایل را دانلود کنید.</p>'
            + '<div class="d-flex justify-content-center gap-2 mt-3">'
            + dlBtn + '</div></div>';
    }

    body.innerHTML = content;
    _previewModalInstance(modalEl).show();
    if (kind === 'pdf') {
        // ★ اول بایت‌ها را از مسیر JSON بگیر (مدیر دانلود آن را نمی‌قاپد)،
        // اگر نشد به همان آدرس مستقیم برگرد.
        const token = ++_pdfRenderToken;
        _fetchPdfBytes(id).then(function (bytes) {
            if (token !== _pdfRenderToken) return;
            renderPdfInModal(url, bytes);
        });
    }
}

// ─── رندر PDF با PDF.js ───
// نمایشگر بومی PDF مرورگر داخل مودال بوت‌استرپ شکننده است (پنل سفید/خالی
// می‌شود). با PDF.js سند را روی <canvas> می‌کشیم تا مستقل از نمایشگر بومی
// و بدون نیاز به افزونه کار کند.
let _pdfjsPromise = null;
let _pdfRenderToken = 0;

function _pdfjsPaths() {
    const el = document.getElementById('pdfjs-paths');
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
}

/** بارگذاری تنبل PDF.js — فقط وقتی کاربر نخستین PDF را باز می‌کند. */
function _loadPdfjs() {    if (window.pdfjsLib) return Promise.resolve(window.pdfjsLib);
    if (_pdfjsPromise) return _pdfjsPromise;

    const paths = _pdfjsPaths();
    if (!paths || !paths.lib) {
        return Promise.reject(new Error('pdfjs-paths missing'));
    }

    _pdfjsPromise = new Promise(function (resolve, reject) {
        const script = document.createElement('script');
        script.src = paths.lib;
        script.async = true;
        script.onload = function () {
            if (!window.pdfjsLib) {
                reject(new Error('pdfjsLib undefined'));
                return;
            }
            if (paths.worker) {
                window.pdfjsLib.GlobalWorkerOptions.workerSrc = paths.worker;
            }
            resolve(window.pdfjsLib);
        };
        script.onerror = function () {
            _pdfjsPromise = null;
            reject(new Error('script load failed'));
        };
        document.head.appendChild(script);
    });
    return _pdfjsPromise;
}

function _pdfStatusHtml(state, extra) {
    if (state === 'loading') {
        return '<div class="pdf-status">'
            + '<div class="spinner-border text-primary" role="status"></div>'
            + '<p class="mt-3 mb-0 text-muted">در حال آماده‌سازی پیش‌نمایش…</p>'
            + '</div>';
    }
    if (state === 'empty') {
        return '<div class="pdf-status">'
            + '<i class="fa-solid fa-file-lines text-secondary" '
            + 'style="font-size:3rem;"></i>'
            + '<h6 class="mt-3">این PDF صفحه‌ای برای نمایش ندارد</h6>'
            + '<p class="text-muted small mb-0">برای دیدن فایل، آن را دانلود کنید.</p>'
            + '</div>';
    }
    return '<div class="pdf-status">'
        + '<i class="fa-solid fa-triangle-exclamation text-warning" '
        + 'style="font-size:2.5rem;"></i>'
        + '<h6 class="mt-3">نمایش درون‌صفحه‌ای ممکن نشد</h6>'
        + '<p class="text-muted small">' + (extra || '') + '</p>'
        + '</div>';
}

/**
 * گرفتن بایت‌های PDF از مسیر JSON.
 *
 * چرا: مدیرهای دانلود (IDM و مشابه) پاسخ‌های `application/pdf` را می‌قاپند و
 * به‌جای فایل، «۲۰۴ بدون محتوا» به مرورگر می‌دهند؛ PDF.js سپس سند خالی
 * می‌گیرد و مودال خالی می‌ماند. پاسخ JSON هرگز گرفته نمی‌شود، پس بایت‌ها را
 * base64 از آن می‌گیریم، به Uint8Array تبدیل می‌کنیم و به PDF.js می‌دهیم.
 *
 * نکته: PDF.js برای `data` فقط TypedArray/ArrayBuffer می‌پذیرد؛ رشته‌ی
 * base64 باعث `InvalidPDFException` می‌شود.
 *
 * @returns {Promise<Uint8Array|null>} بایت‌ها یا `null` اگر ممکن نشد.
 */
function _base64ToBytes(b64) {
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
        bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
}

function _fetchPdfBytes(id) {
    const jsonUrl = '/work-package/attachments/' + id + '/pdf-data.json';
    return fetch(jsonUrl, { credentials: 'same-origin' })
        .then(function (res) {
            if (!res.ok) throw new Error('HTTP ' + res.status);
            return res.json();
        })
        .then(function (data) {
            if (!data || !data.ok || !data.data) {
                throw new Error((data && data.error) || 'bad payload');
            }
            return _base64ToBytes(data.data);
        })
        .catch(function (err) {
            // eslint-disable-next-line no-console
            console.warn('PDF byte fetch failed, falling back to URL:', err);
            return null;
        });
}

function renderPdfInModal(url, bytes) {
    const host = document.getElementById('pdfPreviewHost');
    if (!host) return;

    const token = ++_pdfRenderToken;

    _loadPdfjs()
        .then(function (pdfjsLib) {
            if (token !== _pdfRenderToken) return null;
            // ★ اگر بایت‌ها از پیش گرفته شده‌اند، همان‌ها را بده تا مدیر دانلود
            // (IDM) نتواند پاسخ را با ۲۰۴ خالی جایگزین کند.
            const source = bytes ? { data: bytes } : { url: url };
            return pdfjsLib.getDocument(source).promise;
        })
        .then(function (pdf) {
            if (!pdf) return null;
            if (token !== _pdfRenderToken) { pdf.destroy(); return null; }

            if (!pdf.numPages) {
                host.innerHTML = _pdfStatusHtml('empty');
                return null;
            }

            host.innerHTML = '';
            const pages = [];
            for (let n = 1; n <= pdf.numPages; n += 1) {
                const pageEl = document.createElement('div');
                pageEl.className = 'pdf-page';
                const canvas = document.createElement('canvas');
                pageEl.appendChild(canvas);
                host.appendChild(pageEl);
                pages.push({ number: n, canvas: canvas, el: pageEl });
            }

            // عرض مؤثر مودال؛ اگر هنوز چیده نشده، یک عرض معقول فرض می‌کنیم.
            const avail = Math.max(host.clientWidth || 0, 640) - 24;

            return pages.reduce(function (chain, item) {
                return chain.then(function () {
                    if (token !== _pdfRenderToken) return null;
                    return pdf.getPage(item.number).then(function (page) {
                        const base = page.getViewport({ scale: 1 });
                        const scale = Math.min(avail / base.width, 2);
                        const viewport = page.getViewport({ scale: scale });
                        const ctx = item.canvas.getContext('2d');

                        // ★ ایندکس دستگاه برای وضوح روی نمایشگر Retina
                        const dpr = window.devicePixelRatio || 1;
                        item.canvas.width = Math.floor(viewport.width * dpr);
                        item.canvas.height = Math.floor(viewport.height * dpr);
                        item.canvas.style.width = Math.floor(viewport.width) + 'px';
                        item.canvas.style.height = Math.floor(viewport.height) + 'px';

                        return page.render({
                            canvasContext: ctx,
                            viewport: viewport,
                            transform: dpr !== 1 ? [dpr, 0, 0, dpr, 0, 0] : null
                        }).promise;
                    });
                });
            }, Promise.resolve()).then(function () {
                if (token === _pdfRenderToken) pdf.destroy();
            });
        })
        .catch(function (err) {
            if (token !== _pdfRenderToken) return;
            // eslint-disable-next-line no-console
            console.warn('PDF preview failed:', err);
            host.innerHTML = _pdfStatusHtml(
                'error',
                'می‌توانید فایل را در تب جدید باز کنید یا دانلود نمایید.'
            );
        });
}


/** اتصال دکمه‌های پیش‌نمایش جدول پیوست‌ها (بدون onclick درون‌خطی). */
function bindPreviewButtons() {
    document.querySelectorAll('.js-preview').forEach(function (btn) {
        if (btn.dataset.bound === '1') return;
        btn.dataset.bound = '1';
        btn.addEventListener('click', function () {
            openPreview(
                btn.dataset.attId,
                btn.dataset.attMime || '',
                btn.dataset.attName || '',
                btn.dataset.attKind || ''
            );
        });
    });
}

document.addEventListener('DOMContentLoaded', function () {
    const el = document.getElementById('previewModal');
    if (el) {
        el.addEventListener('hidden.bs.modal', function () {
            // ★ هر رندر در جریان را باطل کن تا روی مودال بسته‌شده کار نکند
            _pdfRenderToken += 1;
            _clearPreviewBody();
        });
    }
    bindPreviewButtons();
});

// ═══ مدیریت WPها ═══
let currentWps = [];

function openWpEditor() {
fetch(`/work-package/${PACKAGE_ID}/wps.json`)
    .then(r => r.json())
    .then(data => {
        currentWps = (data.wps || []).map(w => w.work_package_code);
        renderCurrentWps();
        _createModal(document.getElementById('wpEditorModal')).show();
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
    if (el) _createModal(el).show();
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

// ═══════════════════════════════════════════════════════════════
// ★ تغییر مرحله (پویا — بر اساس گراف انتقال پایگاه داده)
// ═══════════════════════════════════════════════════════════════
async function goStage(target, extraFields) {
    if (!target) return;
    const label = (PAGE_DATA.stageLabels && PAGE_DATA.stageLabels[target]) || target;
    if (!confirm('مرحله‌ی سند به «' + label + '» تغییر کند؟')) return;
    try {
        const data = await postJSON(`/work-package/${PACKAGE_ID}/change-stage`, {
            stage: target,
            extra_fields: extraFields || {},
        });
        if (!data.ok) throw new Error(data.error || 'خطای نامشخص');
        location.reload();
    } catch (e) {
        alert('خطا: ' + e.message);
    }
}

// ═══════════════════════════════════════════════════════════════
// ★ مکاتبات موضوع — پیرو، پیگیری، رفع نقص، استعلام، پاسخ
// ═══════════════════════════════════════════════════════════════
const CORR_KIND_TITLES = {
    primary:     'ثبت نامه اصلی',
    followup:    'ثبت نامه پیرو / پیگیری',
    deficiency:  'ثبت رفع نواقص',
    inquiry:     'ثبت استعلام نظر',
    inquiry_reply: 'ثبت پاسخ استعلام',
    response:    'ثبت پاسخ / نامه وارده',
    circular:    'ثبت گردش موازی',
};

const CORR_KIND_DIRECTION = {
    primary: 'incoming',
    inquiry_reply: 'incoming',
    followup: 'outgoing',
    deficiency: 'outgoing',
    inquiry: 'outgoing',
    response: 'outgoing',
    circular: 'outgoing',
};

function _corrEl(id) { return document.getElementById(id); }

function _corrModal() {
    const el = document.getElementById('corrModal');
    return el ? _createModal(el) : null;
}

function _corrSet(id, value) {
    const el = _corrEl(id);
    if (el) el.value = value === null || value === undefined ? '' : value;
}

function _corrGet(id) {
    const el = _corrEl(id);
    return el ? String(el.value || '').trim() : '';
}

function _corrByKind(kind) {
    const list = PAGE_DATA.correspondence || [];
    return list.find(c => String(c.kind) === String(kind));
}

function _corrById(id) {
    const list = PAGE_DATA.correspondence || [];
    return list.find(c => Number(c.id) === Number(id));
}

/** باز کردن مودال برای ثبت مکاتبه‌ی تازه. */
function addCorrespondence(kind) {
    kind = kind || 'followup';
    _corrSet('cor-id', '');
    _corrSet('cor-answer-mode', '0');
    _corrSet('cor-kind', kind);
    _corrSet('cor-direction', CORR_KIND_DIRECTION[kind] || 'outgoing');
    _corrSet('cor-subject', '');
    _corrSet('cor-letter-no', '');
    _corrSet('cor-letter-date', '');
    _corrSet('cor-followup-no', '');
    _corrSet('cor-party', '');
    _corrSet('cor-party-type', 'contractor');
    _corrSet('cor-channel', 'letter');
    _corrSet('cor-stage', PAGE_DATA.currentStage || '');
    _corrSet('cor-due-date', '');
    _corrSet('cor-answered-at', '');
    _corrSet('cor-summary', '');

    const title = document.getElementById('corr-modal-title');
    if (title) {
        title.innerHTML = '<i class="fa-solid fa-envelope"></i> ' +
            (CORR_KIND_TITLES[kind] || 'ثبت مکاتبه');
    }
    const modal = _corrModal();
    if (modal) modal.show();
}

/** ویرایش مکاتبه‌ی موجود. */
function editCorrespondence(id) {
    const item = _corrById(id);
    if (!item) return;
    _corrSet('cor-id', item.id);
    _corrSet('cor-answer-mode', '0');
    _corrSet('cor-kind', item.kind);
    _corrSet('cor-direction', item.direction);
    _corrSet('cor-subject', item.subject);
    _corrSet('cor-letter-no', item.letter_no);
    _corrSet('cor-letter-date', item.letter_date);
    _corrSet('cor-followup-no', item.followup_no);
    _corrSet('cor-party', item.party);
    _corrSet('cor-party-type', item.party_type || 'other');
    _corrSet('cor-channel', item.channel || 'letter');
    _corrSet('cor-stage', item.stage_code || '');
    _corrSet('cor-due-date', item.due_date);
    _corrSet('cor-answered-at', item.answered_at);
    _corrSet('cor-summary', item.summary);

    const title = document.getElementById('corr-modal-title');
    if (title) {
        title.innerHTML = '<i class="fa-solid fa-pen"></i> ویرایش مکاتبه';
    }
    const modal = _corrModal();
    if (modal) modal.show();
}

/** ثبت پاسخ برای یک مکاتبه (بستن چرخه‌ی همان قلم). */
function answerCorrespondence(id) {
    const item = _corrById(id);
    if (!item) return;
    _corrSet('cor-id', item.id);
    _corrSet('cor-answer-mode', '1');
    _corrSet('cor-kind', item.kind);
    _corrSet('cor-direction', item.direction);
    _corrSet('cor-subject', item.subject);
    _corrSet('cor-letter-no', item.letter_no);
    _corrSet('cor-letter-date', item.letter_date);
    _corrSet('cor-followup-no', item.followup_no);
    _corrSet('cor-party', item.party);
    _corrSet('cor-party-type', item.party_type || 'other');
    _corrSet('cor-channel', item.channel || 'letter');
    _corrSet('cor-stage', item.stage_code || '');
    _corrSet('cor-due-date', item.due_date);
    _corrSet('cor-answered-at', today);
    _corrSet('cor-summary', item.summary);

    const title = document.getElementById('corr-modal-title');
    if (title) {
        title.innerHTML = '<i class="fa-solid fa-reply"></i> ثبت پاسخ / دریافت نتیجه';
    }
    const modal = _corrModal();
    if (modal) modal.show();
}

/** ذخیره‌ی مکاتبه — افزودن یا به‌روزرسانی. */
async function saveCorrespondence() {
    const btn = document.getElementById('cor-save-btn');
    const id = _corrGet('cor-id');
    const answerMode = _corrGet('cor-answer-mode') === '1';

    const payload = {
        kind: _corrGet('cor-kind'),
        direction: _corrGet('cor-direction'),
        subject: _corrGet('cor-subject'),
        letter_no: _corrGet('cor-letter-no'),
        letter_date: _corrGet('cor-letter-date'),
        followup_no: _corrGet('cor-followup-no'),
        party: _corrGet('cor-party'),
        party_type: _corrGet('cor-party-type'),
        channel: _corrGet('cor-channel'),
        stage_code: _corrGet('cor-stage'),
        due_date: _corrGet('cor-due-date'),
        answered_at: _corrGet('cor-answered-at'),
        summary: _corrGet('cor-summary'),
    };

    if (!payload.subject) {
        alert('موضوع نامه الزامی است.');
        _corrEl('cor-subject')?.focus();
        return;
    }

    let url;
    if (!id) {
        url = `/work-package/${PACKAGE_ID}/correspondence/add`;
    } else if (answerMode) {
        url = `/work-package/correspondence/${id}/answer`;
    } else {
        url = `/work-package/correspondence/${id}/update`;
    }

    if (btn) { btn.disabled = true; btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> ذخیره…'; }
    try {
        const data = await postJSON(url, payload);
        if (!data.ok) throw new Error(data.error || 'خطای نامشخص');
        location.reload();
    } catch (e) {
        alert('خطا: ' + e.message);
        if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fa-solid fa-floppy-disk"></i> ذخیره'; }
    }
}

/** حذف نرم مکاتبه. */
async function deleteCorrespondence(id) {
    const item = _corrById(id);
    const subject = item && item.subject ? item.subject : '';
    if (!confirm('مکاتبه‌ی «' + subject + '» حذف شود؟\nاین عمل قابل بازگشت نیست.')) return;
    try {
        const data = await postJSON(`/work-package/correspondence/${id}/delete`, {});
        if (!data.ok) throw new Error(data.error || 'خطای نامشخص');
        location.reload();
    } catch (e) {
        alert('خطا: ' + e.message);
    }
}

