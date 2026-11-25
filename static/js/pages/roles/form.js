/* صفحه‌ی تعریف/ویرایش نقش — شمارش مجوزها و کنترل گروهی */
(function () {
    'use strict';

    var form = document.getElementById('roleForm');
    if (!form) { return; }

    var checks = Array.prototype.slice.call(
        form.querySelectorAll('.rl-perm-check')
    );
    var groupChecks = Array.prototype.slice.call(
        form.querySelectorAll('.rl-group-check')
    );
    var countEl = document.getElementById('permCount');
    var barEl = document.getElementById('permBar');
    var total = checks.length;

    function toFa(n) {
        return String(n).replace(/\d/g, function (d) {
            return '۰۱۲۳۴۵۶۷۸۹'[Number(d)];
        });
    }

    function refresh() {
        var n = checks.filter(function (c) { return c.checked; }).length;
        if (countEl) { countEl.textContent = toFa(n); }
        if (barEl) {
            barEl.style.width = (total ? (n / total) * 100 : 0) + '%';
        }
        groupChecks.forEach(function (gc) {
            var group = gc.dataset.group;
            var items = checks.filter(function (c) {
                return c.dataset.group === group;
            });
            var on = items.filter(function (c) { return c.checked; }).length;
            gc.checked = on === items.length && items.length > 0;
            gc.indeterminate = on > 0 && on < items.length;
        });
    }

    groupChecks.forEach(function (gc) {
        gc.addEventListener('change', function () {
            var group = gc.dataset.group;
            checks.forEach(function (c) {
                if (c.dataset.group === group) { c.checked = gc.checked; }
            });
            refresh();
        });
    });

    checks.forEach(function (c) {
        c.addEventListener('change', refresh);
    });

    var selAll = document.getElementById('selectAllPerms');
    if (selAll) {
        selAll.addEventListener('click', function () {
            checks.forEach(function (c) { c.checked = true; });
            refresh();
        });
    }

    var clrAll = document.getElementById('clearAllPerms');
    if (clrAll) {
        clrAll.addEventListener('click', function () {
            checks.forEach(function (c) { c.checked = false; });
            refresh();
        });
    }

    var colorInput = document.getElementById('color');
    var colorPreview = document.getElementById('colorPreview');
    if (colorInput && colorPreview) {
        colorInput.addEventListener('input', function () {
            colorPreview.textContent = colorInput.value;
        });
    }

    refresh();
    initPages();

    /* ================= صفحات قابل مشاهده ================= */
    function initPages() {
        var pageChecks = Array.prototype.slice.call(
            form.querySelectorAll('.rl-page-check')
        );
        if (!pageChecks.length) { return; }

        var pageGroups = Array.prototype.slice.call(
            form.querySelectorAll('.rl-page-group-check')
        );
        var pageCountEl = document.getElementById('pageCount');
        var pageBarEl = document.getElementById('pageBar');
        var pageTotal = pageChecks.length;

        function refreshPages() {
            var n = pageChecks.filter(function (c) { return c.checked; }).length;
            if (pageCountEl) { pageCountEl.textContent = toFa(n); }
            if (pageBarEl) {
                pageBarEl.style.width =
                    (pageTotal ? (n / pageTotal) * 100 : 0) + '%';
            }

            pageGroups.forEach(function (gc) {
                var group = gc.dataset.group;
                var items = pageChecks.filter(function (c) {
                    return c.dataset.group === group;
                });
                var on = items.filter(function (c) { return c.checked; }).length;
                gc.checked = on === items.length && items.length > 0;
                gc.indeterminate = on > 0 && on < items.length;

                var badge = form.querySelector(
                    '[data-count-for="' + group + '"]'
                );
                if (badge) {
                    badge.textContent = toFa(on) + '/' + toFa(items.length);
                }
            });
        }

        pageGroups.forEach(function (gc) {
            gc.addEventListener('change', function () {
                var group = gc.dataset.group;
                pageChecks.forEach(function (c) {
                    if (c.dataset.group === group) { c.checked = gc.checked; }
                });
                refreshPages();
            });
        });

        pageChecks.forEach(function (c) {
            c.addEventListener('change', refreshPages);
        });

        var pageSelAll = document.getElementById('selectAllPages');
        if (pageSelAll) {
            pageSelAll.addEventListener('click', function () {
                pageChecks.forEach(function (c) { c.checked = true; });
                refreshPages();
            });
        }

        var pageClrAll = document.getElementById('clearAllPages');
        if (pageClrAll) {
            pageClrAll.addEventListener('click', function () {
                pageChecks.forEach(function (c) {
                    if (!c.disabled) { c.checked = false; }
                });
                refreshPages();
            });
        }

        refreshPages();
    }
})();
