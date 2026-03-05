let gamingOn = false;
let statsTimer = null;

document.addEventListener('DOMContentLoaded', () => {
    updateTime();
    setInterval(updateTime, 1000);

    document.querySelectorAll('.nav-links li').forEach(li =>
        li.addEventListener('click', () => navigate(li.dataset.target))
    );

    if (window.eel) {
        document.getElementById('connection-status').textContent = '已连接';
        document.getElementById('status-dot').classList.add('connected');
        bindActions();
        refreshStats();
        statsTimer = setInterval(refreshStats, 3500);
        loadDiskInfo();
    } else {
        document.getElementById('connection-status').textContent = '演示模式';
        document.getElementById('status-dot').classList.add('demo');
        document.getElementById('admin-badge').textContent = '演示';
        document.getElementById('admin-badge').className = 'admin-badge demo';
        bindMockActions();
        mockStats();
    }
});

window.navigate = function (id) {
    document.querySelectorAll('.nav-links li').forEach(l => l.classList.remove('active'));
    document.querySelector(`[data-target="${id}"]`)?.classList.add('active');
    document.querySelectorAll('.view-section').forEach(s => s.classList.remove('active'));
    document.getElementById(id)?.classList.add('active');
    const t = {
        dashboard: '控制面板', cleanup: '垃圾清理', gaming: '电竞加速', network: '网络优化',
        disk: '磁盘管理', processes: '进程管理', startup: '启动项', services: '服务优化',
        repair: '系统修复', sysinfo: '系统信息', score: '系统评分', oneclick: '一键全局优化',
        registry: '注册表清理', power: '电源计划',
        tasks: '计划任务', netdiag: '网络诊断', events: '事件日志',
        debloat: '\u9884\u88c5\u5378\u8f7d', tweaks: '\u6df1\u5ea6\u8c03\u4f18',
        dnsswitch: 'DNS \u5207\u6362\u5668', diskhealth: '\u78c1\u76d8\u5065\u5eb7', screentools: '\u5c4f\u5e55\u5de5\u5177',
        geek: '\u6781\u5ba2\u4e13\u5c5e', enterprise: '\u4f01\u4e1a\u7ea7\u9632\u62a4'
    };
    document.getElementById('page-title').textContent = t[id] || '';
    if (id === 'sysinfo') loadSysInfo();
    if (id === 'startup') loadStartupItems();
    if (id === 'processes') loadProcesses();
    if (id === 'disk') loadDiskInfo();
    if (id === 'power') loadPowerPlans();
    if (id === 'gaming') { loadHibernateInfo(); loadPagefileInfo(); }
    if (id === 'debloat') loadUwpApps();
    if (id === 'diskhealth') loadDiskSmart();
};

function updateTime() {
    document.getElementById('sys-time').textContent =
        new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

/* ── Stats ── */
async function refreshStats() {
    if (!window.eel) return;
    try {
        const s = await eel.get_system_stats()();
        setBar('ram', s.ram_percent, `${s.ram_used} / ${s.ram_total} GB`);
        setBar('cpu', s.cpu_percent, `${s.cpu_percent}% 使用率`);
        const ab = document.getElementById('admin-badge');
        ab.textContent = s.is_admin ? '管理员' : '普通用户';
        ab.className = 'admin-badge ' + (s.is_admin ? 'admin' : 'user');
    } catch { }
}

function setBar(prefix, pct, label) {
    document.getElementById(`${prefix}-progress`).style.width = pct + '%';
    document.getElementById(`${prefix}-text`).textContent = label;
    const b = document.getElementById(`${prefix}-badge`);
    if (b) { b.textContent = pct + '%'; b.className = 'badge ' + (pct > 80 ? 'warning' : pct > 60 ? 'info' : 'success'); }
}

function mockStats() {
    setBar('ram', 58, '9.3 / 16.0 GB');
    setBar('cpu', 22, '22% 使用率');
    setBar('disk', 67, '134 / 200 GB');
    document.getElementById('disk-badge').textContent = '67%';
    document.getElementById('disk-badge').className = 'badge info';
}

/* ── Disk ── */
async function loadDiskInfo() {
    const c = document.getElementById('disk-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">读取中...</div>';
    try {
        const disks = await eel.get_disk_info()();
        if (!disks.length) { c.innerHTML = '<div class="loading-placeholder">未找到可读磁盘。</div>'; return; }
        c.innerHTML = disks.map(d => `
            <div class="disk-item">
                <div class="disk-header">
                    <div>
                        <span class="disk-label">${d.mountpoint}</span>
                        <span class="disk-fs">${d.fstype}</span>
                    </div>
                    <span class="badge ${d.percent > 85 ? 'warning' : d.percent > 60 ? 'info' : 'success'}">${d.percent}%</span>
                </div>
                <div class="progress-bar-container" style="margin:8px 0;">
                    <div class="progress-bar ${d.percent > 85 ? 'bar-warn' : ''}" style="width:${d.percent}%"></div>
                </div>
                <div class="disk-meta">
                    <span>已用 ${d.used} GB</span>
                    <span>可用 ${d.free} GB</span>
                    <span>总计 ${d.total} GB</span>
                </div>
            </div>
        `).join('');

        // Update dashboard disk card with C: drive
        const cdrive = disks.find(d => d.mountpoint === 'C:\\') || disks[0];
        if (cdrive) {
            setBar('disk', cdrive.percent, `${cdrive.used} / ${cdrive.total} GB (${cdrive.mountpoint})`);
        }
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

/* ── Processes ── */
async function loadProcesses() {
    const tbody = document.getElementById('proc-tbody');
    if (!window.eel) { tbody.innerHTML = '<tr><td colspan="5" class="loading-placeholder">演示模式</td></tr>'; return; }
    tbody.innerHTML = '<tr><td colspan="5" class="loading-placeholder">正在采集进程数据...</td></tr>';
    try {
        const procs = await eel.get_top_processes(20)();
        tbody.innerHTML = procs.map(p => `
            <tr>
                <td class="proc-name" title="${escHtml(p.name)}">${escHtml(p.name)}</td>
                <td class="proc-num">${p.pid}</td>
                <td class="proc-num ${p.cpu > 30 ? 'text-warn' : ''}">${p.cpu}%</td>
                <td class="proc-num ${p.mem_mb > 500 ? 'text-warn' : ''}">${p.mem_mb}</td>
                <td><button class="action-btn secondary sm" onclick="killProc(${p.pid}, this)">终止</button></td>
            </tr>
        `).join('');
    } catch (e) { tbody.innerHTML = `<tr><td colspan="5" class="loading-placeholder">读取失败: ${e}</td></tr>`; }
}

window.killProc = async function (pid, btn) {
    if (!window.eel) return;
    btn.disabled = true; btn.textContent = '...';
    try {
        const res = await eel.kill_process(pid)();
        showToast('进程已终止', res, 'success');
        btn.closest('tr').style.opacity = '0.3';
        setTimeout(() => btn.closest('tr').remove(), 500);
    } catch (e) {
        showToast('终止失败', e.toString(), 'error');
        btn.disabled = false; btn.textContent = '终止';
    }
};

/* ── Startup ── */
async function loadStartupItems() {
    const c = document.getElementById('startup-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">读取注册表...</div>';
    try {
        const items = await eel.get_startup_items()();
        if (!items.length) { c.innerHTML = '<div class="loading-placeholder">未找到启动项。</div>'; return; }
        c.innerHTML = items.map(it => `
            <div class="task-item" id="si-${CSS.escape(it.name)}">
                <div class="task-info">
                    <h4>${escHtml(it.name)}</h4>
                    <p>${escHtml(it.path)}</p>
                </div>
                <button class="action-btn secondary sm" onclick="disableStartup('${escAttr(it.name)}','${it.hive}','${escAttr(it.subkey)}')">禁用</button>
            </div>
        `).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

window.disableStartup = async function (name, hive, subkey) {
    if (!window.eel) return;
    try {
        const res = await eel.disable_startup_item(name, hive, subkey)();
        showToast('已禁用', res, 'success');
        const el = document.getElementById(`si-${CSS.escape(name)}`);
        if (el) { el.style.transition = 'opacity .3s'; el.style.opacity = '0'; setTimeout(() => el.remove(), 300); }
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Services ── */
window.manageService = async function (name, action) {
    if (!window.eel) { showToast('演示', `将对服务 ${name} 执行 ${action}`, 'success'); return; }
    try {
        const res = await eel.manage_service(name, action)();
        showToast('服务操作完成', res, 'success');
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── System Info ── */
async function loadSysInfo() {
    if (!window.eel) return;
    try {
        const i = await eel.get_system_info()();
        const m = { os: 'si-os', cpu: 'si-cpu', gpu: 'si-gpu', ram: 'si-ram', disk: 'si-disk', hostname: 'si-host', username: 'si-user', arch: 'si-arch', is_admin: 'si-admin' };
        for (const [k, id] of Object.entries(m)) {
            const el = document.getElementById(id);
            if (el) el.textContent = i[k] || '无法读取';
        }
    } catch { }
}

/* ── Repair ── */
// Called from Python via eel callback
window.append_repair_log = function (text) {
    const log = document.getElementById('repair-log');
    if (log) { log.textContent += '\n' + text; log.scrollTop = log.scrollHeight; }
};

/* ── Actions ── */
function bindActions() {
    wire('btn-clean-temp', () => eel.clean_temp_files()(), '清理中...', '执行深度清理');
    wire('btn-optimize-ram', () => eel.optimize_memory()(), '释放中...', '立即强制释放内存');
    wire('btn-flush-dns', () => eel.flush_dns()(), '刷新中...', '刷新 DNS');
    wire('btn-reset-winsock', () => eel.reset_network()(), '重置中...', '深度重置');
    wire('btn-tcp-optimize', () => eel.optimize_tcp()(), '优化中...', '优化 TCP');
    wire('btn-restore-point', () => eel.create_restore_point()(), '创建中...', '创建还原点');
    wire('btn-refresh-disk', async () => { await loadDiskInfo(); return ''; }, '刷新中...', '刷新');
    wire('btn-refresh-proc', async () => { await loadProcesses(); return ''; }, '刷新中...', '刷新');
    wire('btn-refresh-startup', async () => { await loadStartupItems(); return ''; }, '刷新中...', '刷新');
    wire('btn-ultimate', () => eel.create_ultimate_performance_plan()(), '激活中...', '解锁并激活');

    // Score
    const scoreBtn = document.getElementById('btn-calc-score');
    if (scoreBtn) scoreBtn.addEventListener('click', () => loadSystemScore());

    // One-click optimizer
    const oneclickBtn = document.getElementById('btn-oneclick');
    if (oneclickBtn) oneclickBtn.addEventListener('click', async () => {
        oneclickBtn.disabled = true; oneclickBtn.textContent = '优化中...';
        await eel.one_click_optimize()();
    });

    // Registry scan
    const regBtn = document.getElementById('btn-scan-reg');
    if (regBtn) regBtn.addEventListener('click', () => loadRegistryIssues());

    // GPU scheduling toggle
    const gpuToggle = document.getElementById('toggle-gpu-sched');
    if (gpuToggle) gpuToggle.addEventListener('change', async (e) => {
        gpuToggle.disabled = true;
        try {
            const res = await eel.toggle_gpu_hardware_scheduling(e.target.checked)();
            showToast('GPU 调度', res, 'success');
        } catch (err) {
            showToast('失败', err.toString(), 'error');
            e.target.checked = !e.target.checked;
        }
        gpuToggle.disabled = false;
    });

    // Repair buttons with log
    const repairBtn = (id, fn, label) => {
        const b = document.getElementById(id);
        if (!b) return;
        b.addEventListener('click', async () => {
            b.disabled = true; b.textContent = '执行中...';
            document.getElementById('repair-log').textContent = '';
            await fn();
            b.disabled = false; b.textContent = label;
        });
    };
    repairBtn('btn-sfc', () => eel.run_sfc()(), '运行 SFC');
    repairBtn('btn-dism', () => eel.run_dism()(), '运行 DISM');
    repairBtn('btn-chkdsk', () => eel.run_chkdsk('C:')(), '检查磁盘');

    // Gaming toggle
    const toggle = document.getElementById('toggle-gaming-mode');
    toggle.addEventListener('change', async (e) => {
        toggle.disabled = true;
        try {
            const res = await eel.gaming_mode(e.target.checked)();
            gamingOn = e.target.checked;
            showToast(gamingOn ? '电竞模式已开启' : '电竞模式已关闭', res, 'success');
        } catch (err) {
            showToast('失败', err.toString(), 'error');
            e.target.checked = !e.target.checked;
        }
        toggle.disabled = false;
    });
}

function wire(id, fn, loadingText, origText) {
    const b = document.getElementById(id);
    if (!b) return;
    b.addEventListener('click', async () => {
        b.disabled = true; b.textContent = loadingText;
        try {
            const res = await fn();
            if (res) showToast('操作完成', res, 'success');
            refreshStats();
        } catch (e) { showToast('失败', e.toString(), 'error'); }
        b.disabled = false; b.textContent = origText;
    });
}

/* ── Quick Actions ── */
window.quickAction = async function (type) {
    if (!window.eel) { showToast('演示', '请在完整应用中使用此功能。', 'success'); return; }
    try {
        let res = '';
        if (type === 'clean') res = await eel.clean_temp_files()();
        else if (type === 'ram') { res = await eel.optimize_memory()(); refreshStats(); }
        else if (type === 'dns') res = await eel.flush_dns()();
        else if (type === 'gaming') {
            const toggle = document.getElementById('toggle-gaming-mode');
            toggle.checked = !toggle.checked; gamingOn = toggle.checked;
            res = await eel.gaming_mode(gamingOn)();
        }
        else if (type === 'restore') res = await eel.create_restore_point()();
        if (res) showToast('完成', res, 'success');
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Mocks ── */
function bindMockActions() {
    const mo = (id, msg, orig) => {
        const b = document.getElementById(id);
        if (!b) return;
        b.addEventListener('click', () => {
            b.disabled = true; b.textContent = '处理中...';
            setTimeout(() => { showToast('演示', msg, 'success'); b.disabled = false; b.textContent = orig; }, 800);
        });
    };
    mo('btn-clean-temp', '清理完成 (演示)', '执行深度清理');
    mo('btn-optimize-ram', '内存已释放 (演示)', '立即强制释放内存');
    mo('btn-flush-dns', 'DNS 已刷新 (演示)', '刷新 DNS');
    mo('btn-reset-winsock', '网络已重置 (演示)', '深度重置');
    mo('btn-tcp-optimize', 'TCP 已优化 (演示)', '优化 TCP');
    mo('btn-sfc', 'SFC 完成 (演示)', '运行 SFC');
    mo('btn-dism', 'DISM 完成 (演示)', '运行 DISM');
    mo('btn-chkdsk', '磁盘检查完成 (演示)', '检查磁盘');
    mo('btn-restore-point', '还原点已创建 (演示)', '创建还原点');
    mo('btn-scan-reg', '未找到残留项 (演示)', '扫描');
    mo('btn-calc-score', '评分加载中 (演示)', '立即检测');
    mo('btn-oneclick', '一键优化完成 (演示)', '开始一键优化');
    mo('btn-ultimate', '计划已激活 (演示)', '解锁并激活');
    document.getElementById('toggle-gaming-mode')?.addEventListener('change', e => {
        showToast(e.target.checked ? '电竞模式已开启' : '电竞模式已关闭', '(演示)', 'success');
    });
    document.getElementById('disk-list').innerHTML = '<div class="loading-placeholder">演示模式下无法读取磁盘信息。</div>';
    document.getElementById('proc-tbody').innerHTML = '<tr><td colspan="5" class="loading-placeholder">演示模式</td></tr>';
    document.getElementById('startup-list').innerHTML = '<div class="loading-placeholder">演示模式</div>';
}

/* ── Toast ── */
function showToast(title, message, type = 'success') {
    const t = document.getElementById('toast');
    document.getElementById('toast-title').textContent = title;
    document.getElementById('toast-msg').textContent = message;
    document.getElementById('toast-icon-ok').style.display = type === 'success' ? '' : 'none';
    document.getElementById('toast-icon-err').style.display = type === 'error' ? '' : 'none';
    t.className = `toast ${type} show`;
    clearTimeout(t._t);
    t._t = setTimeout(() => t.classList.remove('show'), 4000);
}

function escHtml(s) { const d = document.createElement('div'); d.appendChild(document.createTextNode(s)); return d.innerHTML; }
function escAttr(s) { return String(s).replace(/'/g, "\\'").replace(/"/g, '&quot;'); }

/* ── System Score ── */
async function loadSystemScore() {
    const c = document.getElementById('score-result');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在评估系统状态...</div>';
    try {
        const r = await eel.get_system_score()();
        const color = r.score >= 90 ? 'var(--green)' : r.score >= 75 ? 'var(--cyan)' : r.score >= 60 ? 'var(--yellow)' : 'var(--red)';
        const arcs = `<svg viewBox="0 0 120 120" width="120" height="120">
            <circle cx="60" cy="60" r="52" fill="none" stroke="var(--bg-raised)" stroke-width="12"/>
            <circle cx="60" cy="60" r="52" fill="none" stroke="${color}" stroke-width="12"
                stroke-dasharray="${(r.score / 100) * 326.7} 326.7"
                stroke-dashoffset="81.7" stroke-linecap="round" transform="rotate(-90 60 60)"/>
            <text x="60" y="56" text-anchor="middle" fill="${color}" font-size="24" font-weight="700" font-family="Inter,sans-serif">${r.score}</text>
            <text x="60" y="74" text-anchor="middle" fill="var(--text-sub)" font-size="11" font-family="Inter,sans-serif">${r.grade}</text>
        </svg>`;
        const details = r.details.length
            ? r.details.map(d => `<li style="font-size:12px;color:var(--text-sub);padding:4px 0;border-bottom:1px solid var(--border)">${d}</li>`).join('')
            : '<li style="font-size:12px;color:var(--green)">所有指标均处于优良范围。</li>';
        c.innerHTML = `<div style="display:flex;gap:24px;align-items:flex-start">${arcs}<div style="flex:1"><ul style="list-style:none;padding:0">${details}</ul></div></div>`;
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">评估失败: ${e}</div>`; }
}

/* ── One-Click Optimizer ── */
window.on_oneclick_progress = function (msg, pct) {
    const wrap = document.getElementById('oneclick-progress-wrap');
    const bar = document.getElementById('oneclick-progress-bar');
    const status = document.getElementById('oneclick-status');
    if (wrap) wrap.style.display = '';
    if (bar) bar.style.width = pct + '%';
    if (status) status.textContent = msg;
    if (pct >= 100) {
        showToast('优化完成', '一键全局优化已完成！', 'success');
        const btn = document.getElementById('btn-oneclick');
        if (btn) { btn.disabled = false; btn.textContent = '开始一键优化'; }
    }
};

/* ── Registry ── */
async function loadRegistryIssues() {
    const c = document.getElementById('reg-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在扫描注册表，请稍候...</div>';
    try {
        const issues = await eel.scan_registry()();
        if (!issues.length) { c.innerHTML = '<div class="loading-placeholder" style="color:var(--green)">未发现注册表残留项，系统干净。</div>'; return; }
        c.innerHTML = issues.map(it => `
            <div class="task-item">
                <div class="task-info">
                    <h4>${escHtml(it.name)}</h4>
                    <p>${escHtml(it.location)}</p>
                </div>
                <button class="action-btn secondary sm" onclick="cleanReg('${escAttr(it.key)}','${escAttr(it.path)}','${it.hive}')">清除</button>
            </div>
        `).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">扫描失败: ${e}</div>`; }
}

window.cleanReg = async function (key, path, hive) {
    if (!window.eel) return;
    try {
        const res = await eel.clean_registry_entry(key, path, hive)();
        showToast('清除成功', res, 'success');
        // refresh list after short delay
        setTimeout(loadRegistryIssues, 800);
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Power Plans ── */
async function loadPowerPlans() {
    const c = document.getElementById('power-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">读取中...</div>';
    try {
        const plans = await eel.get_power_plans()();
        if (!plans.length) { c.innerHTML = '<div class="loading-placeholder">未找到电源计划。</div>'; return; }
        c.innerHTML = plans.map(p => `
            <div class="action-row">
                <div class="action-text">
                    <h4>${escHtml(p.name)}</h4>
                    <p style="font-family:monospace;font-size:11px">${p.guid}</p>
                </div>
                ${p.active
                ? '<span class="badge success">当前激活</span>'
                : `<button class="action-btn secondary sm" onclick="switchPowerPlan('${p.guid}')">激活</button>`}
            </div>
        `).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

window.switchPowerPlan = async function (guid) {
    if (!window.eel) return;
    try {
        const res = await eel.set_power_plan(guid)();
        showToast('电源计划', res, 'success');
        loadPowerPlans();
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Phase 4: Hibernate ── */
async function loadHibernateInfo() {
    if (!window.eel) return;
    try {
        const h = await eel.get_hibernate_info()();
        const el = document.getElementById('hibernate-info');
        if (el) el.textContent = h.enabled
            ? `休眠已启用，hiberfil.sys 占用 ${h.size_gb} GB 磁盘空间`
            : '休眠已禁用（hiberfil.sys 不存在）';
    } catch { }
}

/* ── Phase 4: Pagefile ── */
async function loadPagefileInfo() {
    if (!window.eel) return;
    const el = document.getElementById('pagefile-info');
    if (!el) return;
    try {
        const p = await eel.get_pagefile_info()();
        const warn = p.total_gb < p.recommended_gb * 0.5 ? '⚠ 建议设置更大' : '';
        el.textContent = `当前虚拟内存: ${p.total_gb} GB，已用 ${p.used_gb} GB（${p.percent}%）。建议大小约 ${p.recommended_gb} GB（物理内存×1.5）。${warn}`;
    } catch { el.textContent = '读取失败'; }
}

/* ── Phase 4: Browser Cache ── */
/* wire already in bindActions below */

/* ── Phase 4: Scheduled Tasks ── */
async function loadScheduledTasks() {
    const c = document.getElementById('tasks-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在枚举计划任务，请稍候...</div>';
    try {
        const tasks = await eel.get_scheduled_tasks()();
        if (!tasks.length) { c.innerHTML = '<div class="loading-placeholder">未找到用户可见的非系统计划任务。</div>'; return; }
        c.innerHTML = tasks.map(t => `
            <div class="task-item">
                <div class="task-info">
                    <h4>${escHtml(t.name)}</h4>
                    <p>${escHtml(t.path)}  状态: ${t.state}</p>
                </div>
                <button class="action-btn secondary sm" onclick="disableTask('${escAttr(t.name)}','${escAttr(t.path)}')">禁用</button>
            </div>
        `).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

window.disableTask = async function (name, path) {
    if (!window.eel) return;
    try {
        const res = await eel.disable_scheduled_task(name, path)();
        showToast('计划任务', res, 'success');
        setTimeout(loadScheduledTasks, 800);
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Phase 4: Ping Test ── */
async function runPingTest() {
    const c = document.getElementById('ping-results');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在 Ping 测试，请耐心等待（约 30 秒）...</div>';
    try {
        const results = await eel.run_ping_test()();
        c.innerHTML = results.map(r => {
            const ms = r.ms;
            const isGood = ms.includes('ms') && parseInt(ms) < 100;
            const isWarn = ms.includes('ms') && parseInt(ms) >= 100;
            const cls = ms === '超时' ? 'warning' : isWarn ? 'info' : 'success';
            return `<div class="action-row">
                <div class="action-text">
                    <h4>${escHtml(r.label)}</h4>
                    <p style="font-family:monospace;font-size:11px">${r.host}</p>
                </div>
                <span class="badge ${cls}" style="font-family:monospace;font-size:13px;font-weight:700">${ms}</span>
            </div>`;
        }).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">测试失败: ${e}</div>`; }
}

/* ── Phase 4: Event Log ── */
async function loadEventLog() {
    const tbody = document.getElementById('events-tbody');
    if (!window.eel) { tbody.innerHTML = '<tr><td colspan="4" class="loading-placeholder">演示模式</td></tr>'; return; }
    tbody.innerHTML = '<tr><td colspan="4" class="loading-placeholder">正在读取事件日志，请稍候...</td></tr>';
    try {
        const events = await eel.get_event_log_errors(30)();
        if (!events.length) { tbody.innerHTML = '<tr><td colspan="4" class="loading-placeholder" style="color:var(--green)">未找到近期错误或警告事件。</td></tr>'; return; }
        tbody.innerHTML = events.map(ev => {
            const cls = (ev.Type || '').toLowerCase().includes('error') ? 'text-warn' : '';
            return `<tr>
                <td class="proc-num" style="white-space:nowrap">${escHtml(ev.Time || '')}</td>
                <td class="${cls}">${escHtml(ev.Type || '')}</td>
                <td class="proc-name" title="${escHtml(ev.Source || '')}">${escHtml(ev.Source || '')}</td>
                <td style="font-size:11px;color:var(--text-sub)">${escHtml((ev.Message || '').substring(0, 100))}</td>
            </tr>`;
        }).join('');
    } catch (e) { tbody.innerHTML = `<tr><td colspan="4" class="loading-placeholder">读取失败: ${e}</td></tr>`; }
}

/* ── New bindActions entries (Phase 4) ─- append to existing bindActions ── */
// Monkey-patch: override bindActions to add Phase 4 wires
const _origBindActions = typeof bindActions === 'function' ? bindActions : null;
function bindActionsPhase4() {
    wire('btn-clean-browser', () => eel.clean_browser_cache()(), '清理中...', '清理浏览器缓存');
    wire('btn-optimize-pagefile', () => eel.optimize_pagefile()(), '设置中...', '设为系统自动管理');
    const hibOff = document.getElementById('btn-hib-off');
    if (hibOff) hibOff.addEventListener('click', async () => {
        hibOff.disabled = true;
        try { const r = await eel.toggle_hibernate(false)(); showToast('休眠管理', r, 'success'); loadHibernateInfo(); }
        catch (e) { showToast('失败', e.toString(), 'error'); }
        hibOff.disabled = false;
    });
    const hibOn = document.getElementById('btn-hib-on');
    if (hibOn) hibOn.addEventListener('click', async () => {
        hibOn.disabled = true;
        try { const r = await eel.toggle_hibernate(true)(); showToast('休眠管理', r, 'success'); loadHibernateInfo(); }
        catch (e) { showToast('失败', e.toString(), 'error'); }
        hibOn.disabled = false;
    });
    const loadTasksBtn = document.getElementById('btn-load-tasks');
    if (loadTasksBtn) loadTasksBtn.addEventListener('click', () => loadScheduledTasks());
    const pingBtn = document.getElementById('btn-run-ping');
    if (pingBtn) pingBtn.addEventListener('click', () => runPingTest());
    const evtBtn = document.getElementById('btn-load-events');
    if (evtBtn) evtBtn.addEventListener('click', () => loadEventLog());
}

// Extend the DOMContentLoaded to also call Phase 4 bindings
document.addEventListener('DOMContentLoaded', () => {
    if (window.eel) bindActionsPhase4();
});

/* ── Phase 5: UWP Debloat ── */
async function loadUwpApps() {
    const c = document.getElementById('uwp-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在枚举所有非关键预装 UWP 应用，请稍候（可能需要数秒）...</div>';
    try {
        const apps = await eel.get_uwp_apps()();
        if (!apps || !apps.length) { c.innerHTML = '<div class="loading-placeholder">未发现可卸载的第三方或非关键系统应用。</div>'; return; }
        c.innerHTML = apps.map(a => `
            <div class="task-item">
                <div class="task-info">
                    <h4>${escHtml(a.name)}</h4>
                    <p style="font-size:11px;font-family:monospace">${escHtml(a.full_name)}</p>
                </div>
                <button class="action-btn secondary sm" onclick="removeUwpApp('${escAttr(a.full_name)}')">彻底卸载</button>
            </div>
        `).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

window.removeUwpApp = async function (full_name) {
    if (!window.eel || !confirm(`警告：卸载核心系统应用可能导致功能缺失。确定要卸载【${full_name.split('_')[0]}】吗？`)) return;
    try {
        const res = await eel.remove_uwp_app(full_name)();
        showToast('卸载预装应用', res, res.includes('失败') ? 'error' : 'success');
        setTimeout(loadUwpApps, 2000);
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Phase 5: Tweaks ── */
function bindActionsPhase5() {
    wire('btn-tweak-privacy', () => eel.optimize_privacy()(), '优化中...', '执行隐私净空');
    wire('btn-tweak-explorer', () => eel.optimize_explorer()(), '优化中...', '执行体验优化');
    wire('btn-update-disable', () => eel.toggle_windows_update(false)(), '禁用中...', '彻底禁用更新');
    wire('btn-update-enable', () => eel.toggle_windows_update(true)(), '启用中...', '恢复常规更新');
}

document.addEventListener('DOMContentLoaded', () => {
    if (window.eel) bindActionsPhase5();
});

/* ── Phase 6: DNS Switcher ── */
window.doSwitchDns = async function (preset) {
    if (!window.eel) { showToast('演示', 'DNS 切换演示', 'success'); return; }
    showToast('DNS 切换', '正在切换 DNS，请稍候...', 'success');
    try {
        const res = await eel.switch_dns(preset)();
        showToast('DNS 已更新', res, 'success');
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

window.doSwitchDnsCustom = async function () {
    if (!window.eel) return;
    const p = document.getElementById('custom-dns-p')?.value.trim();
    const s = document.getElementById('custom-dns-s')?.value.trim();
    if (!p) { showToast('错误', '请输入主 DNS 地址', 'error'); return; }
    try {
        const res = await eel.switch_dns('custom', p, s)();
        showToast('自定义 DNS', res, 'success');
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

/* ── Phase 6: Disk SMART Health ── */
async function loadDiskSmart() {
    const c = document.getElementById('smart-list');
    if (!window.eel) { c.innerHTML = '<div class="loading-placeholder">演示模式</div>'; return; }
    c.innerHTML = '<div class="loading-placeholder">正在读取物理磁盘 SMART 数据，请稍候...</div>';
    try {
        const disks = await eel.get_disk_smart()();
        if (!disks || !disks.length) {
            c.innerHTML = '<div class="loading-placeholder">未检测到物理磁盘（可能需要在实体机上运行）。</div>'; return;
        }
        c.innerHTML = disks.map(d => {
            const statusColor = (d.status || '').toLowerCase() === 'ok' ? 'var(--green)' : 'var(--red)';
            return `<div class="task-item">
                <div class="task-info">
                    <h4>${escHtml(d.model)}</h4>
                    <p style="font-size:11px">固件: ${escHtml(d.fw || '?')} &nbsp;|&nbsp; 类型: ${escHtml(d.media)} &nbsp;|&nbsp; 容量: ${d.size_gb} GB</p>
                </div>
                <span class="badge" style="background:${statusColor}1a;color:${statusColor};border:1px solid ${statusColor}40">S.M.A.R.T: ${escHtml(d.status)}</span>
            </div>`;
        }).join('');
    } catch (e) { c.innerHTML = `<div class="loading-placeholder">读取失败: ${e}</div>`; }
}

/* ── Phase 6: Screen, Timer & Report ── */
function bindActionsPhase6() {
    wire('btn-screen-disable', () => eel.toggle_screen_lock(false)(), '禁用中...', '禁用锁屏');
    wire('btn-screen-enable', () => eel.toggle_screen_lock(true)(), '恢复中...', '恢复锁屏');
    wire('btn-timer-boost', () => eel.boost_timer_resolution(true)(), '提升中...', '开启高精度「0.5ms」');
    wire('btn-timer-restore', () => eel.boost_timer_resolution(false)(), '恢复中...', '恢复默认');
    wire('btn-export-report', () => eel.export_system_report()(), '生成中...', '导出诊断报告');
    const smartBtn = document.getElementById('btn-load-smart');
    if (smartBtn) smartBtn.addEventListener('click', () => loadDiskSmart());
}

/* ── Phase 6: Batch Kill by Name ── */
window.doKillByName = async function () {
    if (!window.eel) return;
    const pattern = document.getElementById('kill-name-input')?.value.trim();
    if (!pattern) { showToast('错误', '请输入进程名关键词', 'error'); return; }
    if (!confirm(`确定要批量终止所有包含关键词「${pattern}」的进程吗？`)) return;
    try {
        const res = await eel.kill_processes_by_name(pattern)();
        showToast('批量终止', res, res.startsWith('已终止') ? 'success' : 'error');
    } catch (e) { showToast('失败', e.toString(), 'error'); }
};

document.addEventListener('DOMContentLoaded', () => {
    if (window.eel) {
        bindActionsPhase6();
        bindActionsPhase7();
        bindActionsPhase8();
        bindActionsPhase9();
        bindActionsPhase10();
    }
});

/* ── Phase 7: Geek Exclusive ── */
function bindActionsPhase7() {
    wire('btn-context-classic', () => eel.restore_classic_context_menu(true)(), '配置中...', '启用经典菜单');
    wire('btn-context-modern', () => eel.restore_classic_context_menu(false)(), '配置中...', '恢复现代菜单');
    wire('btn-mouse-raw', () => eel.disable_mouse_acceleration(true)(), '配置中...', '启用原生输入');
    wire('btn-mouse-default', () => eel.disable_mouse_acceleration(false)(), '配置中...', '恢复默认');
    wire('btn-god-mode', () => eel.create_god_mode()(), '生成中...', '生成上帝模式');
    wire('btn-shield-hosts', () => eel.block_telemetry_hosts()(), '拦截中...', '拦截遥测收集');
    wire('btn-tcp-autotuning', () => eel.optimize_tcp_autotuning()(), '优化中...', '极限吞吐重置');
}

/* ── Phase 8: Enterprise Guard ── */
function bindActionsPhase8() {
    const btnFw = document.getElementById('btn-firewall-block');
    if (btnFw) {
        btnFw.addEventListener('click', async () => {
            if (!window.eel) return;
            const orig = btnFw.textContent;
            btnFw.disabled = true;
            btnFw.textContent = '请在弹出的窗口中选择...';
            try {
                const res = await eel.firewall_block_app()();
                showToast('防火墙', res, res.includes('拦截成功') ? 'success' : 'info');
            } catch (e) {
                showToast('失败', e.toString(), 'error');
            } finally {
                btnFw.disabled = false;
                btnFw.textContent = orig;
            }
        });
    }

    wire('btn-ecoqos-on', () => eel.throttle_background_apps(true)(), '配置中...', '全局开启降频');
    wire('btn-ecoqos-off', () => eel.throttle_background_apps(false)(), '配置中...', '恢复默认调度');
    wire('btn-kill-diagtrack', () => eel.disable_diagtrack()(), '销毁中...', '终结核心遥测');
    wire('btn-rebuild-wmi', () => eel.rebuild_wmi_repository()(), '重建 WMI (较慢)...', '重建重置 WMI');
    wire('btn-wsh-disable', () => eel.block_windows_script_host(true)(), '配置中...', '免疫封锁脚本');
    wire('btn-wsh-enable', () => eel.block_windows_script_host(false)(), '配置中...', '恢复允许执行');
}

/* ── Phase 9: Ultra-Core Tuning ── */
function bindActionsPhase9() {
    wire('btn-deep-repair', () => eel.deep_system_repair()(), '执行耗时较长 (可能5分钟+)，请耐心等待...', '一键深度重构');
    wire('btn-hags-on', () => eel.toggle_gpu_hags(true)(), '配置中...', '开启 HAGS');
    wire('btn-hags-off', () => eel.toggle_gpu_hags(false)(), '配置中...', '关闭');
    wire('btn-nic-int-disable', () => eel.disable_interrupt_moderation(true)(), '配置中...', '电竞禁用');
    wire('btn-nic-int-enable', () => eel.disable_interrupt_moderation(false)(), '配置中...', '恢复默认');
    wire('btn-mem-comp-disable', () => eel.toggle_memory_compression(false)(), '配置中...', '关闭内存压缩');
    wire('btn-mem-comp-enable', () => eel.toggle_memory_compression(true)(), '配置中...', '恢复压缩');
    wire('btn-core-parking', () => eel.unhide_cpu_core_parking()(), '解封中...', '解冻核心选项');
}

/* ── Phase 10: Ghost Protocol & System Hardening ── */
function bindActionsPhase10() {
    wire('btn-ghost-clean', () => eel.ghost_cleardown()(), '正在全盘擦除事件日志...', '彻底抹除');
    wire('btn-super-kill', () => eel.super_kill_not_responding()(), '猎杀中...', '一键猎杀僵尸进程');
    wire('btn-stealth-on', () => eel.network_stealth_mode(true)(), '配置隐身中...', '启用隐身');
    wire('btn-stealth-off', () => eel.network_stealth_mode(false)(), '恢复默认中...', '解除隐身');
    wire('btn-wsearch-off', () => eel.disable_wsearch(true)(), '粉碎索引中...', '关闭 WSearch');
    wire('btn-wsearch-on', () => eel.disable_wsearch(false)(), '恢复服务中...', '恢复');
    wire('btn-hvci-off', () => eel.disable_vbs_hvci(true)(), '解除屏蔽中...', '解除游戏封印');
    wire('btn-hvci-on', () => eel.disable_vbs_hvci(false)(), '恢复安全隔离中...', '恢复隔离安全');
}
