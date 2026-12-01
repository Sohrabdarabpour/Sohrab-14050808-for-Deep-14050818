/* ═══════════════════════════════════════════════════════════════
   مدیریت مراحل سند — منطق صفحه
   ═══════════════════════════════════════════════════════════════ */
(function () {
    'use strict';

    const table = document.getElementById('stages-table');
    if (!table) return;

    const stageModal = document.getElementById('stage-modal');
    const transModal = document.getElementById('trans-modal');
    const stageForm = document.getElementById('stage-form');
    const transForm = document.getElementById('trans-form');

    const fId = document.getElementById('f-id');
    const fLabel = document.getElementById('f-label');
    const fCode = document.getElementById('f-code');
    const fBadge = document.getElementById('f-badge');
    const fIcon = document.getElementById('f-icon');
    const fIconPreview = document.getElementById('f-icon-preview');
    const fSla = document.getElementById('f-sla');
    const fOpen = document.getElementById('f-open');
    const fDesc = document.getElementById('f-desc');
    const modalTitle = document.getElementById('stage-modal-title');

    // ── کمک‌کننده‌ها ──
    function openModal(el) { if (el) el.hidden = false; }
    function closeModal(el) { if (el) el.hidden = true; }

    function resetStageForm() {
        stageForm.reset();
        fId.value = '';
        fBadge.value = 'secondary';
        fIcon.value = 'fa-circle';
        fIconPreview.className = 'fa-solid fa-circle';
        fCode.readOnly = false;
    }

    // ── افزودن ──
    const btnAdd = document.getElementById('btn-add-stage');
    if (btnAdd) {
        btnAdd.addEventListener('click', function () {
            resetStageForm();
            modalTitle.textContent = 'مرحله‌ی جدید';
            openModal(stageModal);
            fLabel.focus();
        });
    }

    // ── ویرایش ──
    table.querySelectorAll('.js-edit-stage').forEach(function (btn) {
        btn.addEventListener('click', function () {
            let data;
            try { data = JSON.parse(btn.dataset.json); } catch (e) { return; }
            resetStageForm();
            modalTitle.textContent = 'ویرایش مرحله — ' + data.label;
            fId.value = data.id;
            fLabel.value = data.label || '';
            fCode.value = data.code || '';
            fCode.readOnly = true;
            fBadge.value = data.badge || 'secondary';
            fIcon.value = data.icon || 'fa-circle';
            fSla.value = data.sla_days === '' || data.sla_days === null ? '' : data.sla_days;
            fOpen.value = String(data.is_open);
            if (data.is_protected) fOpen.disabled = true; else fOpen.disabled = false;
            fDesc.value = data.description || '';
            fIconPreview.className = 'fa-solid ' + (data.icon || 'fa-circle');
            openModal(stageModal);
            fLabel.focus();
        });
    });

    // ── پیش‌نمایش آیکون ──
    if (fIcon) {
        fIcon.addEventListener('input', function () {
            fIconPreview.className = 'fa-solid ' + (fIcon.value.trim() || 'fa-circle');
        });
    }

    // ── گراف انتقال ──
    table.querySelectorAll('.js-edit-transitions').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const code = btn.dataset.code;
            let targets = [];
            try { targets = JSON.parse(btn.dataset.targets || '[]'); } catch (e) { targets = []; }

            document.getElementById('t-from').value = code;
            document.getElementById('trans-from-label').textContent = btn.dataset.label || code;

            transForm.querySelectorAll('input[name="targets"]').forEach(function (cb) {
                cb.checked = targets.indexOf(cb.value) !== -1;
            });
            openModal(transModal);
        });
    });

    // ── فعال/غیرفعال ──
    table.querySelectorAll('.js-toggle-stage').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const id = btn.dataset.id;
            const isActive = btn.dataset.active === '1';
            const url = '/work-package/stages/' + id + '/toggle';
            postForm(url, { is_active: isActive ? '0' : '1' }, btn);
        });
    });

    // ── حذف ──
    table.querySelectorAll('.js-delete-stage').forEach(function (btn) {
        btn.addEventListener('click', function () {
            const id = btn.dataset.id;
            const label = btn.dataset.label;
            const usage = parseInt(btn.dataset.usage || '0', 10);
            let msg = 'مرحله‌ی «' + label + '» حذف شود؟';
            if (usage > 0) {
                msg += '\n\n' + usage + ' سند در این مرحله است؛ مرحله غیرفعال می‌شود و سابقه حفظ می‌گردد.';
            }
            if (!confirm(msg)) return;
            postForm('/work-package/stages/' + id + '/delete', {}, btn);
        });
    });

    // ── جابه‌جایی ترتیب ──
    function collectIds() {
        return Array.from(table.querySelectorAll('tbody tr'))
            .map(function (tr) { return tr.dataset.stageId; });
    }

    function moveRow(row, direction) {
        if (direction < 0) {
            const prev = row.previousElementSibling;
            if (prev) row.parentNode.insertBefore(row, prev);
        } else {
            const next = row.nextElementSibling;
            if (next) row.parentNode.insertBefore(next, row);
        }
    }

    table.querySelectorAll('.js-move-up').forEach(function (btn) {
        btn.addEventListener('click', function () {
            moveRow(btn.closest('tr'), -1);
            persistOrder();
        });
    });

    table.querySelectorAll('.js-move-down').forEach(function (btn) {
        btn.addEventListener('click', function () {
            moveRow(btn.closest('tr'), 1);
            persistOrder();
        });
    });

    let orderTimer = null;
    function persistOrder() {
        clearTimeout(orderTimer);
        orderTimer = setTimeout(function () {
            const ids = collectIds();
            fetch('/work-package/stages/reorder', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ ordered_ids: ids })
            }).then(function () {
                window.location.reload();
            }).catch(function () {
                window.location.reload();
            });
        }, 120);
    }

    // ── ارسال فرم با fetch و بازخوانی صفحه ──
    function postForm(url, data, btn) {
        const body = new URLSearchParams(data);
        const token = document.querySelector('input[name="csrf_token"]');
        if (token) body.append('csrf_token', token.value);
        if (btn) btn.disabled = true;

        fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            credentials: 'same-origin',
            body: body.toString()
        }).then(function (r) { return r.json().catch(function () { return { ok: r.ok }; }); })
          .then(function (res) {
              if (res && res.ok === false && res.error) alert(res.error);
              window.location.reload();
          })
          .catch(function () { window.location.reload(); });
    }

    // ── بستن مودال‌ها ──
    document.querySelectorAll('.js-close-modal').forEach(function (btn) {
        btn.addEventListener('click', function () {
            closeModal(stageModal);
            closeModal(transModal);
        });
    });

    document.querySelectorAll('.wps-modal').forEach(function (m) {
        m.addEventListener('click', function (e) {
            if (e.target === m) closeModal(m);
        });
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
            closeModal(stageModal);
            closeModal(transModal);
        }
    });

    // ── ارسال فرم‌ها به صورت معمولی (بدون AJAX) که ساده و پایدار است ──
    if (stageForm) {
        stageForm.addEventListener('submit', function () { /* native post */ });
    }
    if (transForm) {
        transForm.addEventListener('submit', function () { /* native post */ });
    }
})();
