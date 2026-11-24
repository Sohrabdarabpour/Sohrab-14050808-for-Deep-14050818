/* ═══════════════════════════════════════════════════════════════
   منطق صفحه تغییر رمز عبور
   ─ نمایش/مخفی کردن رمز
   ─ بررسی هم‌خوانی رمز جدید با تکرار آن (سمت کلاینت)
   ═══════════════════════════════════════════════════════════════ */
(function () {
    'use strict';

    const form = document.getElementById('changePasswordForm');
    if (!form) return;

    /* ─── ۱. نمایش / مخفی کردن رمز ─────────────────────────── */
    form.querySelectorAll('.cp-toggle').forEach(function (button) {
        button.addEventListener('click', function () {
            const input = document.getElementById(button.dataset.target);
            if (!input) return;

            const isPassword = input.type === 'password';
            input.type = isPassword ? 'text' : 'password';

            const icon = button.querySelector('i');
            if (icon) {
                icon.classList.toggle('fa-eye', !isPassword);
                icon.classList.toggle('fa-eye-slash', isPassword);
            }
            input.focus();
        });
    });

    /* ─── ۲. بررسی هم‌خوانی رمز جدید ───────────────────────── */
    const newInput = document.getElementById('newPasswordInput');
    const confirmInput = document.getElementById('confirmPasswordInput');
    const hint = document.getElementById('cpMatchHint');
    const submitButton = form.querySelector('input[type="submit"]');

    function checkMatch() {
        if (!newInput || !confirmInput || !hint) return;

        const hasValue = confirmInput.value.length > 0;
        const mismatch = hasValue && newInput.value !== confirmInput.value;

        hint.hidden = !mismatch;
        confirmInput.classList.toggle('is-invalid', mismatch);
        if (submitButton) submitButton.disabled = mismatch;
    }

    if (newInput && confirmInput) {
        newInput.addEventListener('input', checkMatch);
        confirmInput.addEventListener('input', checkMatch);
    }

    /* ─── ۳. جلوگیری از ارسال ناهم‌خوان ────────────────────── */
    form.addEventListener('submit', function (event) {
        if (!newInput || !confirmInput) return;
        if (newInput.value !== confirmInput.value) {
            event.preventDefault();
            if (hint) hint.hidden = false;
            confirmInput.focus();
        }
    });
})();
