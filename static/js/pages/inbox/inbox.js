/* ═══════════════════════════════════════════════════════════════
   اسکریپت کارتابل — عملیات روی ارجاع‌های پکیج سند.
   دکمه‌ها فقط برای اقدام‌های مجاز رندر می‌شوند (item.actions).
   ═══════════════════════════════════════════════════════════════ */

function postJSON(url, body) {
    return fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.content || '',
        },
        body: JSON.stringify(body || {}),
    }).then(r => r.json());
}

async function doAction(assignmentId, action, payload) {
    try {
        const data = await postJSON(
            `/work-package/assignments/${assignmentId}/${action}`,
            payload || {}
        );
        if (!data.ok) throw new Error(data.message || data.error || 'خطا');
        location.reload();
    } catch (e) {
        alert('خطا: ' + e.message);
    }
}

function doReturn(assignmentId) {
    const reason = prompt('دلیل بازگشت به ارجاع‌دهنده:');
    if (!reason || !reason.trim()) return;
    doAction(assignmentId, 'return', { reason: reason.trim() });
}

function doCancel(assignmentId) {
    if (!confirm('ارجاع لغو شود؟')) return;
    const reason = prompt('دلیل لغو (اختیاری):') || '';
    doAction(assignmentId, 'cancel', { reason: reason.trim() });
}
