/* صفحه‌ی هشدارها — تأیید AJAX یک هشدار.
 *
 * بدون وابستگی خارجی. اگر fetch شکست بخورد، فرم به‌صورت معمولی
 * (POST + redirect) کار می‌کند تا صفحه خراب نشود.
 */
(function () {
    'use strict';

    function updateBadge(count) {
        // نشانگر شمارنده روی آیتم سایدبار
        var badges = document.querySelectorAll('[data-alarm-badge]');
        for (var i = 0; i < badges.length; i++) {
            var el = badges[i];
            if (count > 0) {
                el.textContent = count;
                el.classList.remove('d-none');
            } else {
                el.textContent = '';
                el.classList.add('d-none');
            }
        }
    }

    function markAcked(item, data) {
        item.classList.add('is-acked');

        var badge = item.querySelector('.wpa-badge.is-muted');
        if (!badge) {
            var top = item.querySelector('.wpa-item-top');
            if (top) {
                var badgeEl = document.createElement('span');
                badgeEl.className = 'wpa-badge is-muted';
                badgeEl.innerHTML = '<i class="fa-solid fa-check"></i> تأییدشده';
                top.appendChild(badgeEl);
            }
        }

        var btn = item.querySelector('.js-ack-alarm');
        if (btn) {
            var span = document.createElement('span');
            span.className = 'wpa-item-acked-at';
            span.textContent = data.acked_at || 'همین حالا';
            btn.parentNode.replaceChild(span, btn);
        }
    }

    function ackOne(btn) {
        var url = btn.getAttribute('data-url');
        var item = btn.closest('.wpa-item');
        if (!url || !item) { return; }

        btn.disabled = true;
        btn.classList.add('is-loading');

        fetch(url, {
            method: 'POST',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'Content-Type': 'application/json'
            },
            body: '{}',
            credentials: 'same-origin'
        })
            .then(function (res) {
                if (!res.ok) { throw new Error('HTTP ' + res.status); }
                return res.json();
            })
            .then(function (data) {
                if (!data.ok) { throw new Error('ack failed'); }
                markAcked(item, data);
                updateBadge(data.count);
                refreshEmptyState();
            })
            .catch(function () {
                // بازگشت به رفتار معمولی: ارسال فرم (با توکن CSRF)
                var form = document.createElement('form');
                form.method = 'POST';
                form.action = url;

                var token = document.querySelector('meta[name="csrf-token"]');
                if (token) {
                    var input = document.createElement('input');
                    input.type = 'hidden';
                    input.name = 'csrf_token';
                    input.value = token.getAttribute('content') || '';
                    form.appendChild(input);
                }

                document.body.appendChild(form);
                form.submit();
            })
            .finally(function () {
                btn.disabled = false;
                btn.classList.remove('is-loading');
            });
    }

    function refreshEmptyState() {
        var list = document.querySelector('.wpa-list');
        if (!list) { return; }
        if (list.querySelectorAll('.wpa-item:not(.is-acked)').length === 0) {
            var card = list.parentNode;
            var empty = document.createElement('div');
            empty.className = 'wpa-empty';
            empty.innerHTML =
                '<i class="fa-solid fa-bell-slash"></i>' +
                '<p>هیچ هشدار بازی ندارید. همه‌چیز مرتب است.</p>';
            card.replaceChild(empty, list);
        }
    }

    document.addEventListener('click', function (event) {
        var btn = event.target.closest('.js-ack-alarm');
        if (!btn) { return; }
        event.preventDefault();
        ackOne(btn);
    });
})();
