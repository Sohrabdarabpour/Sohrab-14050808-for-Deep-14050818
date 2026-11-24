/* ═══════════════════════════════════════════════════════════════
   اسکریپت استخراج‌شده از templates/inbox/inbox.html
   رفتار عیناً حفظ شده است — فقط از قالب جدا شد.
   ═══════════════════════════════════════════════════════════════ */

function postJSON(url, body) {
return fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body || {}),
}).then(r => r.json());
}

async function doAction(assignmentId, action, type) {
let url;
if (type === 'package') {
    url = `/work-package/assignments/${assignmentId}/${action}`;
} else {
    url = `/documents/assignments/${assignmentId}/${action}`;
}
try {
    const data = await postJSON(url, {});
    if (!data.ok) throw new Error(data.message || data.error || 'خطا');
    location.reload();
} catch (e) {
    alert('خطا: ' + e.message);
}
}
