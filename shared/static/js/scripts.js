window.addEventListener('DOMContentLoaded', () => {
    // 1. Restore persisted sidebar toggle state on desktop
    if (localStorage.getItem('sb|sidebar-toggle') === 'true' && window.innerWidth >= 992) {
        document.body.classList.add('sb-sidenav-toggled');
    }

    const sidebarToggle = document.body.querySelector('#sidebarToggle');
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', (event) => {
            event.preventDefault();
            document.body.classList.toggle('sb-sidenav-toggled');
            localStorage.setItem('sb|sidebar-toggle', document.body.classList.contains('sb-sidenav-toggled'));
        });
    }

    // 2. Dark Mode Toggle
    const themeToggleBtn = document.getElementById('themeToggleBtn');
    const themeToggleIcon = document.getElementById('themeToggleIcon');

    function syncThemeIcon() {
        if (!themeToggleIcon) return;
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        themeToggleIcon.classList.toggle('fa-sun', isDark);
        themeToggleIcon.classList.toggle('fa-moon', !isDark);
    }

    window.toggleTaskFlowTheme = function () {
        const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
        const next = isDark ? 'light' : 'dark';
        if (next === 'dark') {
            document.documentElement.setAttribute('data-theme', 'dark');
        } else {
            document.documentElement.removeAttribute('data-theme');
        }
        localStorage.setItem('tf-theme', next);
        syncThemeIcon();
        window.dispatchEvent(new CustomEvent('tf:themechange', { detail: { theme: next } }));
    };

    syncThemeIcon();
    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', window.toggleTaskFlowTheme);
    }

    // 3. Password visibility toggles
    document.querySelectorAll('[data-toggle-password]').forEach((btn) => {
        btn.addEventListener('click', () => {
            const targetId = btn.getAttribute('data-toggle-password');
            const input = document.getElementById(targetId);
            if (!input) return;

            const icon = btn.querySelector('i');
            if (input.type === 'password') {
                input.type = 'text';
                if (icon) {
                    icon.classList.remove('fa-eye');
                    icon.classList.add('fa-eye-slash');
                }
            } else {
                input.type = 'password';
                if (icon) {
                    icon.classList.remove('fa-eye-slash');
                    icon.classList.add('fa-eye');
                }
            }
        });
    });

    // 4. Command Palette (Ctrl+K) & Keyboard Shortcuts (N)
    const cmdModalEl = document.getElementById('modalCommandPalette');
    const cmdInput = document.getElementById('cmdPaletteInput');
    const cmdResults = document.getElementById('cmdPaletteResults');
    const openCmdBtn = document.getElementById('openCmdPaletteBtn');

    if (cmdModalEl && cmdInput && cmdResults) {
        let activeIdx = 0;
        let searchTimer = null;

        const quickActions = [
            { label: 'Ir para Dashboard', icon: 'fa-chart-pie', action: () => (window.location.href = '/dashboard/') },
            { label: 'Ir para Espaços de Trabalho', icon: 'fa-table-columns', action: () => (window.location.href = '/workspace/') },
            { label: 'Ir para Meu Perfil', icon: 'fa-user-gear', action: () => (window.location.href = '/profiles/') },
            { label: 'Alternar Tema Claro / Escuro', icon: 'fa-circle-half-stroke', action: () => { window.toggleTaskFlowTheme(); bootstrap.Modal.getInstance(cmdModalEl)?.hide(); } },
        ];

        function escapeHtml(str) {
            return String(str || '')
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;');
        }

        function setActiveItem(idx) {
            const items = cmdResults.querySelectorAll('.tf-cmd-item');
            if (!items.length) return;
            activeIdx = ((idx % items.length) + items.length) % items.length;
            items.forEach((el, i) => el.classList.toggle('active', i === activeIdx));
            items[activeIdx].scrollIntoView({ block: 'nearest' });
        }

        function renderCommandResults(data, query) {
            let html = '';
            const q = (query || '').toLowerCase();

            if (data.workspaces && data.workspaces.length) {
                html += '<div class="tf-cmd-group-label">Espaços de Trabalho</div>';
                data.workspaces.forEach((ws) => {
                    html += `<a class="tf-cmd-item" href="${escapeHtml(ws.url)}">
                        <span><i class="fa-solid fa-briefcase me-2 opacity-75"></i>${escapeHtml(ws.title)}</span>
                        <span class="small text-muted">Abrir Kanban</span>
                    </a>`;
                });
            }

            if (data.tasks && data.tasks.length) {
                html += '<div class="tf-cmd-group-label">Tarefas</div>';
                data.tasks.forEach((t) => {
                    html += `<a class="tf-cmd-item" href="${escapeHtml(t.url)}">
                        <span class="text-truncate"><i class="fa-regular fa-square-check me-2 opacity-75"></i>${escapeHtml(t.title)}</span>
                        <span class="small text-muted flex-shrink-0">${escapeHtml(t.workspace)} &middot; ${escapeHtml(t.status)}</span>
                    </a>`;
                });
            }

            const matchedActions = quickActions.filter((a) => !q || a.label.toLowerCase().includes(q));
            if (matchedActions.length) {
                html += '<div class="tf-cmd-group-label">Ações Rápidas</div>';
                matchedActions.forEach((a, i) => {
                    html += `<div class="tf-cmd-item" data-quick-action="${i}">
                        <span><i class="fa-solid ${a.icon} me-2 opacity-75"></i>${escapeHtml(a.label)}</span>
                        <span class="small text-muted">Enter</span>
                    </div>`;
                });
            }

            if (!html) {
                html = '<div class="text-center text-muted py-4 small">Nenhum resultado encontrado.</div>';
            }

            cmdResults.innerHTML = html;
            cmdResults.querySelectorAll('[data-quick-action]').forEach((el) => {
                const idx = Number(el.getAttribute('data-quick-action'));
                el.addEventListener('click', () => matchedActions[idx].action());
            });
            setActiveItem(0);
        }

        async function fetchResults(query) {
            try {
                const res = await fetch(`/dashboard/search/?q=${encodeURIComponent(query || '')}`);
                if (!res.ok) throw new Error('Search failed');
                const data = await res.json();
                renderCommandResults(data, query);
            } catch (_) {
                renderCommandResults({ workspaces: [], tasks: [] }, query);
            }
        }

        function openPalette() {
            const modal = bootstrap.Modal.getOrCreateInstance(cmdModalEl);
            modal.show();
            cmdInput.value = '';
            fetchResults('');
        }

        cmdModalEl.addEventListener('shown.bs.modal', () => cmdInput.focus());

        if (openCmdBtn) {
            openCmdBtn.addEventListener('click', openPalette);
        }

        cmdInput.addEventListener('input', () => {
            clearTimeout(searchTimer);
            searchTimer = setTimeout(() => fetchResults(cmdInput.value.trim()), 160);
        });

        cmdInput.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                setActiveItem(activeIdx + 1);
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                setActiveItem(activeIdx - 1);
            } else if (e.key === 'Enter') {
                const active = cmdResults.querySelector('.tf-cmd-item.active');
                if (active) {
                    e.preventDefault();
                    active.click();
                }
            }
        });

        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
                e.preventDefault();
                openPalette();
                return;
            }

            // Shortcut 'N': open "New Task" or "New Workspace" modal when not typing
            const tag = (e.target.tagName || '').toLowerCase();
            const isTyping = tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable;
            if (!isTyping && !e.ctrlKey && !e.metaKey && !e.altKey && e.key.toLowerCase() === 'n') {
                const newTaskModal = document.getElementById('modalAddTask');
                const newWsModal = document.getElementById('modalAddWorkSpace');
                const target = newTaskModal || newWsModal;
                if (target && !document.querySelector('.modal.show')) {
                    e.preventDefault();
                    bootstrap.Modal.getOrCreateInstance(target).show();
                }
            }
        });
    }
});

// Helper: Reusable SweetAlert2 Toast
window.tfToast = function (icon, title) {
    if (typeof Swal === 'undefined') return;
    const Toast = Swal.mixin({
        toast: true,
        position: 'top-end',
        showConfirmButton: false,
        timer: 3200,
        timerProgressBar: true,
        didOpen: (toast) => {
            toast.addEventListener('mouseenter', Swal.stopTimer);
            toast.addEventListener('mouseleave', Swal.resumeTimer);
        }
    });
    Toast.fire({ icon, title });
};
