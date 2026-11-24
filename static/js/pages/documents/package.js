/* ═══════════════════════════════════════════════════════════════
   اسکریپت استخراج‌شده از templates/documents/package.html
   رفتار عیناً حفظ شده است — فقط از قالب جدا شد.
   ═══════════════════════════════════════════════════════════════ */

const PAGE_DATA = (() => {
  const el = document.getElementById('page-data');
  return el ? JSON.parse(el.textContent) : {};
})();

const DOC_ID = PAGE_DATA.docId;

// CSRF خودکار توسط base.html ست می‌شود
function postJSON(url, body) {
  return fetch(url, {
method: 'POST',
headers: {'Content-Type':'application/json'},
body: JSON.stringify(body || {}),
  }).then(r => r.json());
}

async function doAction(assignmentId, action) {
  try {
const data = await postJSON(`/documents/assignments/${assignmentId}/${action}`, {});
if (!data.ok) throw new Error(data.message || data.error || 'خطا');
location.reload();
  } catch (e) { alert('خطا: ' + e.message); }
}

async function changeStage(stage) {
  const reason = stage === 'archived' ? prompt('دلیل آرشیو:') : null;
  if (stage === 'archived' && reason === null) return;
  try {
const data = await postJSON(`/documents/package/${DOC_ID}/change-stage`, {stage, reason});
if (!data.ok) throw new Error(data.message || data.error || 'خطا');
location.reload();
  } catch (e) { alert('خطا: ' + e.message); }
}

async function delAttachment(id) {
  if (!confirm('فایل حذف شود؟')) return;
  try {
const data = await postJSON(`/documents/attachments/${id}/delete`, {});
if (!data.ok) throw new Error(data.message || data.error || 'خطا');
location.reload();
  } catch (e) { alert('خطا: ' + e.message); }
}

// ★★★ پیش‌نمایش داخل مودال ★★★
function openPreview(id, mime, name) {
  const modalEl = document.getElementById('previewModal');
  const modalTitle = document.getElementById('previewModalTitle');
  const modalBody = document.getElementById('previewModalBody');

  modalTitle.textContent = 'پیش‌نمایش: ' + name;
  const url = `/documents/attachments/${id}/preview`;
  let content = '';

  if (mime.startsWith('image/')) {
content = `<img src="${url}" style="max-width: 100%; max-height: 75vh; border-radius: 8px;" alt="preview">`;
  } else if (mime === 'application/pdf') {
content = `
  <div class="text-center py-5">
    <i class="fa-solid fa-file-pdf text-danger" style="font-size: 5rem; margin-bottom: 20px;"></i>
    <h4>فایل PDF آماده مشاهده است</h4>
    <p class="text-muted">به دلیل محدودیت‌های امنیتی مرورگرها، فایل‌های PDF باید در یک تب جدید باز شوند.</p>
    <a href="${url}" target="_blank" class="btn btn-primary btn-lg mt-3">
      <i class="fa-solid fa-up-right-from-square"></i> باز کردن در تب جدید
    </a>
  </div>
`;
  } else if (mime.startsWith('video/')) {
content = `<video controls src="${url}" style="max-width: 100%; max-height: 75vh; border-radius: 8px;"></video>`;
  } else if (mime.startsWith('audio/')) {
content = `<audio controls src="${url}" style="width: 100%;"></audio>`;
  } else if (mime.startsWith('text/') || mime === 'application/json' || mime === 'text/csv') {
content = `<iframe src="${url}" style="width: 100%; height: 75vh; border: none; border-radius: 8px;"></iframe>`;
  } else {
content = `
  <div class="text-center py-5">
    <i class="fa-solid fa-file text-secondary" style="font-size: 5rem; margin-bottom: 20px;"></i>
    <h4>پیش‌نمایش درون‌مرورگری برای این فایل امکان‌پذیر نیست</h4>
    <p class="text-muted">نوع فایل: <code>${mime}</code></p>
    <a href="/documents/attachments/${id}/download" class="btn btn-success btn-lg mt-3">
      <i class="fa-solid fa-download"></i> دانلود فایل
    </a>
  </div>
`;
  }

  modalBody.innerHTML = content;
  const modal = new bootstrap.Modal(modalEl);
  modal.show();
}

// ★★★ لود نامه‌ها و ارتباطات ★★★
async function loadReferences() {
  const area = document.getElementById('references-list');
  if (!area) return;
  area.innerHTML = '<div class="text-muted text-center my-4">در حال بارگذاری...</div>';
  try {
const res = await fetch(`/documents/${DOC_ID}/references.json`);
const data = await res.json();
if (!data.ok) throw new Error(data.error || 'خطا');
if (!data.references || data.references.length === 0) {
  area.innerHTML = '<div class="text-muted text-center my-4">هنوز نامه یا ارتباطی ثبت نشده است.</div>';
  return;
}
const typeLabels = {
  'incoming_letter': 'نامه وارده', 'outgoing_letter': 'نامه صادره',
  'phone_call': 'تماس تلفنی', 'meeting': 'جلسه', 'email': 'ایمیل',
  'verbal_request': 'درخواست شفاهی', 'other': 'سایر'
};
let html = '<div class="table-responsive"><table class="table table-custom table-hover"><thead><tr>'
  + '<th>نوع</th><th>شماره</th><th>موضوع</th><th>تاریخ</th><th>ثبت‌کننده</th>'
  + '</tr></thead><tbody>';
for (const r of data.references) {
  html += `<tr>
    <td><span class="badge badge-soft-secondary">${typeLabels[r.ref_type] || r.ref_type}</span></td>
    <td>${r.ref_no || '—'}</td>
    <td>${r.subject || '—'}</td>
    <td>${r.ref_date || '—'}</td>
    <td>${r.created_by_name || '—'}</td>
  </tr>`;
}
html += '</tbody></table></div>';
area.innerHTML = html;
  } catch (e) {
area.innerHTML = `<div class="alert alert-danger">خطا: ${e.message}</div>`;
  }
}

// فرم ثبت نامه
const refForm = document.getElementById('reference-form');
if (refForm) {
  refForm.addEventListener('submit', async (ev) => {
ev.preventDefault();
const form = ev.target;
const resultDiv = document.getElementById('reference-result');
const body = {
  ref_type: form.querySelector('[name="ref_type"]').value,
  ref_no: form.querySelector('[name="ref_no"]').value || null,
  ref_date: form.querySelector('[name="ref_date"]').value || null,
  subject: form.querySelector('[name="subject"]').value || null,
  summary: form.querySelector('[name="summary"]').value || null,
};
try {
  const data = await postJSON(`/documents/${DOC_ID}/references`, body);
  if (!data.ok) throw new Error(data.error || 'خطا');
  form.reset();
  resultDiv.innerHTML = '<div class="alert alert-success py-1 px-2 mb-0">با موفقیت ثبت شد.</div>';
  setTimeout(() => resultDiv.innerHTML = '', 3000);
  loadReferences();
} catch (e) {
  resultDiv.innerHTML = `<div class="alert alert-danger py-1 px-2 mb-0">خطا: ${e.message}</div>`;
}
  });
}

// ★★★ لود تکمیل مدارک ★★★
async function loadCompletionRequests() {
  const area = document.getElementById('completion-list');
  if (!area) return;
  area.innerHTML = '<div class="text-muted text-center my-4">در حال بارگذاری...</div>';
  try {
const res = await fetch(`/documents/${DOC_ID}/completion.json`);
const data = await res.json();
if (!data.ok) throw new Error(data.error || 'خطا');
if (!data.requests || data.requests.length === 0) {
  area.innerHTML = '<div class="text-muted text-center my-4">هنوز درخواستی ثبت نشده است.</div>';
  return;
}
let html = '';
for (const req of data.requests) {
  const modeLabel = req.mode === 'verbal' ? 'شفاهی' : 'کتبی';
  let statusBadge = '';
  if (req.status === 'fulfilled') statusBadge = '<span class="badge badge-soft-success">تکمیل شده</span>';
  else if (req.status === 'partial') statusBadge = '<span class="badge badge-soft-warning">ناقص</span>';
  else statusBadge = '<span class="badge badge-soft-secondary">باز</span>';
  
  html += `<div class="card mb-3 border shadow-sm">
    <div class="card-body">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <div>
          <strong class="text-primary">درخواست #${req.id}</strong> (${modeLabel})
          ${statusBadge}
        </div>
        <div class="text-muted small">
          پیشرفت: <strong>${req.received_items}</strong> از ${req.total_items} 
          (${req.progress}%)
        </div>
      </div>
      <div class="progress progress-custom mb-3">
        <div class="progress-bar ${req.progress === 100 ? 'bg-success' : 'bg-primary'}" 
             role="progressbar" style="width: ${req.progress}%"></div>
      </div>
      
      <table class="table table-sm table-bordered">
        <thead class="table-light"><tr><th width="5%">#</th><th>عنوان مدرک</th><th width="20%">وضعیت</th></tr></thead>
        <tbody>`;
  
  for (let i = 0; i < req.items.length; i++) {
    const item = req.items[i];
    const isReceived = item.is_received;
    html += `<tr>
      <td>${i + 1}</td>
      <td>${item.title}</td>
      <td>
        <div class="form-check form-switch">
          <input class="form-check-input" type="checkbox" 
                 ${isReceived ? 'checked' : ''}
                 onchange="toggleCompletionItem(${item.id}, this.checked)">
          <label class="form-check-label ${isReceived ? 'text-success' : 'text-muted'}">
            ${isReceived ? 'دریافت شد' : 'دریافت نشد'}
          </label>
        </div>
      </td>
    </tr>`;
  }
  
  html += `</tbody></table>
      ${req.note ? `<div class="text-muted small mt-2"><i class="fa-solid fa-note-sticky"></i> توضیحات: ${req.note}</div>` : ''}
    </div>
  </div>`;
}
area.innerHTML = html;
  } catch (e) {
area.innerHTML = `<div class="alert alert-danger">خطا: ${e.message}</div>`;
  }
}

async function toggleCompletionItem(itemId, received) {
  try {
const data = await postJSON(`/documents/completion/items/${itemId}/toggle`, {received});
if (!data.ok) throw new Error(data.error || 'خطا');
loadCompletionRequests();
  } catch (e) {
alert('خطا: ' + e.message);
loadCompletionRequests();
  }
}

const completionForm = document.getElementById('completion-form');
if (completionForm) {
  completionForm.addEventListener('submit', async (ev) => {
ev.preventDefault();
const form = ev.target;
const resultDiv = document.getElementById('completion-result');
const body = {
  mode: form.querySelector('[name="mode"]').value,
  due_date: form.querySelector('[name="due_date"]').value || null,
  note: form.querySelector('[name="note"]').value || null,
  items: form.querySelector('[name="items"]').value || '',
};
try {
  const data = await postJSON(`/documents/${DOC_ID}/completion`, body);
  if (!data.ok) throw new Error(data.error || 'خطا');
  form.reset();
  resultDiv.innerHTML = '<div class="alert alert-success py-1 px-2 mb-0">درخواست با موفقیت ثبت شد.</div>';
  setTimeout(() => resultDiv.innerHTML = '', 3000);
  loadCompletionRequests();
} catch (e) {
  resultDiv.innerHTML = `<div class="alert alert-danger py-1 px-2 mb-0">خطا: ${e.message}</div>`;
}
  });
}

// فرم ارجاع
document.getElementById('route-form').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const form = ev.target;
  const toIds = Array.from(form.querySelector('select[name="to_user_ids"]').selectedOptions)
                  .map(o => parseInt(o.value));
  if (!toIds.length) {
document.getElementById('route-result').innerHTML =
  '<div class="alert alert-danger">حداقل یک گیرنده انتخاب کنید</div>';
return;
  }
  const body = {
to_user_ids: toIds,
instruction: form.querySelector('textarea[name="instruction"]').value || null,
due_days: parseInt(form.querySelector('input[name="due_days"]').value || '3'),
priority: form.querySelector('select[name="priority"]').value,
  };
  try {
const data = await postJSON(`/documents/${DOC_ID}/route`, body);
if (!data.ok) throw new Error(data.message || data.error || 'خطا');
location.reload();
  } catch (e) {
document.getElementById('route-result').innerHTML =
  `<div class="alert alert-danger">${e.message}</div>`;
  }
});

// آپلود
document.getElementById('upload-form').addEventListener('submit', async (ev) => {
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
const res = await fetch(`/documents/${DOC_ID}/attachments/upload`, {
  method: 'POST',
  body: fd,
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

// اجرای اولیه
loadReferences();
loadCompletionRequests();
