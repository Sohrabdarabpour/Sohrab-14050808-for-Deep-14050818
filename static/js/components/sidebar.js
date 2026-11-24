/* ═══════════════════════════════════════════════════════════════
   اسکریپت استخراج‌شده از templates/components/sidebar.html
   رفتار عیناً حفظ شده است — فقط از قالب جدا شد.
   ═══════════════════════════════════════════════════════════════ */

(function() {
const input = document.getElementById('sidebarSearchInput');
const results = document.getElementById('sidebarSearchResults');
if (!input || !results) return;

let timer = null;

input.addEventListener('input', function() {
    const query = this.value.trim();
    clearTimeout(timer);
    if (query.length < 2) {
        results.style.display = 'none';
        return;
    }
    timer = setTimeout(async () => {
        try {
            const res = await fetch('/work-package/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ q: query }),
            });
            const data = await res.json();
            renderResults(data.results || []);
        } catch (e) {
            console.error('search error', e);
        }
    }, 300);
});

function escapeHtml(s) {
    if (!s) return '';
    return String(s).replace(/[&<>"']/g, c => ({
        '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
    }[c]));
}

function renderResults(items) {
    if (!items.length) {
        results.innerHTML = '<div class="p-2 text-center small" style="color:rgba(255,255,255,0.5);">نتیجه‌ای یافت نشد.</div>';
        results.style.display = 'block';
        return;
    }
    let html = '';
    for (const item of items) {
        html += `<a href="/work-package/${item.id}" class="sidebar-search-item">
            <div>
                <span class="ssi-code">${escapeHtml(item.dfc_code)}</span>
                <span class="badge bg-light text-dark ms-1" style="font-size:0.65rem;">${escapeHtml(item.stage)}</span>
            </div>
            <div class="ssi-subject">${escapeHtml(item.subject || '-')}</div>
            ${item.sender_ref_no ? `<div class="ssi-meta">شماره نامه: ${escapeHtml(item.sender_ref_no)}</div>` : ''}
        </a>`;
    }
    results.innerHTML = html;
    results.style.display = 'block';
}

// بستن نتایج با کلیک بیرون
document.addEventListener('click', function(e) {
    if (!e.target.closest('.sidebar-search-box')) {
        results.style.display = 'none';
    }
});

// Escape بستن
input.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        this.value = '';
        results.style.display = 'none';
    }
});
})();
