/* ═══════════════════════════════════════════════════════════
   فهرست پکیج‌های سند — نمودار خلاصه + عملیات گروهی
   ═══════════════════════════════════════════════════════════ */
(function () {
    "use strict";

    /* ─────────── نمودار توزیع مراحل ─────────── */
    function initChart() {
        var canvas = document.getElementById("wplStageChart");
        if (!canvas || typeof Chart === "undefined") {
            return;
        }

        var raw = canvas.getAttribute("data-chart");
        var rows = [];
        try {
            rows = JSON.parse(raw || "[]");
        } catch (err) {
            return;
        }
        if (!rows.length) {
            return;
        }

        var palette = [
            "#1b698b", "#2f8fb5", "#5aa9c4", "#7bbcd2",
            "#9acbdb", "#b8d9e5", "#6b7780", "#8b96a1",
            "#b4362a", "#d4715f", "#e0a89e"
        ];

        new Chart(canvas, {
            type: "bar",
            data: {
                labels: rows.map(function (r) { return r.label; }),
                datasets: [{
                    label: "تعداد سند",
                    data: rows.map(function (r) { return r.count; }),
                    backgroundColor: rows.map(function (r, i) {
                        return palette[i % palette.length];
                    }),
                    borderRadius: 5,
                    maxBarThickness: 46
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        rtl: true,
                        textDirection: "rtl",
                        callbacks: {
                            label: function (ctx) {
                                return ctx.parsed.y + " سند";
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: {
                            font: { family: "Vazirmatn, Tahoma, sans-serif", size: 11 },
                            color: "#5d6b78"
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0,
                            font: { family: "Vazirmatn, Tahoma, sans-serif", size: 11 },
                            color: "#8b96a1"
                        },
                        grid: { color: "#eef1f5" }
                    }
                },
                onClick: function (evt, elements) {
                    if (!elements || !elements.length) {
                        return;
                    }
                    var item = rows[elements[0].index];
                    if (!item || !item.code) {
                        return;
                    }
                    var url = new URL(window.location.href);
                    url.searchParams.set("stage", item.code);
                    url.searchParams.delete("page");
                    window.location.href = url.toString();
                }
            }
        });
    }

    /* ─────────── انتخاب و عملیات گروهی ─────────── */
    function initBulk() {
        var form = document.getElementById("wplBulkForm");
        if (!form) {
            return;
        }

        var selectAll = document.getElementById("wplSelectAll");
        var counter = document.getElementById("wplBulkCount");
        var bar = document.getElementById("wplBulkBar");
        var buttons = form.querySelectorAll(".wpl-bulk-btn");

        function boxes() {
            return Array.prototype.slice.call(
                form.querySelectorAll(".wpl-row-check")
            );
        }

        var FA_DIGITS = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
        function toFa(n) {
            return String(n).replace(/\d/g, function (d) {
                return FA_DIGITS[+d];
            });
        }

        function refresh() {
            var all = boxes();
            var picked = all.filter(function (b) { return b.checked; });
            if (counter) {
                counter.textContent = toFa(picked.length) + " انتخاب‌شده";
            }
            if (bar) {
                bar.classList.toggle("has-selection", picked.length > 0);
            }
            if (selectAll) {
                selectAll.checked = all.length > 0 && picked.length === all.length;
                selectAll.indeterminate =
                    picked.length > 0 && picked.length < all.length;
            }
            buttons.forEach(function (btn) {
                btn.disabled = picked.length === 0;
            });
        }

        boxes().forEach(function (b) {
            b.addEventListener("change", refresh);
        });

        if (selectAll) {
            selectAll.addEventListener("change", function () {
                boxes().forEach(function (b) {
                    b.checked = selectAll.checked;
                });
                refresh();
            });
        }

        buttons.forEach(function (btn) {
            btn.addEventListener("click", function (evt) {
                var picked = boxes().filter(function (b) { return b.checked; });

                if (!picked.length) {
                    evt.preventDefault();
                    window.alert("هیچ سندی انتخاب نشده است.");
                    return;
                }

                var label = btn.getAttribute("data-label") || "تغییر";
                var question =
                    "آیا از " + label + " " + toFa(picked.length) +
                    " سند انتخاب‌شده مطمئن هستید؟\n\n" +
                    "توجه: فقط اسنادی که وضعیتشان اجازه دهد تغییر می‌کنند؛ " +
                    "بقیه با ذکر دلیل رد می‌شوند.";

                if (!window.confirm(question)) {
                    evt.preventDefault();
                    return;
                }

                buttons.forEach(function (b) { b.disabled = true; });
            });
        });

        refresh();
    }

    document.addEventListener("DOMContentLoaded", function () {
        initChart();
        initBulk();
    });
})();
