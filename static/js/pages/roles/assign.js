/* صفحه‌ی تخصیص نقش — مودال تخصیص هر کاربر و شمارش انتخاب گروهی */
(function () {
    'use strict';

    function toFa(n) {
        return String(n).replace(/\d/g, function (d) {
            return '۰۱۲۳۴۵۶۷۸۹'[Number(d)];
        });
    }

    /* ============================================
       مودال تخصیص نقش یک کاربر
       ============================================ */
    var modal = document.getElementById('assignModal');
    var modalForm = document.getElementById('assignModalForm');
    var modalUser = document.getElementById('assignModalUser');
    var modalRoles = document.getElementById('assignModalRoles');
    var modalPrimary = document.getElementById('assignModalPrimary');

    function openModal(btn) {
        if (!modal || !modalForm) { return; }

        var userId = btn.dataset.assignUser;
        modalForm.action = '/roles/assign/' + userId;
        if (modalUser) { modalUser.textContent = btn.dataset.assignName || '—'; }

        var active = (btn.dataset.assignRoles || '')
            .split(',')
            .filter(function (s) { return s !== ''; });

        var primary = btn.dataset.assignPrimary || '';

        if (modalRoles) {
            modalRoles.querySelectorAll('.rl-assign-item').forEach(function (item) {
                var id = item.dataset.roleId;
                var cb = item.querySelector('input[type="checkbox"]');
                if (cb) { cb.checked = active.indexOf(id) !== -1; }
            });
        }
        if (modalPrimary) { modalPrimary.value = primary; }

        modal.removeAttribute('hidden');
        document.body.classList.add('rl-modal-open');
    }

    function closeModal() {
        if (!modal) { return; }
        modal.setAttribute('hidden', '');
        document.body.classList.remove('rl-modal-open');
    }

    document.querySelectorAll('[data-assign-user]').forEach(function (btn) {
        btn.addEventListener('click', function () { openModal(btn); });
    });

    document.querySelectorAll('[data-modal-close]').forEach(function (el) {
        el.addEventListener('click', closeModal);
    });

    document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { closeModal(); }
    });

    /* ---- انتخاب نقش اصلی فقط از میان نقش‌های انتخاب‌شده ---- */
    function syncPrimaryOptions() {
        if (!modalRoles || !modalPrimary) { return; }
        var checked = [];
        modalRoles.querySelectorAll('.rl-assign-item').forEach(function (item) {
            var cb = item.querySelector('input[type="checkbox"]');
            if (cb && cb.checked) { checked.push(item.dataset.roleId); }
        });
        Array.prototype.forEach.call(modalPrimary.options, function (opt) {
            if (!opt.value) { return; }
            var enabled = checked.indexOf(opt.value) !== -1;
            opt.disabled = !enabled;
            if (!enabled && modalPrimary.value === opt.value) {
                modalPrimary.value = '';
            }
        });
    }

    if (modalRoles) {
        modalRoles.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
            cb.addEventListener('change', syncPrimaryOptions);
        });
    }

    /* ============================================
       انتخاب همه کاربران برای تخصیص گروهی
       ============================================ */
    var checkAll = document.getElementById('checkAllUsers');
    var userChecks = Array.prototype.slice.call(
        document.querySelectorAll('.rl-user-check')
    );
    var bulkCount = document.getElementById('bulkCount');

    function refreshBulk() {
        var n = userChecks.filter(function (c) { return c.checked; }).length;
        if (bulkCount) { bulkCount.textContent = toFa(n); }
        if (checkAll) {
            checkAll.checked = n === userChecks.length && userChecks.length > 0;
            checkAll.indeterminate = n > 0 && n < userChecks.length;
        }
    }

    if (checkAll) {
        checkAll.addEventListener('change', function () {
            userChecks.forEach(function (c) { c.checked = checkAll.checked; });
            refreshBulk();
        });
    }

    userChecks.forEach(function (c) {
        c.addEventListener('change', refreshBulk);
    });

    refreshBulk();
})();
