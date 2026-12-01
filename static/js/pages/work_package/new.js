/* ═══════════════════════════════════════════════════════════════
   اسکریپت استخراج‌شده از templates/work_package/new.html
   رفتار عیناً حفظ شده است — فقط از قالب جدا شد.
   ═══════════════════════════════════════════════════════════════ */

// ═══════════════════════════════════════════════════════════
// ★ رفرنس‌های چندگانه
// ═══════════════════════════════════════════════════════════
function addRefRow() {
const container = document.getElementById('refs_container');
const newRow = document.createElement('div');
newRow.className = 'ref-row';
newRow.innerHTML = `
    <input type="text" class="form-control ref-input"
           name="references[]" placeholder="شماره رفرنس دیگر...">
    <button type="button" class="btn-remove-ref" onclick="removeRefRow(this)">
        <i class="fa-solid fa-times"></i>
    </button>
`;
container.appendChild(newRow);
updateRemoveButtons();
newRow.querySelector('.ref-input').focus();
}

function removeRefRow(btn) {
const row = btn.closest('.ref-row');
if (row) {
    row.remove();
    updateRemoveButtons();
}
}

function updateRemoveButtons() {
const rows = document.querySelectorAll('#refs_container .ref-row');
rows.forEach((row) => {
    const btn = row.querySelector('.btn-remove-ref');
    if (btn) {
        btn.style.display = rows.length > 1 ? 'inline-block' : 'none';
    }
});
}

function collectReferences() {
const inputs = document.querySelectorAll('#refs_container .ref-input');
const refs = [];
inputs.forEach(inp => {
    const v = inp.value.trim();
    if (v) refs.push(v);
});
return refs;
}

// ═══════════════════════════════════════════════════════════
// ★ فیلتر پروژه‌ها بر اساس پیمانکار
// ═══════════════════════════════════════════════════════════
const contractorSelect = document.getElementById('contractor_select');
const projectSelect = document.getElementById('project_select');
const senderNameInput = document.getElementById('sender_name');

contractorSelect.addEventListener('change', async function() {
if (this.value === "0") return;
projectSelect.innerHTML = '<option value="0">در حال بارگذاری...</option>';
try {
    const res = await fetch(`/search/api/contractor-projects?contractor_id=${this.value}`);
    const data = await res.json();
    projectSelect.innerHTML = '<option value="0">— انتخاب کنید —</option>';
    (data.projects || []).forEach(p => {
        projectSelect.innerHTML += `<option value="${p.id}">${p.name}</option>`;
    });
} catch (e) {
    projectSelect.innerHTML = '<option value="0">خطا</option>';
}
});

// ═══════════════════════════════════════════════════════════
// ★ خودکار پر کردن پیمانکار و پروژه از شماره قرارداد
// ═══════════════════════════════════════════════════════════
const contractInput = document.getElementById('contract_number');
const contractHint = document.getElementById('contract_hint');
let contractLookupTimer = null;

contractInput.addEventListener('input', function() {
const contract_number = this.value.trim();
clearTimeout(contractLookupTimer);

if (contract_number.length < 2) {
    contractHint.style.display = 'none';
    return;
}

contractLookupTimer = setTimeout(async () => {
    try {
        const res = await fetch('/work-package/lookup-contract', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({contract_number: contract_number}),
        });
        const data = await res.json();

        if (data.ok && data.found) {
            const info = data.info;

            if (info.contractor_id) {
                contractorSelect.value = info.contractor_id.toString();
                contractorSelect.dispatchEvent(new Event('change'));

                if (!senderNameInput.value.trim() && info.contractor_name) {
                    senderNameInput.value = info.contractor_name;
                }
            }

            setTimeout(() => {
                if (info.project_id) {
                    projectSelect.value = info.project_id.toString();
                }
            }, 800);

            contractHint.style.display = 'block';
            contractHint.innerHTML = `
                <i class="fa-solid fa-check-circle"></i>
                پیمانکار: <strong>${info.contractor_name || '-'}</strong>
                | پروژه: <strong>${info.project_name || '-'}</strong>
            `;
        } else {
            contractHint.style.display = 'none';
        }
    } catch (e) {
        contractHint.style.display = 'none';
    }
}, 500);
});

// ═══════════════════════════════════════════════════════════
// ★ جستجوی رفرنس (با کلیک روی دکمه)
// ═══════════════════════════════════════════════════════════
const senderRefInput = document.getElementById('sender_ref_no');
const autoInput = document.getElementById('automation_number');
const searchBtn = document.getElementById('btn_search_ref');

async function searchReferences() {
const references = collectReferences();
const sender_ref_no = senderRefInput.value.trim();
const contract_number = contractInput.value.trim();
const automation_number = autoInput.value.trim();
const contractor_id = contractorSelect.value;
const project_id = projectSelect.value;

// ★ اگر هیچ رفرنسی وارد نشده → هشدار
if (references.length === 0) {
    const emptyDiv = document.getElementById('wp_suggestions_empty');
    emptyDiv.style.display = 'block';
    emptyDiv.innerHTML = `
        <i class="fa-solid fa-exclamation-triangle text-warning"></i>
        لطفاً ابتدا حداقل یک رفرنس وارد کنید و سپس روی «جستجوی رفرنس» کلیک کنید.
    `;
    document.getElementById('wp_suggestions_list').innerHTML = '';
    document.getElementById('wp_toolbar').style.display = 'none';
    return;
}

// ★ غیرفعال کردن دکمه در حین جستجو
searchBtn.disabled = true;
searchBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> در حال جستجو...';

try {
    const res = await fetch('/work-package/suggest-wps', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            references: references,
            sender_ref_no: sender_ref_no || null,
            contract_number: contract_number || null,
            automation_number: automation_number || null,
            contractor_id: contractor_id !== "0" ? parseInt(contractor_id) : null,
            project_id: project_id !== "0" ? parseInt(project_id) : null,
        }),
    });
    const data = await res.json();
    renderWpSuggestions(data.suggestions || []);
} catch (e) {
    const emptyDiv = document.getElementById('wp_suggestions_empty');
    emptyDiv.style.display = 'block';
    emptyDiv.innerHTML = `<i class="fa-solid fa-exclamation-triangle text-danger"></i> خطا: ${e.message}`;
    document.getElementById('wp_suggestions_list').innerHTML = '';
} finally {
    searchBtn.disabled = false;
    searchBtn.innerHTML = '<i class="fa-solid fa-magnifying-glass"></i> جستجوی رفرنس';
}
}

// ═══════════════════════════════════════════════════════════
// ★ رندر کارت‌های WP
// ═══════════════════════════════════════════════════════════
function renderWpSuggestions(suggestions) {
const emptyDiv = document.getElementById('wp_suggestions_empty');
const listDiv = document.getElementById('wp_suggestions_list');
const toolbar = document.getElementById('wp_toolbar');

if (!suggestions.length) {
    emptyDiv.style.display = 'block';
    emptyDiv.innerHTML = `
        <i class="fa-solid fa-info-circle"></i>
        با این رفرنس، هیچ پکیج کاری مرتبطی یافت نشد. سند به‌عنوان یک پکیج کاری جدید ثبت می‌شود.
    `;
    listDiv.innerHTML = '';
    toolbar.style.display = 'none';
    return;
}

emptyDiv.style.display = 'none';
toolbar.style.display = 'flex';

let html = '';
for (let i = 0; i < suggestions.length; i++) {
    const s = suggestions[i];

    let matchBadge = '';
    if (s.match_source === 'sender_ref+contract') {
        matchBadge = '<span class="badge bg-success ms-2" style="font-size:0.7rem;">سند مرجع + تطابق قرارداد</span>';
    } else if (s.match_source === 'reference+contract') {
        matchBadge = '<span class="badge bg-success ms-2" style="font-size:0.7rem;">تطابق دقیق</span>';
    } else if (s.match_source === 'sender_ref') {
        matchBadge = '<span class="badge bg-info ms-2" style="font-size:0.7rem;">سند مرجع</span>';
    } else if (s.match_source === 'reference') {
        matchBadge = '<span class="badge bg-info ms-2" style="font-size:0.7rem;">همان رفرنس</span>';
    }

    // ★ نمایش رفرنس‌های منطبق (اگر در پاسخ باشد)
    let refMatchHtml = '';
    if (s.matching_references && s.matching_references.length > 0) {
        refMatchHtml = `<div class="wp-ref-match">
            <i class="fa-solid fa-link"></i>
            <strong>شماره نامه‌های منطبق:</strong>
            ${s.matching_references.map(r => `<code>${escapeHtml(r)}</code>`).join(', ')}
        </div>`;
    }

    html += `<div class="wp-suggestion-card" onclick="toggleWpCard(this)">
        <div class="d-flex align-items-start gap-3">
            <input type="checkbox" name="selected_wps[]" value="${s.work_package_code}"
                   onclick="event.stopPropagation(); this.parentElement.parentElement.classList.toggle('selected', this.checked); updateSelectedCount();">
            <div style="flex:1;">
                <div class="d-flex justify-content-between align-items-center flex-wrap gap-2">
                    <div>
                        <span class="wp-code">${s.work_package_code}</span>
                        <span class="badge bg-secondary ms-2">${s.doc_count} سند</span>
                        ${matchBadge}
                    </div>
                    <small class="text-muted">آخرین DFC: ${s.sample_dfc}</small>
                </div>
                <div class="mt-2" style="font-size: 0.88rem; color: #4a5568;">
                    <strong>موضوع:</strong> ${escapeHtml(s.sample_subject || '-')}
                </div>
                ${refMatchHtml}
            </div>
        </div>
    </div>`;
}
listDiv.innerHTML = html;
updateSelectedCount();
}

function toggleWpCard(cardEl) {
const checkbox = cardEl.querySelector('input[type=checkbox]');
checkbox.checked = !checkbox.checked;
cardEl.classList.toggle('selected', checkbox.checked);
updateSelectedCount();
}

// ═══════════════════════════════════════════════════════════
// ★ انتخاب همه / لغو انتخاب همه
// ═══════════════════════════════════════════════════════════
function selectAllWps() {
const cards = document.querySelectorAll('#wp_suggestions_list .wp-suggestion-card');
cards.forEach(card => {
    const checkbox = card.querySelector('input[type=checkbox]');
    if (checkbox) {
        checkbox.checked = true;
        card.classList.add('selected');
    }
});
updateSelectedCount();
}

function selectNoneWps() {
const cards = document.querySelectorAll('#wp_suggestions_list .wp-suggestion-card');
cards.forEach(card => {
    const checkbox = card.querySelector('input[type=checkbox]');
    if (checkbox) {
        checkbox.checked = false;
        card.classList.remove('selected');
    }
});
updateSelectedCount();
}

function updateSelectedCount() {
const selected = document.querySelectorAll('#wp_suggestions_list input[type=checkbox]:checked');
const countEl = document.getElementById('wp_selected_count');
if (countEl) {
    countEl.textContent = selected.length;
}
}

function escapeHtml(s) {
if (!s) return '';
return String(s).replace(/[&<>"']/g, c => ({
    '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
}[c]));
}

// ═══════════════════════════════════════════════════════════
// ★ تغییرات ورودی‌ها (فقط قرارداد → پر کردن خودکار)
// ═══════════════════════════════════════════════════════════
[senderRefInput, autoInput].forEach(el => {
if (el) el.addEventListener('input', () => {
    // فقط پاک کردن نتایج قدیمی، نه جستجوی خودکار
    // (کاربر باید روی دکمه کلیک کند)
});
});

// ═══════════════════════════════════════════════════════════
// ★ انتخاب سند والد (زنجیره‌ی پاسخ)
// ═══════════════════════════════════════════════════════════
let _replyTimer = null;
let _replySelected = null;

function _esc(s) {
    if (!s) return '';
    return String(s).replace(/[&<>"']/g, c => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
}

function clearReplyTarget() {
    _replySelected = null;
    const hidden = document.getElementById('response_to_id');
    if (hidden) hidden.value = '';
    const box = document.getElementById('reply_selected');
    if (box) box.style.display = 'none';
    const wrap = document.getElementById('reply_search_wrap');
    if (wrap) wrap.style.display = '';
    const results = document.getElementById('reply_search_results');
    if (results) { results.style.display = 'none'; results.innerHTML = ''; }
}

function selectReplyTarget(item) {
    _replySelected = item;
    const hidden = document.getElementById('response_to_id');
    if (hidden) hidden.value = item.id;

    const codeEl = document.getElementById('reply_selected_code');
    const subjEl = document.getElementById('reply_selected_subject');
    if (codeEl) codeEl.textContent = item.dfc_code || '';
    if (subjEl) subjEl.textContent = item.subject || '';

    const box = document.getElementById('reply_selected');
    if (box) box.style.display = 'flex';
    const wrap = document.getElementById('reply_search_wrap');
    if (wrap) wrap.style.display = 'none';
    const results = document.getElementById('reply_search_results');
    if (results) { results.style.display = 'none'; results.innerHTML = ''; }
}

function _renderReplyResults(items) {
    const results = document.getElementById('reply_search_results');
    if (!results) return;

    if (!items.length) {
        results.innerHTML = '<div class="reply-empty">سندی یافت نشد.</div>';
        results.style.display = 'block';
        return;
    }

    results.innerHTML = items.map((it, i) => `
        <button type="button" class="reply-result-item" data-idx="${i}">
            <span class="reply-result-code">${_esc(it.dfc_code)}</span>
            <span class="reply-result-subject">${_esc(it.subject || '—')}</span>
            <span class="reply-result-meta">
                ${_esc(it.work_package_code || '')} · ${_esc(it.stage || '')}
            </span>
        </button>
    `).join('');

    results.querySelectorAll('.reply-result-item').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = parseInt(btn.dataset.idx, 10);
            if (!Number.isNaN(idx) && items[idx]) selectReplyTarget(items[idx]);
        });
    });

    results.style.display = 'block';
    results._items = items;
}

document.addEventListener('DOMContentLoaded', () => {
    // ★ پیش‌پرکردن هدف پاسخ از page-data (دکمه‌ی «ثبت پاسخ» در صفحه‌ی سند)
    const pageData = (() => {
        const el = document.getElementById('page-data');
        if (!el) return {};
        try { return JSON.parse(el.textContent) || {}; } catch (e) { return {}; }
    })();
    if (pageData.replyTo) selectReplyTarget(pageData.replyTo);

    const input = document.getElementById('reply_search_input');
    if (!input) return;

    input.addEventListener('input', function () {
        const q = this.value.trim();
        clearTimeout(_replyTimer);
        const results = document.getElementById('reply_search_results');

        if (q.length < 2) {
            if (results) { results.style.display = 'none'; results.innerHTML = ''; }
            return;
        }

        _replyTimer = setTimeout(async () => {
            try {
                const res = await fetch('/work-package/search', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ q }),
                });
                const data = await res.json();
                _renderReplyResults((data && data.results) || []);
            } catch (e) {
                if (results) {
                    results.innerHTML = '<div class="reply-empty text-danger">خطا در جستجو.</div>';
                    results.style.display = 'block';
                }
            }
        }, 320);
    });

    // بستن نتایج با کلیک بیرون
    document.addEventListener('click', (ev) => {
        const results = document.getElementById('reply_search_results');
        if (!results) return;
        if (!results.contains(ev.target) && ev.target !== input) {
            results.style.display = 'none';
        }
    });
});

// ═══════════════════════════════════════════════════════════
// ★ گروه/زیرگروه + پیش‌نمایش مهلت پاسخ (SLA)
// ═══════════════════════════════════════════════════════════
(function initTaxonomy() {
    const groupSelect = document.getElementById('group_select');
    const subgroupSelect = document.getElementById('subgroup_select');
    const slaBox = document.getElementById('sla_preview');
    const slaText = document.getElementById('sla_preview_text');
    const dateLetter = document.getElementById('date_letter');

    if (!groupSelect || !subgroupSelect) return;

    const pageData = (() => {
        const el = document.getElementById('page-data');
        if (!el) return {};
        try { return JSON.parse(el.textContent) || {}; } catch (e) { return {}; }
    })();

    async function loadSubgroups(groupId, selected) {
        subgroupSelect.innerHTML = '<option value="0">در حال بارگذاری...</option>';
        if (!groupId || groupId === '0') {
            subgroupSelect.innerHTML = '<option value="0">— انتخاب کنید —</option>';
            return;
        }
        try {
            const res = await fetch(`/search/api/subgroups?group_id=${encodeURIComponent(groupId)}`);
            const data = await res.json();
            const items = data.subgroups || data.results || data.items || [];
            subgroupSelect.innerHTML = '<option value="0">— انتخاب کنید —</option>';
            items.forEach((sg) => {
                const opt = document.createElement('option');
                opt.value = sg.id;
                opt.textContent = sg.title;
                if (selected && String(selected) === String(sg.id)) opt.selected = true;
                subgroupSelect.appendChild(opt);
            });
        } catch (e) {
            subgroupSelect.innerHTML = '<option value="0">خطا در بارگذاری</option>';
        }
    }

    async function refreshSla() {
        if (!slaBox || !slaText) return;
        const groupId = groupSelect.value;
        if (!groupId || groupId === '0') {
            slaText.textContent = 'برای مشاهده‌ی مهلت پاسخ، گروه سند را انتخاب کنید.';
            slaBox.classList.remove('is-ok', 'is-warn');
            return;
        }
        slaBox.classList.add('is-ok');
        slaText.textContent = 'در حال محاسبه‌ی مهلت پاسخ...';
        try {
            const res = await fetch('/work-package/preview-sla', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    group_id: parseInt(groupId, 10),
                    subgroup_id: subgroupSelect.value !== '0'
                        ? parseInt(subgroupSelect.value, 10) : null,
                    start_date: (dateLetter && dateLetter.value.trim()) || null,
                }),
            });
            const data = await res.json();
            if (data && data.ok) {
                const due = data.response_due_date_jalali || data.response_due_date || '—';
                const start = data.start_date_jalali || '—';
                slaText.innerHTML =
                    'مهلت پاسخ بر اساس <strong>' + (data.sla_source || 'گروه سند') + '</strong>: ' +
                    '<strong>' + data.sla_days + ' روز کاری</strong> — ' +
                    'شروع: <strong>' + start + '</strong> — ' +
                    'مهلت: <strong>' + due + '</strong>';
            } else {
                slaText.textContent = (data && data.error) || 'محاسبه‌ی مهلت ناموفق بود.';
                slaBox.classList.remove('is-ok');
                slaBox.classList.add('is-warn');
            }
        } catch (e) {
            slaText.textContent = 'خطا در محاسبه‌ی مهلت پاسخ.';
        }
    }

    groupSelect.addEventListener('change', function () {
        loadSubgroups(this.value, null);
        refreshSla();
    });
    subgroupSelect.addEventListener('change', refreshSla);
    if (dateLetter) dateLetter.addEventListener('change', refreshSla);

    if (groupSelect.value && groupSelect.value !== '0') {
        loadSubgroups(groupSelect.value, pageData.selectedSubgroup);
    }
})();

// ═══════════════════════════════════════════════════════════
// ★ لیست فایل‌های انتخاب‌شده برای اسکن
// ═══════════════════════════════════════════════════════════
(function initUpload() {
    const input = document.getElementById('scan_input');
    const zone = document.getElementById('upload_zone');
    const list = document.getElementById('upload_list');
    if (!input || !list) return;

    function humanSize(bytes) {
        if (!bytes) return '۰';
        const units = ['بایت', 'کیلوبایت', 'مگابایت', 'گیگابایت'];
        let i = 0;
        let n = bytes;
        while (n >= 1024 && i < units.length - 1) { n /= 1024; i += 1; }
        return (Math.round(n * 10) / 10) + ' ' + units[i];
    }

    function render() {
        const files = Array.from(input.files || []);
        if (!files.length) {
            list.innerHTML = '';
            if (zone) zone.classList.remove('is-filled');
            return;
        }
        if (zone) zone.classList.add('is-filled');
        list.innerHTML = files.map((f, i) => `
            <div class="upload-item">
                <i class="fa-solid fa-file-lines"></i>
                <span class="upload-name">${f.name.replace(/</g, '&lt;')}</span>
                <span class="upload-size">${humanSize(f.size)}</span>
                <button type="button" class="upload-remove" data-idx="${i}" title="حذف">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>
        `).join('');
        list.querySelectorAll('.upload-remove').forEach((btn) => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.dataset.idx, 10);
                const remaining = Array.from(input.files || []).filter((_, j) => j !== idx);
                const dt = new DataTransfer();
                remaining.forEach((f) => dt.items.add(f));
                input.files = dt.files;
                render();
            });
        });
    }

    input.addEventListener('change', render);

    if (zone) {
        ['dragenter', 'dragover'].forEach((ev) => {
            zone.addEventListener(ev, (e) => {
                e.preventDefault();
                zone.classList.add('is-dragover');
            });
        });
        ['dragleave', 'drop'].forEach((ev) => {
            zone.addEventListener(ev, (e) => {
                e.preventDefault();
                zone.classList.remove('is-dragover');
            });
        });
        zone.addEventListener('drop', (e) => {
            const dropped = e.dataTransfer && e.dataTransfer.files;
            if (!dropped || !dropped.length) return;
            const dt = new DataTransfer();
            Array.from(input.files || []).forEach((f) => dt.items.add(f));
            Array.from(dropped).forEach((f) => dt.items.add(f));
            input.files = dt.files;
            render();
        });
    }
})();

// ═══════════════════════════════════════════════════════════
// ★ فعال/غیرفعال کردن فیلدهای مکاتبه + وضعیت ارسال
// ═══════════════════════════════════════════════════════════
(function initCorrToggle() {
    const toggle = document.getElementById('corr_toggle');
    const submitBtn = document.getElementById('btn_submit');
    const form = document.getElementById('new-package-form');
    if (!toggle) return;

    const dependent = [
        document.getElementById('corr_kind_select'),
        document.getElementById('party_type_select'),
        document.getElementById('channel_select'),
    ].filter(Boolean);

    function sync() {
        dependent.forEach((el) => { el.disabled = !toggle.checked; });
    }
    toggle.addEventListener('change', sync);
    sync();

    if (form && submitBtn) {
        form.addEventListener('submit', () => {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> در حال ثبت...';
        });
    }
})();
