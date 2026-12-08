// Swiss Kinetic Minimalism interactive helpers
document.addEventListener('DOMContentLoaded', () => {
    // 1. Live client-side table search filter (data-table-filter="targetTableId")
    document.querySelectorAll('[data-table-filter]').forEach((input) => {
        const tableId = input.getAttribute('data-table-filter');
        const table = document.getElementById(tableId);
        if (!table) return;

        input.addEventListener('input', () => {
            const q = input.value.trim().toLowerCase();
            const rows = table.querySelectorAll('tbody tr[data-search-row]');
            let visible = 0;

            rows.forEach((row) => {
                const match = !q || row.textContent.toLowerCase().includes(q);
                row.style.display = match ? '' : 'none';
                if (match) visible += 1;
            });

            const emptyFilterRow = table.querySelector('tbody tr[data-empty-filter]');
            if (emptyFilterRow) {
                emptyFilterRow.style.display = (rows.length > 0 && visible === 0) ? '' : 'none';
            }
        });
    });

    // 2. Password visibility toggle on login screen
    document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-toggle-password');
            const input = document.getElementById(targetId);
            if (!input) return;
            const isHidden = input.type === 'password';
            input.type = isHidden ? 'text' : 'password';
            const eyeOpen = btn.querySelector('[data-eye="open"]');
            const eyeOff = btn.querySelector('[data-eye="off"]');
            if (eyeOpen && eyeOff) {
                eyeOpen.classList.toggle('d-none', isHidden);
                eyeOff.classList.toggle('d-none', !isHidden);
            }
        });
    });

    // 3. Auto-dismiss flash alerts gently after 6s (unless pinned)
    document.querySelectorAll('.sw-alert[data-auto-dismiss]').forEach((el) => {
        setTimeout(() => {
            el.style.transition = 'opacity 250ms ease, transform 250ms ease';
            el.style.opacity = '0';
            el.style.transform = 'translateY(-4px)';
            setTimeout(() => el.remove(), 260);
        }, 6000);
    });
});
