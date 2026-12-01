/* ═══════════════════════════════════════════════════════════════
   صفحه‌ی «تشخیص موضوع سند»

   سه گام:
   ۱) ارسال شناسه‌ها به /work-package/intake/detect و نمایش نتایج رتبه‌بندی
   ۲) انتخاب موضوع مقصد
   ۳) ثبت نامه‌ی تازه + اسکن‌ها روی همان موضوع
   ═══════════════════════════════════════════════════════════════ */

(function () {
    'use strict';

    const pageData = (() => {
        const el = document.getElementById('page-data');
        if (!el) return {};
        try { return JSON.parse(el.textContent) || {}; } catch (e) { return {}; }
    })();

    const DETECT_URL = pageData.detectUrl || '/work-package/intake/detect';
    const ATTACH_URL = pageData.attachUrl || '/work-package/intake/attach';

    const detectForm = document.getElementById('detect-form');
    const detectBtn = document.getElementById('detect-btn');
    const resultsBody = document.getElementById('results-body');
    const resultsTitle = document.getElementById('results-title');
    const resultsSubtitle = document.getElementById('results-subtitle');

    const attachPanel = document.getElementById('attach-panel');
    const attachForm = document.getElementById('attach-form');
    const attachBtn = document.getElementById('attach-btn');
    const attachTarget = document.getElementById('attach-target');
    const attachLockNote = document.getElementById('attach-lock-note');
    const targetCode = document.getElementById('target-code');
    const targetSubject = document.getElementById('target-subject');
    const targetPackageId = document.getElementById('target-package-id');
    const targetClear = document.getElementById('target-clear');

    const fileInput = document.getElementById('a_files');
    const fileList = document.getElementById('file-list');

    let selected = null;

    // ── کمکی‌ها ────────────────────────────────────────────────
    function esc(value) {
        return String(value == null ? '' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function humanSize(bytes) {
        const n = Number(bytes) || 0;
        if (!n) return '۰';
        const units = ['بایت', 'کیلوبایت', 'مگابایت', 'گیگابایت'];
        let i = 0;
        let v = n;
        while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
        return (Math.round(v * 10) / 10) + ' ' + units[i];
    }

    function alertBox(target, message, kind) {
        if (!target) return;
        const cls = kind === 'ok' ? 'is-ok' : 'is-error';
        const icon = kind === 'ok' ? 'fa-circle-check' : 'fa-circle-exclamation';
        const box = document.createElement('div');
        box.className = 'intake-alert ' + cls;
        box.innerHTML = '<i class="fa-solid ' + icon + '"></i><span>' + esc(message) + '</span>';
        target.appendChild(box);
        return box;
    }

    function clearAlerts() {
        document.querySelectorAll('.intake-alert').forEach((el) => el.remove());
    }

    // ── گام ۱: تشخیص ───────────────────────────────────────────
    function confidenceClass(conf) {
        if (conf === 'high') return 'is-high';
        if (conf === 'medium') return 'is-medium';
        return 'is-low';
    }

    function renderMatches(items, query) {
        if (!items || !items.length) {
            resultsTitle.textContent = 'موضوعی یافت نشد';
            resultsSubtitle.textContent = 'با شناسه‌های دیگری امتحان کنید یا موضوع جدید ثبت کنید.';
            resultsBody.innerHTML = `
                <div class="intake-empty">
                    <i class="fa-solid fa-circle-question"></i>
                    <p>با این شناسه‌ها موضوعی پیدا نشد.</p>
                    <p style="margin-top:6px;">
                        می‌توانید
                        <a href="/work-package/new">موضوع جدید ثبت کنید</a>
                        یا جستجو را ساده‌تر کنید.
                    </p>
                </div>`;
            return;
        }

        resultsTitle.textContent = 'موضوع مرتبط پیدا شد';
        resultsSubtitle.textContent = items.length + ' موضوع بر اساس شناسه‌های واردشده رتبه‌بندی شد.';

        const html = items.map((item, idx) => {
            const reasons = (item.reasons || [])
                .map((r) => {
                    if (r && typeof r === 'object') {
                        const lbl = r.label || r.rule || '';
                        const val = r.value ? ' — ' + r.value : '';
                        return `<span class="ir-reason">${esc(lbl + val)}</span>`;
                    }
                    return `<span class="ir-reason">${esc(r)}</span>`;
                }).join('');
            const badge = item.stage_badge || 'info';
            return `
                <button type="button" class="intake-result" data-idx="${idx}">
                    <span class="ir-score ${confidenceClass(item.confidence)}">${esc(item.score || 0)}</span>
                    <span class="ir-main">
                        <span class="ir-code">${esc(item.dfc_code || '—')}</span>
                        <span class="ir-subject">${esc(item.subject_label || item.subject || '—')}</span>
                        <span class="ir-meta">
                            <span class="ir-stage is-${esc(badge)}">${esc(item.stage_label || '—')}</span>
                            ${item.work_package_code ? '<span class="ir-sep">·</span><span>' + esc(item.work_package_code) + '</span>' : ''}
                            ${item.contractor_name ? '<span class="ir-sep">·</span><span>' + esc(item.contractor_name) + '</span>' : ''}
                            ${item.corr_count ? '<span class="ir-sep">·</span><span>' + esc(item.corr_count) + ' مکاتبه</span>' : ''}
                            ${item.attach_count ? '<span class="ir-sep">·</span><span>' + esc(item.attach_count) + ' پیوست</span>' : ''}
                        </span>
                        ${reasons ? '<span class="ir-reasons">' + reasons + '</span>' : ''}
                    </span>
                    <span class="ir-pick">انتخاب <i class="fa-solid fa-arrow-left"></i></span>
                </button>`;
        }).join('');

        resultsBody.innerHTML = html;
        resultsBody._items = items;

        resultsBody.querySelectorAll('.intake-result').forEach((btn) => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.dataset.idx, 10);
                if (!Number.isNaN(idx) && items[idx]) pickTarget(items[idx]);
            });
        });

        void query;
    }

    async function runDetect(ev) {
        if (ev) ev.preventDefault();
        clearAlerts();

        const payload = {};
        new FormData(detectForm).forEach((value, key) => {
            const v = String(value).trim();
            if (!v || v === '0') return;
            payload[key] = key === 'group_id' ? parseInt(v, 10) : v;
        });

        if (!Object.keys(payload).length) {
            alertBox(resultsBody, 'حداقل یکی از شناسه‌ها را وارد کنید.', 'error');
            return;
        }

        detectBtn.disabled = true;
        detectBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> در حال جستجو...';

        try {
            const res = await fetch(DETECT_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (data && data.ok) {
                renderMatches(data.matches || [], data.query);
            } else {
                alertBox(resultsBody, (data && data.error) || 'جستجو ناموفق بود.', 'error');
            }
        } catch (e) {
            alertBox(resultsBody, 'خطا در ارتباط با سرور.', 'error');
        } finally {
            detectBtn.disabled = false;
            detectBtn.innerHTML = '<i class="fa-solid fa-magnifying-glass"></i> تشخیص موضوع';
        }
    }

    // ── گام ۲: انتخاب موضوع ────────────────────────────────────
    function pickTarget(item) {
        if (!item || !item.id) return;
        selected = item;

        targetPackageId.value = item.id;
        targetCode.textContent = item.dfc_code || '—';
        targetSubject.textContent = item.subject_label || item.subject || '—';

        attachTarget.hidden = false;
        attachLockNote.hidden = true;
        attachForm.hidden = false;
        attachPanel.classList.remove('is-locked');

        // پیش‌پرکردن موضوع نامه از موضوع پرونده
        const subjectInput = document.getElementById('a_subject');
        if (subjectInput && !subjectInput.value.trim()) {
            subjectInput.value = item.subject_label || item.subject || '';
        }

        // برجسته‌سازی کارت انتخاب‌شده
        document.querySelectorAll('.intake-result').forEach((el) => el.classList.remove('is-selected'));
        const all = Array.from(document.querySelectorAll('.intake-result'));
        const hit = all.find((el) => {
            try {
                const d = JSON.parse(el.dataset.package || '{}');
                return String(d.id) === String(item.id);
            } catch (e) { return false; }
        });
        if (hit) hit.classList.add('is-selected');

        attachForm.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function clearTarget() {
        selected = null;
        targetPackageId.value = '';
        targetCode.textContent = '—';
        targetSubject.textContent = '—';
        attachTarget.hidden = true;
        attachLockNote.hidden = false;
        attachForm.hidden = true;
        attachPanel.classList.add('is-locked');
        document.querySelectorAll('.intake-result').forEach((el) => el.classList.remove('is-selected'));
        clearAlerts();
    }

    // ── گام ۳: فایل‌ها ────────────────────────────────────────
    function currentFiles() {
        return Array.from((fileInput && fileInput.files) || []);
    }

    function setFiles(files) {
        const dt = new DataTransfer();
        files.forEach((f) => dt.items.add(f));
        fileInput.files = dt.files;
        renderFiles();
    }

    function renderFiles() {
        const files = currentFiles();
        if (!files.length) {
            fileList.innerHTML = '';
            return;
        }
        fileList.innerHTML = files.map((f, i) => `
            <div class="intake-file">
                <i class="fa-solid fa-file-lines"></i>
                <span class="if-name">${esc(f.name)} · ${humanSize(f.size)}</span>
                <input type="text" class="if-desc" data-idx="${i}"
                       placeholder="توضیح این فایل (اختیاری)">
                <button type="button" class="if-remove" data-idx="${i}" title="حذف">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>`).join('');

        fileList.querySelectorAll('.if-remove').forEach((btn) => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.dataset.idx, 10);
                setFiles(currentFiles().filter((_, j) => j !== idx));
            });
        });
    }

    function collectDescriptions() {
        return Array.from(fileList.querySelectorAll('.if-desc')).map((el) => el.value.trim());
    }

    // ── ارسال نامه ────────────────────────────────────────────
    async function submitAttach(ev) {
        if (ev) ev.preventDefault();
        clearAlerts();

        if (!selected || !targetPackageId.value) {
            alertBox(attachForm, 'ابتدا موضوع مقصد را انتخاب کنید.', 'error');
            return;
        }

        const fd = new FormData();
        fd.append('package_id', targetPackageId.value);

        ['kind', 'direction', 'letter_no', 'letter_date', 'party', 'party_type',
         'channel', 'due_date', 'subject', 'summary', 'body'].forEach((key) => {
            const el = attachForm.querySelector('[name="' + key + '"]');
            if (el && String(el.value).trim()) fd.append(key, String(el.value).trim());
        });

        const files = currentFiles();
        const descriptions = collectDescriptions();
        files.forEach((file, i) => {
            fd.append('attachments[]', file, file.name);
            fd.append('attachment_names[]', file.name);
            fd.append('attachment_descriptions[]', descriptions[i] || '');
        });

        attachBtn.disabled = true;
        attachBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> در حال ثبت...';

        try {
            const res = await fetch(ATTACH_URL, { method: 'POST', body: fd });
            const data = await res.json();

            if (data && data.ok) {
                const box = alertBox(
                    attachForm,
                    'نامه با موفقیت در موضوع ثبت شد' +
                    (data.attachments && data.attachments.length
                        ? ' (' + data.attachments.length + ' فایل پیوست)' : '') +
                    '. در حال انتقال به صفحه‌ی موضوع...',
                    'ok'
                );
                void box;
                setTimeout(() => {
                    window.location.href = data.redirect ||
                        ('/work-package/' + data.package_id);
                }, 900);
            } else {
                alertBox(attachForm, (data && data.error) || 'ثبت نامه ناموفق بود.', 'error');
            }
        } catch (e) {
            alertBox(attachForm, 'خطا در ارتباط با سرور.', 'error');
        } finally {
            attachBtn.disabled = false;
            attachBtn.innerHTML = '<i class="fa-solid fa-paper-plane"></i> ثبت در موضوع';
        }
    }

    // ── اتصال رویدادها ────────────────────────────────────────
    if (detectForm) detectForm.addEventListener('submit', runDetect);

    const resetBtn = document.getElementById('detect-reset');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            clearAlerts();
            resultsTitle.textContent = 'موضوع را انتخاب کنید';
            resultsSubtitle.textContent = 'شناسه‌ها را وارد کنید تا موضوع‌های مشابه پیدا شوند.';
        });
    }

    // کارت‌های «آخرین موضوع‌ها» هم قابل انتخاب‌اند
    document.querySelectorAll('.intake-result[data-package]').forEach((btn) => {
        btn.addEventListener('click', () => {
            try {
                pickTarget(JSON.parse(btn.dataset.package || '{}'));
            } catch (e) { /* ignore */ }
        });
    });

    if (targetClear) targetClear.addEventListener('click', clearTarget);
    if (attachForm) attachForm.addEventListener('submit', submitAttach);

    if (fileInput) {
        fileInput.addEventListener('change', renderFiles);
        const zone = fileInput.closest('.intake-upload');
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
                setFiles(currentFiles().concat(Array.from(dropped)));
            });
        }
    }
})();
