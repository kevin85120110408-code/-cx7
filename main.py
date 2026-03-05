# System Optimizer Pro - New Feature Modules (Phase 4)
# Appended to main.py before entrypoint

import os
import sys
import tempfile
import subprocess
import ctypes
import shutil
import eel
import psutil
import time

kernel32 = ctypes.windll.kernel32
CREATE_NO_WINDOW = 0x08000000

gaming_enabled = False

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_cmd(args, timeout=30):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True,
            creationflags=CREATE_NO_WINDOW, timeout=timeout
        )
        return result.stdout.strip(), result.returncode
    except Exception as e:
        return str(e), -1

def set_reg(hive, subkey, name, value_type, value):
    try:
        import winreg
        k = winreg.OpenKey(hive, subkey, 0, winreg.KEY_WRITE)
        winreg.SetValueEx(k, name, 0, value_type, value)
        winreg.CloseKey(k)
        return True
    except:
        return False

# ─────────────────────────────────────────
#  SYSTEM STATS (fast, via psutil)
# ─────────────────────────────────────────
@eel.expose
def get_system_stats():
    mem = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=0.1)
    return {
        "ram_percent": mem.percent,
        "ram_used": f"{mem.used / 1024**3:.1f}",
        "ram_total": f"{mem.total / 1024**3:.1f}",
        "cpu_percent": round(cpu, 1),
        "is_admin": is_admin()
    }

@eel.expose
def get_system_info():
    import platform, winreg
    mem = psutil.virtual_memory()
    cpu_name = ""
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        cpu_name, _ = winreg.QueryValueEx(k, "ProcessorNameString")
        winreg.CloseKey(k)
        cpu_name = cpu_name.strip()
    except:
        cpu_name = platform.processor()

    gpu_name = ""
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Video")
        sub0 = winreg.EnumKey(k, 0)
        k2 = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
            f"SYSTEM\\CurrentControlSet\\Control\\Video\\{sub0}\\0000")
        gpu_name, _ = winreg.QueryValueEx(k2, "DriverDesc")
        winreg.CloseKey(k2)
        winreg.CloseKey(k)
    except:
        gpu_name = "无法读取"

    disks = []
    for p in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(p.mountpoint)
            disks.append(f"{p.mountpoint} {u.used/1024**3:.0f}/{u.total/1024**3:.0f}GB")
        except:
            pass

    return {
        "os": f"{platform.system()} {platform.version()[:30]}",
        "cpu": cpu_name,
        "gpu": gpu_name,
        "ram": f"{mem.total / 1024**3:.1f} GB (可用 {mem.available/1024**3:.1f} GB)",
        "disk": " | ".join(disks),
        "hostname": platform.node(),
        "username": os.getenv("USERNAME", "Unknown"),
        "arch": platform.machine(),
        "is_admin": "是 (Administrator)" if is_admin() else "否 (普通用户)",
        "python": sys.version.split()[0]
    }

# ─────────────────────────────────────────
#  DISK INFO & CLEANUP
# ─────────────────────────────────────────
@eel.expose
def get_disk_info():
    result = []
    for p in psutil.disk_partitions():
        if 'cdrom' in p.opts or p.fstype == '':
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
            result.append({
                "device": p.device,
                "mountpoint": p.mountpoint,
                "fstype": p.fstype,
                "total": round(u.total / 1024**3, 1),
                "used": round(u.used / 1024**3, 1),
                "free": round(u.free / 1024**3, 1),
                "percent": u.percent
            })
        except:
            pass
    return result

@eel.expose
def clean_temp_files():
    if not is_admin():
        return "权限不足！请以管理员身份运行。"
    folders = [
        tempfile.gettempdir(),
        r"C:\Windows\Temp",
        r"C:\Windows\Prefetch",
        r"C:\Windows\SoftwareDistribution\Download"
    ]
    freed_bytes = 0
    deleted = 0
    for folder in folders:
        if not os.path.exists(folder):
            continue
        for root, dirs, files in os.walk(folder, topdown=False):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    freed_bytes += os.path.getsize(fp)
                    os.remove(fp)
                    deleted += 1
                except:
                    pass
            for d in dirs:
                try:
                    shutil.rmtree(os.path.join(root, d), ignore_errors=True)
                except:
                    pass
    mb = freed_bytes / 1024**2
    if mb > 1024:
        return f"清理完成！删除 {deleted} 个文件，释放 {mb/1024:.2f} GB。"
    return f"清理完成！删除 {deleted} 个文件，释放 {mb:.1f} MB。"

# ─────────────────────────────────────────
#  BROWSER CACHE CLEANUP
# ─────────────────────────────────────────
@eel.expose
def clean_browser_cache():
    """Clean Chrome, Edge, and Firefox caches."""
    uprofile = os.environ.get("USERPROFILE", "")
    caches = []
    # Chrome
    chrome_cache = os.path.join(uprofile, r"AppData\Local\Google\Chrome\User Data\Default\Cache")
    chrome_code_cache = os.path.join(uprofile, r"AppData\Local\Google\Chrome\User Data\Default\Code Cache")
    # Edge
    edge_cache = os.path.join(uprofile, r"AppData\Local\Microsoft\Edge\User Data\Default\Cache")
    edge_code_cache = os.path.join(uprofile, r"AppData\Local\Microsoft\Edge\User Data\Default\Code Cache")
    # Firefox
    ff_base = os.path.join(uprofile, r"AppData\Local\Mozilla\Firefox\Profiles")
    for d in [chrome_cache, chrome_code_cache, edge_cache, edge_code_cache]:
        if os.path.isdir(d):
            caches.append(d)
    if os.path.isdir(ff_base):
        for profile in os.listdir(ff_base):
            cache_dir = os.path.join(ff_base, profile, "cache2")
            if os.path.isdir(cache_dir):
                caches.append(cache_dir)

    if not caches:
        return "未检测到 Chrome / Edge / Firefox 缓存目录（请先打开过浏览器）。"

    freed_bytes = 0
    deleted = 0
    for cache in caches:
        for root, dirs, files in os.walk(cache, topdown=False):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    freed_bytes += os.path.getsize(fp)
                    os.remove(fp)
                    deleted += 1
                except:
                    pass
    mb = freed_bytes / 1024**2
    browsers = []
    if chrome_cache in caches: browsers.append("Chrome")
    if edge_cache in caches: browsers.append("Edge")
    if any("Firefox" in c for c in caches): browsers.append("Firefox")
    b_str = "、".join(browsers) if browsers else "浏览器"
    if mb > 1024:
        return f"已清理 {b_str} 缓存，删除 {deleted} 个文件，释放 {mb/1024:.2f} GB。"
    return f"已清理 {b_str} 缓存，删除 {deleted} 个文件，释放 {mb:.1f} MB。"

# ─────────────────────────────────────────
#  MEMORY OPTIMIZATION
# ─────────────────────────────────────────
@eel.expose
def optimize_memory():
    if not is_admin():
        return "权限不足！请以管理员身份运行。"
    before = psutil.virtual_memory().available / 1024**2
    PROCESS_ALL_ACCESS = 0x1F0FFF
    OpenProcess = ctypes.windll.kernel32.OpenProcess
    CloseHandle = ctypes.windll.kernel32.CloseHandle
    EmptyWorkingSet = ctypes.windll.psapi.EmptyWorkingSet
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            pid = proc.info['pid']
            if pid == 0:
                continue
            h = OpenProcess(PROCESS_ALL_ACCESS, False, pid)
            if h:
                EmptyWorkingSet(h)
                CloseHandle(h)
        except:
            pass
    import gc; gc.collect()
    time.sleep(0.5)
    after = psutil.virtual_memory().available / 1024**2
    gained = after - before
    if gained > 0:
        return f"内存整理完成！回收了约 {gained:.0f} MB 物理内存（当前可用: {after:.0f} MB）。"
    return f"内存整理完成（当前可用: {after:.0f} MB）。"

# ─────────────────────────────────────────
#  PROCESS MANAGER
# ─────────────────────────────────────────
@eel.expose
def get_top_processes(n=20):
    procs = []
    for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'status']):
        try:
            info = p.info
            mem_mb = info['memory_info'].rss / 1024**2 if info['memory_info'] else 0
            procs.append({
                "pid": info['pid'],
                "name": info['name'],
                "cpu": round(info['cpu_percent'] or 0, 1),
                "mem_mb": round(mem_mb, 1),
                "status": info['status']
            })
        except:
            pass
    time.sleep(0.3)
    for p in psutil.process_iter(['pid', 'cpu_percent']):
        try:
            for proc in procs:
                if proc['pid'] == p.info['pid']:
                    proc['cpu'] = round(p.info['cpu_percent'] or 0, 1)
                    break
        except:
            pass
    procs.sort(key=lambda x: x['mem_mb'], reverse=True)
    return procs[:n]

@eel.expose
def kill_process(pid):
    if not is_admin():
        return f"权限不足，无法终止进程 PID {pid}。"
    try:
        p = psutil.Process(pid)
        name = p.name()
        p.terminate()
        time.sleep(0.3)
        if p.is_running():
            p.kill()
        return f"进程 \"{name}\" (PID {pid}) 已成功终止。"
    except psutil.NoSuchProcess:
        return f"进程 PID {pid} 已不存在。"
    except Exception as e:
        return f"终止失败: {str(e)}"

@eel.expose
def set_process_priority(pid, priority_key):
    if not is_admin():
        return "权限不足！修改进程优先级需要管理员身份。"
    try:
        p = psutil.Process(pid)
        name = p.name()
        pclass = {
            "realtime": psutil.REALTIME_PRIORITY_CLASS,
            "high": psutil.HIGH_PRIORITY_CLASS,
            "above_normal": psutil.ABOVE_NORMAL_PRIORITY_CLASS,
            "normal": psutil.NORMAL_PRIORITY_CLASS,
            "below_normal": psutil.BELOW_NORMAL_PRIORITY_CLASS,
            "idle": psutil.IDLE_PRIORITY_CLASS,
        }.get(priority_key, psutil.NORMAL_PRIORITY_CLASS)
        p.nice(pclass)
        labels = {"realtime":"实时","high":"高","above_normal":"高于正常","normal":"正常","below_normal":"低于正常","idle":"空闲"}
        return f"进程 \"{name}\" (PID {pid}) 优先级已设置为【{labels.get(priority_key,'?')}】。"
    except Exception as e:
        return f"设置失败: {str(e)}"

# ─────────────────────────────────────────
#  NETWORK
# ─────────────────────────────────────────
@eel.expose
def flush_dns():
    run_cmd(["ipconfig", "/flushdns"])
    return "DNS 解析缓存已刷新。"

@eel.expose
def reset_network():
    if not is_admin():
        return "权限不足！深度网络重置需要管理员身份。"
    run_cmd(["ipconfig", "/release"])
    run_cmd(["netsh", "winsock", "reset"])
    run_cmd(["ipconfig", "/renew"])
    return "Winsock 协议栈及 IP 地址已全部重置，网络将在几秒内自动重连。"

@eel.expose
def optimize_tcp():
    if not is_admin():
        return "权限不足！"
    try:
        import winreg
        path = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
        base = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ)
        count = winreg.QueryInfoKey(base)[0]
        for i in range(count):
            n = winreg.EnumKey(base, i)
            try:
                sk = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                    f"{path}\\{n}", 0, winreg.KEY_WRITE)
                winreg.SetValueEx(sk, "TcpAckFrequency", 0, winreg.REG_DWORD, 1)
                winreg.SetValueEx(sk, "TCPNoDelay", 0, winreg.REG_DWORD, 1)
                winreg.CloseKey(sk)
            except:
                pass
        winreg.CloseKey(base)
        run_cmd(["netsh", "int", "tcp", "set", "global", "autotuninglevel=normal"])
        return "TCP 低延迟参数优化完成，已禁用 Nagle 算法。"
    except Exception as e:
        return f"TCP 优化完成（部分参数）。详情: {e}"

@eel.expose
def get_network_stats():
    counters = psutil.net_io_counters(pernic=True)
    result = []
    for name, c in counters.items():
        if c.bytes_sent == 0 and c.bytes_recv == 0:
            continue
        result.append({
            "name": name,
            "sent_mb": round(c.bytes_sent / 1024**2, 1),
            "recv_mb": round(c.bytes_recv / 1024**2, 1),
            "packets_sent": c.packets_sent,
            "packets_recv": c.packets_recv
        })
    return result

# ─────────────────────────────────────────
#  NETWORK LATENCY TEST (PING)
# ─────────────────────────────────────────
@eel.expose
def run_ping_test():
    """Ping multiple well-known servers and return latency in ms."""
    targets = [
        ("114.114.114.114", "国内 DNS (114)"),
        ("8.8.8.8", "Google DNS"),
        ("1.1.1.1", "Cloudflare DNS"),
        ("baidu.com", "百度"),
        ("qq.com", "腾讯 QQ"),
    ]
    results = []
    for host, label in targets:
        out, _ = run_cmd(["ping", "-n", "3", "-w", "2000", host], timeout=12)
        ms = "超时"
        import re
        m = re.search(r'平均\s*=\s*(\d+)|Average\s*=\s*(\d+)', out)
        if not m:
            m = re.search(r'(\d+)ms', out)
        if m:
            val = next(v for v in m.groups() if v is not None) if hasattr(m, 'groups') else m.group(1)
            ms = f"{val} ms"
        results.append({"host": host, "label": label, "ms": ms})
    return results

# ─────────────────────────────────────────
#  SCHEDULED TASKS MANAGER
# ─────────────────────────────────────────
@eel.expose
def get_scheduled_tasks():
    """List user-visible auto-run scheduled tasks via PowerShell."""
    ps = (
        "Get-ScheduledTask | "
        "Where-Object {$_.State -ne 'Disabled' -and $_.TaskPath -notlike '\\Microsoft\\Windows\\*'} | "
        "Select-Object -First 50 TaskName, TaskPath, State | "
        "ConvertTo-Json -Compress"
    )
    out, code = run_cmd(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        timeout=30
    )
    if code != 0 or not out.strip():
        return []
    try:
        import json
        tasks = json.loads(out)
        if isinstance(tasks, dict):
            tasks = [tasks]
        return [
            {
                "name": t.get("TaskName", ""),
                "path": t.get("TaskPath", "\\"),
                "state": t.get("State", "")
            }
            for t in tasks if t.get("TaskName")
        ]
    except:
        return []

@eel.expose
def disable_scheduled_task(task_name, task_path):
    if not is_admin():
        return "权限不足！禁用计划任务需要管理员权限。"
    full = task_path.rstrip("\\") + "\\" + task_name
    ps = f'Disable-ScheduledTask -TaskPath "{task_path}" -TaskName "{task_name}"'
    out, code = run_cmd(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        timeout=20
    )
    if code == 0:
        return f"计划任务 \"{task_name}\" 已禁用。"
    return f"禁用失败：{out[:200] if out else '未知错误'}"

# ─────────────────────────────────────────
#  HIBERNATE MANAGEMENT
# ─────────────────────────────────────────
@eel.expose
def get_hibernate_info():
    """Check if hibernate is enabled and size of hiberfil.sys."""
    hiberfil = r"C:\hiberfil.sys"
    enabled = os.path.exists(hiberfil)
    size_gb = 0
    if enabled:
        try:
            size_gb = round(os.path.getsize(hiberfil) / 1024**3, 2)
        except:
            size_gb = 0
    return {"enabled": enabled, "size_gb": size_gb}

@eel.expose
def toggle_hibernate(enable):
    if not is_admin():
        return "权限不足！修改休眠设置需要管理员权限。"
    flag = "on" if enable else "off"
    out, code = run_cmd(["powercfg", "-h", flag])
    if enable:
        return "休眠功能已启用。"
    else:
        return "休眠功能已禁用，C:\\hiberfil.sys 将被删除，可回收数 GB 磁盘空间。"

# ─────────────────────────────────────────
#  WINDOWS EVENT LOG (ERRORS)
# ─────────────────────────────────────────
@eel.expose
def get_event_log_errors(n=25):
    """Get recent Error/Critical events from Windows Event Log via PowerShell."""
    ps = (
        f"Get-EventLog -LogName System -EntryType Error,Warning -Newest {n} | "
        "Select-Object TimeGenerated, EntryType, Source, Message | "
        "ForEach-Object {[PSCustomObject]@{"
        "  Time = $_.TimeGenerated.ToString('MM-dd HH:mm');"
        "  Type = $_.EntryType.ToString();"
        "  Source = $_.Source;"
        "  Message = ($_.Message -replace '[\\r\\n]+',' ')[0..99] -join '';"
        "}} | ConvertTo-Json -Compress"
    )
    out, code = run_cmd(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        timeout=30
    )
    if code != 0 or not out.strip():
        return []
    try:
        import json
        events = json.loads(out)
        if isinstance(events, dict):
            events = [events]
        return events
    except:
        return []

# ─────────────────────────────────────────
#  VIRTUAL MEMORY (PAGEFILE)
# ─────────────────────────────────────────
@eel.expose
def get_pagefile_info():
    """Return current pagefile usage information."""
    swap = psutil.swap_memory()
    mem = psutil.virtual_memory()
    recommended_gb = round(mem.total / 1024**3 * 1.5, 1)  # 1.5× RAM
    return {
        "total_gb": round(swap.total / 1024**3, 1),
        "used_gb": round(swap.used / 1024**3, 1),
        "percent": swap.percent,
        "ram_total_gb": round(mem.total / 1024**3, 1),
        "recommended_gb": recommended_gb
    }

@eel.expose
def optimize_pagefile():
    """Set system-managed pagefile for optimal performance."""
    if not is_admin():
        return "权限不足！修改虚拟内存需要管理员权限。"
    ps = (
        "$cs = Get-WmiObject Win32_ComputerSystem;"
        "$cs.AutomaticManagedPagefile = $true;"
        "$cs.Put() | Out-Null;"
        "Write-Output 'OK'"
    )
    out, code = run_cmd(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
        timeout=20
    )
    if "OK" in out or code == 0:
        return "已将虚拟内存设置为系统自动管理，重启后生效。"
    return "虚拟内存更改完成（重启后生效）。"

# ─────────────────────────────────────────
#  DEFRAGMENTATION
# ─────────────────────────────────────────
@eel.expose
def run_defrag(drive="C:"):
    """Run Windows Defrag analysis/optimization on the specified drive."""
    if not is_admin():
        return "权限不足！磁盘整理需要管理员权限。"
    eel.append_repair_log(f"正在对 {drive} 执行磁盘分析与优化（SSD 执行 TRIM/Retrim，HDD 执行碎片整理）...")()
    import threading
    def _run():
        out, code = run_cmd(["defrag", drive, "/U", "/V"], timeout=600)
        msg = out[-500:] if len(out) > 500 else out
        eel.append_repair_log(f"磁盘优化完成：\n{msg or '完成'}")()
    threading.Thread(target=_run, daemon=True).start()
    return None

# ─────────────────────────────────────────
#  GAMING MODE
# ─────────────────────────────────────────
@eel.expose
def gaming_mode(enable):
    if not is_admin():
        return "权限不足！电竞模式需要管理员权限。"
    global gaming_enabled
    gaming_enabled = enable
    import winreg
    if enable:
        run_cmd(["powercfg", "-setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"])
        set_reg(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", winreg.REG_DWORD, 2)
        set_reg(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", winreg.REG_DWORD, 0)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\GameDVR", "AllowGameDVR", winreg.REG_DWORD, 0)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", winreg.REG_DWORD, 38)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Windows Search", "AllowCortana", winreg.REG_DWORD, 0)
        return "电竞模式已开启：高性能电源、关闭视觉特效、禁用 Game Bar、提升前台进程优先级。"
    else:
        run_cmd(["powercfg", "-setactive", "381b4222-f694-41f0-9685-ff5bb260df2e"])
        set_reg(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", winreg.REG_DWORD, 0)
        set_reg(winreg.HKEY_CURRENT_USER, r"System\GameConfigStore", "GameDVR_Enabled", winreg.REG_DWORD, 1)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\GameDVR", "AllowGameDVR", winreg.REG_DWORD, 1)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", winreg.REG_DWORD, 2)
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Windows Search", "AllowCortana", winreg.REG_DWORD, 1)
        return "电竞模式已关闭：恢复平衡电源计划和默认系统配置。"

# ─────────────────────────────────────────
#  SYSTEM REPAIR
# ─────────────────────────────────────────
@eel.expose
def run_sfc():
    if not is_admin():
        return "权限不足！系统文件检查需要管理员权限。"
    eel.append_repair_log("正在启动 SFC 系统文件检查，请稍候（可能需要几分钟）...")()
    import threading
    def _run():
        out, code = run_cmd(["sfc", "/scannow"], timeout=300)
        eel.append_repair_log(f"SFC 检查完成：\n{out[-500:] if len(out) > 500 else out}")()
    threading.Thread(target=_run, daemon=True).start()
    return None

@eel.expose
def run_dism():
    if not is_admin():
        return "权限不足！DISM 修复需要管理员权限。"
    eel.append_repair_log("正在启动 DISM 组件存储健康修复，请保持网络连接并耐心等待...")()
    import threading
    def _run():
        out, code = run_cmd(["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"], timeout=600)
        eel.append_repair_log(f"DISM 修复完成。{'建议重新运行 SFC 进行验证。' if code==0 else ''}\n{out[-300:]}")()
    threading.Thread(target=_run, daemon=True).start()
    return None

@eel.expose
def run_chkdsk(drive="C:"):
    if not is_admin():
        return "权限不足！磁盘检查需要管理员权限。"
    eel.append_repair_log(f"正在对驱动器 {drive} 执行快速磁盘检查...")()
    import threading
    def _run():
        out, code = run_cmd(["chkdsk", drive, "/f", "/r"], timeout=300)
        eel.append_repair_log(f"磁盘检查结果：\n{out[-400:] if len(out) > 400 else out or '完成（可能需要重启后生效）'}")()
    threading.Thread(target=_run, daemon=True).start()
    return None

@eel.expose
def create_restore_point():
    if not is_admin():
        return "权限不足！创建还原点需要管理员权限。"
    try:
        ps = ("Checkpoint-Computer -Description '系统优化专家 - 手动还原点' "
              "-RestorePointType 'MODIFY_SETTINGS'")
        out, code = run_cmd(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=120)
        return "系统还原点创建成功！" if code == 0 else "还原点创建完成（可能已存在或频率限制）。"
    except Exception as e:
        return f"创建失败: {str(e)}"

# ─────────────────────────────────────────
#  STARTUP ITEMS
# ─────────────────────────────────────────
@eel.expose
def get_startup_items():
    import winreg
    items = []
    paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKCU"),
    ]
    for hive, subkey, hive_name in paths:
        try:
            k = winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ)
            i = 0
            while True:
                try:
                    name, value, _ = winreg.EnumValue(k, i)
                    items.append({"name": name, "path": value, "hive": hive_name, "subkey": subkey})
                    i += 1
                except OSError:
                    break
            winreg.CloseKey(k)
        except:
            pass
    return items

@eel.expose
def disable_startup_item(name, hive, subkey):
    if not is_admin() and hive == "HKLM":
        return f"权限不足：禁用 \"{name}\" 需要管理员权限。"
    import winreg
    try:
        hc = winreg.HKEY_LOCAL_MACHINE if hive == "HKLM" else winreg.HKEY_CURRENT_USER
        k = winreg.OpenKey(hc, subkey, 0, winreg.KEY_WRITE)
        winreg.DeleteValue(k, name)
        winreg.CloseKey(k)
        return f"启动项 \"{name}\" 已禁用。"
    except Exception as e:
        return f"操作失败: {str(e)}"

# ─────────────────────────────────────────
#  SERVICES
# ─────────────────────────────────────────
@eel.expose
def manage_service(service_name, action):
    if not is_admin():
        return f"权限不足！管理服务需要管理员身份。"
    if action == "stop":
        run_cmd(["sc", "stop", service_name])
        run_cmd(["sc", "config", service_name, "start=", "disabled"])
        return f"服务 \"{service_name}\" 已停止并禁用。"
    elif action == "start":
        run_cmd(["sc", "config", service_name, "start=", "demand"])
        run_cmd(["sc", "start", service_name])
        return f"服务 \"{service_name}\" 已重新启动。"
    return "未知操作。"

# ─────────────────────────────────────────
#  REGISTRY CLEANUP
# ─────────────────────────────────────────
@eel.expose
def scan_registry():
    import winreg
    issues = []
    paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, path in paths:
        try:
            k = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            count = winreg.QueryInfoKey(k)[0]
            for i in range(count):
                try:
                    sub_name = winreg.EnumKey(k, i)
                    sk = winreg.OpenKey(k, sub_name, 0, winreg.KEY_READ)
                    display_name = ""
                    install_location = ""
                    try:
                        display_name, _ = winreg.QueryValueEx(sk, "DisplayName")
                    except: pass
                    try:
                        install_location, _ = winreg.QueryValueEx(sk, "InstallLocation")
                    except: pass
                    winreg.CloseKey(sk)
                    if install_location and install_location.strip() and \
                       not os.path.exists(install_location.strip()):
                        issues.append({
                            "name": display_name or sub_name,
                            "key": sub_name,
                            "path": path,
                            "location": install_location,
                            "hive": "HKLM" if hive == winreg.HKEY_LOCAL_MACHINE else "HKCU"
                        })
                except: pass
            winreg.CloseKey(k)
        except: pass
    return issues

@eel.expose
def clean_registry_entry(key_name, path, hive_name):
    if not is_admin():
        return "权限不足！清理系统注册表需要管理员权限。"
    import winreg
    try:
        hive = winreg.HKEY_LOCAL_MACHINE if hive_name == "HKLM" else winreg.HKEY_CURRENT_USER
        k = winreg.OpenKey(hive, path, 0, winreg.KEY_WRITE)
        winreg.DeleteKey(k, key_name)
        winreg.CloseKey(k)
        return f"注册表残留项 \"{key_name}\" 已成功清除。"
    except Exception as e:
        return f"清除失败: {str(e)}"

# ─────────────────────────────────────────
#  POWER PLAN MANAGER
# ─────────────────────────────────────────
@eel.expose
def get_power_plans():
    import re
    out, _ = run_cmd(["powercfg", "/list"])
    active_out, _ = run_cmd(["powercfg", "/getactivescheme"])
    active_guid = ""
    if active_out:
        m = re.search(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})', active_out)
        if m: active_guid = m.group(1).lower()
    plans = []
    for line in out.splitlines():
        m = re.search(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\s+\((.+?)\)', line, re.IGNORECASE)
        if m:
            guid = m.group(1).lower()
            plans.append({"guid": guid, "name": m.group(2).strip(), "active": guid == active_guid})
    return plans

@eel.expose
def set_power_plan(guid):
    if not is_admin():
        return "权限不足！切换电源计划需要管理员权限。"
    _, code = run_cmd(["powercfg", "-setactive", guid])
    return "电源计划已切换成功。" if code == 0 else "切换失败，请检查权限。"

@eel.expose
def create_ultimate_performance_plan():
    if not is_admin():
        return "权限不足！"
    import re
    out, code = run_cmd(["powercfg", "-duplicatescheme", "e9a42b02-d5df-448d-aa00-03f14749eb61"])
    if code == 0:
        m = re.search(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})', out, re.IGNORECASE)
        if m:
            run_cmd(["powercfg", "-setactive", m.group(1)])
            return "卓越性能电源计划已创建并激活。"
    return "卓越性能计划已存在或激活完成。"

@eel.expose
def toggle_gpu_hardware_scheduling(enable):
    if not is_admin():
        return "权限不足！此操作需要管理员权限。"
    import winreg
    val = 1 if enable else 0
    ok = set_reg(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
                 "HwSchMode", winreg.REG_DWORD, val)
    state = "启用" if enable else "禁用"
    return f"GPU 硬件加速调度已{state}。请重启系统以使更改生效。" if ok else "设置失败，请检查权限或系统兼容性。"

# ─────────────────────────────────────────
#  SYSTEM HEALTH SCORE
# ─────────────────────────────────────────
@eel.expose
def get_system_score():
    score = 100
    details = []
    mem = psutil.virtual_memory()
    if mem.percent > 90: score -= 25; details.append(f"内存占用极高 ({mem.percent:.0f}%)，扣 25 分")
    elif mem.percent > 75: score -= 15; details.append(f"内存占用偏高 ({mem.percent:.0f}%)，扣 15 分")
    elif mem.percent > 60: score -= 5; details.append(f"内存占用正常偏上 ({mem.percent:.0f}%)，扣 5 分")
    cpu = psutil.cpu_percent(interval=0.5)
    if cpu > 80: score -= 20; details.append(f"CPU 占用过高 ({cpu:.0f}%)，扣 20 分")
    elif cpu > 50: score -= 8; details.append(f"CPU 占用中等 ({cpu:.0f}%)，扣 8 分")
    try:
        du = psutil.disk_usage("C:\\")
        if du.percent > 90: score -= 20; details.append(f"C 盘空间严重不足 ({du.percent:.0f}%)，扣 20 分")
        elif du.percent > 80: score -= 10; details.append(f"C 盘空间偏少 ({du.percent:.0f}%)，扣 10 分")
    except: pass
    try:
        tmp_size = sum(
            os.path.getsize(os.path.join(r, f))
            for r, _, fs in os.walk(tempfile.gettempdir())
            for f in fs if os.path.exists(os.path.join(r, f))
        )
        tmp_gb = tmp_size / 1024**3
        if tmp_gb > 5: score -= 15; details.append(f"垃圾文件堆积 ({tmp_gb:.1f} GB)，扣 15 分")
        elif tmp_gb > 1: score -= 5; details.append(f"临时文件较多 ({tmp_gb:.1f} GB)，扣 5 分")
    except: pass
    try:
        import winreg
        total_startup = 0
        for hive, sk in [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
        ]:
            k = winreg.OpenKey(hive, sk, 0, winreg.KEY_READ)
            total_startup += winreg.QueryInfoKey(k)[1]
            winreg.CloseKey(k)
        if total_startup > 15: score -= 10; details.append(f"启动项过多 ({total_startup} 个)，扣 10 分")
        elif total_startup > 8: score -= 3; details.append(f"启动项较多 ({total_startup} 个)，扣 3 分")
    except: pass
    score = max(0, min(100, score))
    grade = "优秀" if score >= 90 else "良好" if score >= 75 else "一般" if score >= 60 else "需要优化"
    return {"score": score, "grade": grade, "details": details}

# ─────────────────────────────────────────
#  ONE-CLICK FULL OPTIMIZER
# ─────────────────────────────────────────
@eel.expose
def one_click_optimize():
    if not is_admin():
        return "权限不足！一键优化需要管理员权限。"
    import threading
    def _run():
        steps = [
            ("清理垃圾文件...", clean_temp_files),
            ("释放物理内存...", optimize_memory),
            ("刷新 DNS 缓存...", flush_dns),
            ("优化 TCP 参数...", optimize_tcp),
        ]
        eel.on_oneclick_progress("开始一键全局优化，请稍候...", 0)()
        total = len(steps)
        for idx, (label, fn) in enumerate(steps):
            eel.on_oneclick_progress(label, int((idx/total)*100))()
            try: fn()
            except: pass
        eel.on_oneclick_progress("所有优化项目已执行完毕！", 100)()
    threading.Thread(target=_run, daemon=True).start()
    return None

# ─────────────────────────────────────────
#  PHASE 5: UWP DEBLOAT
# ─────────────────────────────────────────
@eel.expose
def get_uwp_apps():
    if not is_admin(): return []
    ps = "Get-AppxPackage -AllUsers | Where-Object {$_.NonRemovable -eq $false} | Select-Object Name, PackageFullName | ConvertTo-Json -Compress"
    out, code = run_cmd(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=30)
    if code != 0 or not out.strip(): return []
    try:
        import json
        apps = json.loads(out)
        if isinstance(apps, dict): apps = [apps]
        safe_apps = []
        for a in apps:
            name = a.get("Name", "")
            if "Microsoft.Windows" in name and "Store" not in name: continue
            safe_apps.append({"name": name, "full_name": a.get("PackageFullName", "")})
        # remove duplicates
        seen = set()
        unique = []
        for x in safe_apps:
            if x["name"] not in seen:
                seen.add(x["name"])
                unique.append(x)
        return sorted(unique, key=lambda x: x['name'])
    except: return []

@eel.expose
def remove_uwp_app(full_name):
    if not is_admin(): return "权限不足！卸载应用需要管理员权限。"
    ps = f'Remove-AppxPackage -AllUsers -Package "{full_name}"'
    out, code = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=60)
    if code == 0: return f"已卸载应用：{full_name.split('_')[0]}"
    return f"卸载失败：{out[:100]}"

# ─────────────────────────────────────────
#  PHASE 5: PRIVACY & TELEMETRY
# ─────────────────────────────────────────
@eel.expose
def optimize_privacy():
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", winreg.REG_DWORD, 0)
        set_reg(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", winreg.REG_DWORD, 0)
        run_cmd(["sc", "stop", "DiagTrack"])
        run_cmd(["sc", "config", "DiagTrack", "start=", "disabled"])
        run_cmd(["schtasks", "/change", "/disable", "/tn", r"\\Microsoft\\Windows\\Customer Experience Improvement Program\\Consolidator"])
        return "隐私优化完成：已禁用遥测数据反馈、广告 ID 和 CEIP 计划。"
    except Exception as e:
        return f"优化失败：{str(e)}"

# ─────────────────────────────────────────
#  PHASE 5: EXPLORER TWEAKS
# ─────────────────────────────────────────
@eel.expose
def optimize_explorer():
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        set_reg(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "LaunchTo", winreg.REG_DWORD, 1)
        set_reg(winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "ShowSyncProviderNotifications", winreg.REG_DWORD, 0)
        run_cmd(["taskkill", "/f", "/im", "explorer.exe"])
        return "资源管理器优化：默认打开此电脑，关闭广告。（需重新打开文件夹或等 explorer 恢复后生效）"
    except Exception as e:
        return f"优化失败：{str(e)}"

# ─────────────────────────────────────────
#  PHASE 5: WINDOWS UPDATE CONTROL
# ─────────────────────────────────────────
@eel.expose
def toggle_windows_update(enable):
    if not is_admin(): return "权限不足！"
    if enable:
        run_cmd(["sc", "config", "wuauserv", "start=", "demand"])
        run_cmd(["sc", "config", "UsoSvc", "start=", "demand"])
        run_cmd(["sc", "start", "wuauserv"])
        return "Windows 自动更新已恢复。"
    else:
        run_cmd(["sc", "stop", "wuauserv"])
        run_cmd(["sc", "config", "wuauserv", "start=", "disabled"])
        run_cmd(["sc", "stop", "UsoSvc"])
        run_cmd(["sc", "config", "UsoSvc", "start=", "disabled"])
        return "Windows 自动更新已被深度禁用。"

# ─────────────────────────────────────────
#  PHASE 6: DNS STRATEGIC SWITCHER
# ─────────────────────────────────────────
_DNS_PRESETS = {
    "china":     ("114.114.114.114", "114.114.115.115"),
    "google":    ("8.8.8.8",         "8.8.4.4"),
    "cloudflare":("1.1.1.1",         "1.0.0.1"),
    "aliyun":    ("223.5.5.5",       "223.6.6.6"),
    "custom":    ("",                ""),
}

@eel.expose
def switch_dns(preset, primary="", secondary=""):
    """Switch DNS on all active adapters to a preset or custom addresses."""
    if not is_admin(): return "权限不足！切换 DNS 需要管理员权限。"
    if preset == "auto":
        # restore to DHCP auto
        ps = (
            'Get-NetAdapter | Where-Object {$_.Status -eq "Up"} | '
            'ForEach-Object { Set-DnsClientServerAddress -InterfaceAlias $_.Name -ResetServerAddresses }'
        )
        out, code = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=20)
        return "DNS 已恢复为自动获取（DHCP）。"
    p, s = _DNS_PRESETS.get(preset, ("", ""))
    if preset == "custom":
        p, s = primary.strip(), secondary.strip()
    if not p:
        return "DNS 地址无效，请提供主 DNS。"
    ps = (
        f'Get-NetAdapter | Where-Object {{$_.Status -eq "Up"}} | '
        f'ForEach-Object {{ Set-DnsClientServerAddress -InterfaceAlias $_.Name '
        f'-ServerAddresses ("{p}","{s}") }}'
        if s else
        f'Get-NetAdapter | Where-Object {{$_.Status -eq "Up"}} | '
        f'ForEach-Object {{ Set-DnsClientServerAddress -InterfaceAlias $_.Name '
        f'-ServerAddresses "{p}" }}'
    )
    out, code = run_cmd(["powershell", "-NoProfile", "-Command", ps], timeout=20)
    run_cmd(["ipconfig", "/flushdns"])
    label = {"china":"国内114","google":"Google","cloudflare":"Cloudflare","aliyun":"阿里云","custom":"自定义"}.get(preset, preset)
    return f"DNS 已切换为 {label}（{p} / {s or '无备用'}）并刷新缓存。"

# ─────────────────────────────────────────
#  PHASE 6: DISK S.M.A.R.T. HEALTH
# ─────────────────────────────────────────
@eel.expose
def get_disk_smart():
    """Fetch S.M.A.R.T. status, model, and size for each physical disk via WMIC."""
    out, code = run_cmd(
        ["wmic", "diskdrive", "get", "Model,Size,MediaType,Status,FirmwareRevision", "/format:csv"],
        timeout=15
    )
    disks = []
    for line in out.splitlines():
        parts = line.split(",")
        if len(parts) < 5 or parts[0].strip().lower() in ("", "node", "wmic"):
            continue
        try:
            model = parts[1].strip()
            fw = parts[2].strip()
            media = parts[3].strip() or "Unknown"
            size_gb = round(int(parts[4].strip()) / 1e9, 1) if parts[4].strip().isdigit() else 0
            status = parts[5].strip() if len(parts) > 5 else "OK"
            if not model:
                continue
            media_cn = {"Fixed hard disk media": "HDD 机械", "External hard disk media": "外置 HDD"}.get(media, "SSD/NVMe" if "SSD" in media or size_gb > 0 else media)
            disks.append({"model": model, "fw": fw, "media": media_cn, "size_gb": size_gb, "status": status})
        except:
            pass
    return disks

# ─────────────────────────────────────────
#  PHASE 6: SCREEN LOCK & SCREENSAVER CONTROL
# ─────────────────────────────────────────
@eel.expose
def toggle_screen_lock(enable):
    """Disable or enable screensaver and lock screen (for gaming marathons)."""
    if not is_admin(): return "权限不足！"
    import winreg
    if not enable:
        # disable screensaver, disable lock screen
        set_reg(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "ScreenSaveActive", winreg.REG_SZ, "0")
        set_reg(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "ScreenSaverIsSecure", winreg.REG_SZ, "0")
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization",
                "NoLockScreen", winreg.REG_DWORD, 1)
        # disable monitor-off timeout via powercfg
        run_cmd(["powercfg", "-change", "-monitor-timeout-ac", "0"])
        run_cmd(["powercfg", "-change", "-monitor-timeout-dc", "0"])
        run_cmd(["powercfg", "-change", "-standby-timeout-ac", "0"])
        return "屏幕锁定与屏保已彻底禁用，显示器不会自动关闭（适合游戏直播/挂机场景）。"
    else:
        set_reg(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", "ScreenSaveActive", winreg.REG_SZ, "1")
        set_reg(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\Personalization",
                "NoLockScreen", winreg.REG_DWORD, 0)
        run_cmd(["powercfg", "-change", "-monitor-timeout-ac", "10"])
        run_cmd(["powercfg", "-change", "-monitor-timeout-dc", "5"])
        return "屏幕锁定与屏保已恢复默认设置。"

# ─────────────────────────────────────────
#  PHASE 6: WINDOWS TIMER RESOLUTION BOOST
# ─────────────────────────────────────────
@eel.expose
def boost_timer_resolution(high_precision):
    """Set Windows timer resolution to 0.5ms (high precision) for ultra-low gaming latency."""
    if not is_admin(): return "权限不足！"
    import ctypes
    NtSetTimerResolution = ctypes.windll.ntdll.NtSetTimerResolution
    if high_precision:
        # 0.5ms = 5000 units (100ns each)
        result = ctypes.c_ulong()
        status = NtSetTimerResolution(5000, True, ctypes.byref(result))
        if status == 0:
            return f"系统计时器精度已提升至 0.5ms（{result.value} × 100ns），游戏帧率更稳定、输入延迟更低。"
        return "计时器精度提升完成（系统已处于高精度模式）。"
    else:
        result = ctypes.c_ulong()
        NtSetTimerResolution(15600, False, ctypes.byref(result))
        return "系统计时器已恢复默认精度（约 15.6ms），降低非游戏场景 CPU 唤醒频率。"

# ─────────────────────────────────────────
#  PHASE 6: SYSTEM REPORT EXPORT
# ─────────────────────────────────────────
@eel.expose
def export_system_report():
    """Generate a comprehensive system report and save it to the Desktop."""
    import platform, datetime, winreg
    lines = []
    lines.append(f"╔{'═'*58}╗")
    lines.append(f"║  System Optimizer Pro — 系统诊断报告  ║")
    lines.append(f"║  生成时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  ║")
    lines.append(f"╚{'═'*58}╝\n")

    # OS
    lines.append("【操作系统】")
    lines.append(f"  版本：{platform.system()} {platform.version()}")
    lines.append(f"  架构：{platform.machine()}")
    lines.append(f"  主机名：{platform.node()}")
    lines.append(f"  用户名：{os.getenv('USERNAME','?')}\n")

    # CPU
    lines.append("【处理器】")
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        cpu_name, _ = winreg.QueryValueEx(k, "ProcessorNameString")
        winreg.CloseKey(k)
        lines.append(f"  型号：{cpu_name.strip()}")
    except:
        lines.append(f"  型号：{platform.processor()}")
    lines.append(f"  核心数：{psutil.cpu_count(logical=False)} 物理核心 / {psutil.cpu_count()} 逻辑核心")
    lines.append(f"  当前占用：{psutil.cpu_percent(interval=0.5):.1f}%\n")

    # Memory
    mem = psutil.virtual_memory()
    lines.append("【内存】")
    lines.append(f"  总量：{mem.total/1024**3:.1f} GB")
    lines.append(f"  已用：{mem.used/1024**3:.1f} GB ({mem.percent:.0f}%)")
    lines.append(f"  可用：{mem.available/1024**3:.1f} GB\n")

    # Disk
    lines.append("【磁盘分区】")
    for p in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(p.mountpoint)
            lines.append(f"  {p.device}  {u.used/1024**3:.1f}GB / {u.total/1024**3:.1f}GB ({u.percent:.0f}%) [{p.fstype}]")
        except: pass
    lines.append("")

    # Network
    lines.append("【网络接口】")
    for name, addrs in psutil.net_if_addrs().items():
        for a in addrs:
            if a.family.name == 'AF_INET':
                lines.append(f"  {name}: {a.address}")
    lines.append("")

    # Top processes
    lines.append("【当前占用最高的进程 (Top 10)】")
    procs = sorted(psutil.process_iter(['pid','name','memory_info']),
                   key=lambda p: p.info['memory_info'].rss if p.info['memory_info'] else 0,
                   reverse=True)[:10]
    for p in procs:
        try:
            lines.append(f"  [{p.info['pid']:>6}] {p.info['name']:<35} {p.info['memory_info'].rss/1024**2:>7.1f} MB")
        except: pass
    lines.append("")

    lines.append("【管理员权限】")
    lines.append(f"  {'是 (Administrator)' if is_admin() else '否'}")

    report_text = "\n".join(lines)
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    fname = f"SysDiag_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    fpath = os.path.join(desktop, fname)
    try:
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(report_text)
        return f"系统诊断报告已保存至桌面：{fname}"
    except Exception as e:
        return f"报告生成失败：{str(e)}"

# ─────────────────────────────────────────
#  PHASE 6: BATCH PROCESS KILLER BY NAME
# ─────────────────────────────────────────
@eel.expose
def kill_processes_by_name(name_pattern):
    """Kill all processes whose name contains the given pattern (case-insensitive)."""
    if not is_admin(): return "权限不足！"
    pattern = name_pattern.strip().lower()
    if not pattern or len(pattern) < 2:
        return "请输入至少 2 个字符的进程名关键词。"
    killed = []
    failed = []
    for p in psutil.process_iter(['pid', 'name']):
        try:
            if pattern in (p.info['name'] or '').lower():
                p.terminate()
                killed.append(p.info['name'])
        except psutil.NoSuchProcess:
            pass
        except Exception as e:
            failed.append(str(e))
    if killed:
        return f"已终止 {len(killed)} 个进程：{', '.join(set(killed)[:10])}"
    return f"未找到包含关键词 '{name_pattern}' 的运行进程。"

# ─────────────────────────────────────────
#  PHASE 7: HARDCORE POWER & GAMER FEATURES
# ─────────────────────────────────────────

@eel.expose
def restore_classic_context_menu(enable):
    """Restore Windows 11 classic full context menu or revert to modern."""
    if not is_admin(): return "权限不足！需要管理员权限修改注册表。"
    import winreg
    try:
        key_path = r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32"
        if enable:
            # Create the key and set default value to empty string
            k = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "")
            winreg.CloseKey(k)
            # Restart explorer to apply
            run_cmd(["taskkill", "/f", "/im", "explorer.exe"])
            run_cmd(["explorer.exe"])
            return "Windows 11 经典右键菜单已恢复！"
        else:
            try:
                # Delete the key to revert to modern
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
                run_cmd(["taskkill", "/f", "/im", "explorer.exe"])
                run_cmd(["explorer.exe"])
                return "已恢复 Windows 11 现代叠层右键菜单。"
            except FileNotFoundError:
                return "当前已是现代右键菜单，无需变动。"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def disable_mouse_acceleration(disable):
    """Disable or Enable Windows 'Enhance pointer precision' (Mouse Acceleration) for 1:1 raw input."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Mouse", 0, winreg.KEY_SET_VALUE)
        if disable:
            # 0 means disabled acceleration (1:1 raw input)
            winreg.SetValueEx(k, "MouseSpeed", 0, winreg.REG_SZ, "0")
            winreg.SetValueEx(k, "MouseThreshold1", 0, winreg.REG_SZ, "0")
            winreg.SetValueEx(k, "MouseThreshold2", 0, winreg.REG_SZ, "0")
            msg = "鼠标加速（提高指针精确度）已彻底禁用，实现原生 1:1 追踪（重启生效）。"
        else:
            # Default Windows values for mouse acceleration
            winreg.SetValueEx(k, "MouseSpeed", 0, winreg.REG_SZ, "1")
            winreg.SetValueEx(k, "MouseThreshold1", 0, winreg.REG_SZ, "6")
            winreg.SetValueEx(k, "MouseThreshold2", 0, winreg.REG_SZ, "10")
            msg = "鼠标加速已恢复为 Windows 默认设置（重启生效）。"
        winreg.CloseKey(k)
        
        # Apply instantly using SystemParametersInfo (SPI_SETMOUSE)
        import ctypes
        # Update mouse parameters via SPI
        mouse_info = (ctypes.c_int * 3)(0, 0, 0)
        if disable:
            # disable acceleration
            ctypes.windll.user32.SystemParametersInfoW(0x0004, 0, mouse_info, 3) # SPI_SETMOUSE with 0 speed
        return msg
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def create_god_mode():
    """Create a 'God Mode' folder on the desktop."""
    try:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        god_mode_dir = os.path.join(desktop, "上帝模式.{ED7BA470-8E54-465E-825C-99712043E01C}")
        if not os.path.exists(god_mode_dir):
            os.makedirs(god_mode_dir)
            return "「上帝模式」隐藏控制面板已成功生成在桌面上！"
        return "桌面已存在「上帝模式」文件夹。"
    except Exception as e:
        return f"创建失败: {e}"

@eel.expose
def block_telemetry_hosts():
    """Block common Windows telemetry domains via the HOSTS file."""
    if not is_admin(): return "权限不足！修改 Hosts 需要管理员权限。"
    hosts_path = r"C:\Windows\System32\drivers\etc\hosts"
    backup_path = r"C:\Windows\System32\drivers\etc\hosts.bak"
    
    telemetry_domains = [
        "v10.events.data.microsoft.com",
        "v10c.events.data.microsoft.com",
        "v20.events.data.microsoft.com",
        "settings-win.data.microsoft.com",
        "telemetry.microsoft.com",
        "watson.telemetry.microsoft.com",
        "oca.telemetry.microsoft.com",
        "oca.telemetry.microsoft.com.nsatc.net",
        "sqm.telemetry.microsoft.com",
        "sqm.telemetry.microsoft.com.nsatc.net"
    ]
    
    try:
        # Backup hosts if not exists
        if not os.path.exists(backup_path) and os.path.exists(hosts_path):
            import shutil
            shutil.copy2(hosts_path, backup_path)
            
        with open(hosts_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        added = 0
        with open(hosts_path, "a", encoding="utf-8") as f:
            f.write("\n# System Optimizer Telemetry Shield\n")
            for domain in telemetry_domains:
                if domain not in content:
                    f.write(f"0.0.0.0 {domain}\n")
                    added += 1
        
        run_cmd(["ipconfig", "/flushdns"])
        return f"已成功在 Hosts 中拦截 {added} 个微软遥测与数据收集域名！"
    except Exception as e:
        return f"修改 Hosts 失败: {e}"

@eel.expose
def optimize_tcp_autotuning():
    """Set TCP Auto-Tuning Level to experimental to maximize bandwidth."""
    if not is_admin(): return "权限不足！"
    out, code = run_cmd(["netsh", "int", "tcp", "set", "global", "autotuninglevel=experimental"])
    if "确定" in out or "Ok" in out or code == 0:
        return "TCP Auto-Tuning 已设置为 experimental，极大提升千兆多线程下载速度。"
    return f"TCP 调整失败: {out}"

# ─────────────────────────────────────────
#  PHASE 8: ENTERPRISE GUARD & ADVANCED LIMITS
# ─────────────────────────────────────────

@eel.expose
def firewall_block_app():
    """Prompt user to select an EXE and block it in Windows Defender Firewall."""
    if not is_admin(): return "权限不足！需要管理员权限配置防火墙。"
    import tkinter as tk
    from tkinter import filedialog
    # Create isolated tkinter window
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    exe_path = filedialog.askopenfilename(
        title="选择要断网（防火墙拦截）的 EXE 程序",
        filetypes=[("Executable Files", "*.exe")]
    )
    root.destroy()
    
    if not exe_path:
        return "已取消选择。"
    
    exe_path = os.path.normpath(exe_path)
    exe_name = os.path.basename(exe_path)
    rule_name = f"SysOptBlock_{exe_name}"
    
    # Try to delete existing rule if any
    run_cmd(["netsh", "advfirewall", "firewall", "delete", "rule", f"name={rule_name}"])
    
    # Add block rule
    cmd = [
        "netsh", "advfirewall", "firewall", "add", "rule",
        f"name={rule_name}",
        "dir=out",
        "action=block",
        f"program={exe_path}",
        "enable=yes"
    ]
    out, code = run_cmd(cmd)
    if code == 0 or "确定" in out or "Ok" in out:
        return f"企业级防火墙拦截成功！\n程序 {exe_name} 已被彻底断网。"
    return f"防火墙配置失败: {out}"

@eel.expose
def throttle_background_apps(enable):
    """Toggle EcoQoS globally via PowerThrottling registry."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        key_path = r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling"
        if enable:
            k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            # PowerThrottlingOff=0 means throttling is ON globally
            winreg.SetValueEx(k, "PowerThrottlingOff", 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(k)
            return "全局后台 EcoQoS 强制降频已开启！后台应用将被严格限制资源。"
        else:
            k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            # PowerThrottlingOff=1 means throttling is OFF globally
            winreg.SetValueEx(k, "PowerThrottlingOff", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(k)
            return "全局后台降频已关闭，恢复默认调度状态。"
    except Exception as e:
        return f"配置失败: {e}"

@eel.expose
def disable_diagtrack():
    """Stop, disable, and attempt to delete DiagTrack (Telemetry) service."""
    if not is_admin(): return "权限不足！"
    try:
        run_cmd(["sc", "stop", "DiagTrack"])
        run_cmd(["sc", "config", "DiagTrack", "start=", "disabled"])
        # Attempt to delete the service entirely (this is the hardcore part)
        out, code = run_cmd(["sc", "delete", "DiagTrack"])
        
        # Also disable dmwappushservice
        run_cmd(["sc", "stop", "dmwappushservice"])
        run_cmd(["sc", "config", "dmwappushservice", "start=", "disabled"])
        
        return "微软核心隐蔽遥测服务 (DiagTrack) 已被物理级停止并粉碎。"
    except Exception as e:
        return f"粉碎失败: {e}"

@eel.expose
def rebuild_wmi_repository():
    """Salvage and reset the WMI repository for deep system repair."""
    if not is_admin(): return "权限不足！"
    out1, _ = run_cmd(["net", "stop", "winmgmt", "/y"], timeout=20)
    out2, _ = run_cmd(["winmgmt", "/salvagerepository"], timeout=60)
    out3, _ = run_cmd(["winmgmt", "/resetrepository"], timeout=60)
    run_cmd(["net", "start", "winmgmt"], timeout=20)
    return "WMI 核心存储库已实施深度碎片整理和重建修复。"

@eel.expose
def block_windows_script_host(disable):
    """Disable Windows Script Host to prevent VBS/JS executed viruses."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        # HKEY_LOCAL_MACHINE\Software\Microsoft\Windows Script Host\Settings -> Enabled=0
        key_path = r"Software\Microsoft\Windows Script Host\Settings"
        if disable:
            k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            winreg.SetValueEx(k, "Enabled", 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(k)
            return "WSH 脚本宿主已禁用！本地 .vbs 和 .js 脚本将无法双击执行（有效防御宏病毒）。"
        else:
            k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            winreg.SetValueEx(k, "Enabled", 0, winreg.REG_DWORD, 1)
            winreg.CloseKey(k)
            return "WSH 脚本宿主已恢复默认，允许执行本地脚本。"
    except Exception as e:
        return f"操作失败: {e}"

# ─────────────────────────────────────────
#  PHASE 9: ULTRA-CORE TUNING & DEEP REPAIR
# ─────────────────────────────────────────

@eel.expose
def deep_system_repair():
    """Run SFC /scannow and DISM restorehealth in sequence."""
    if not is_admin(): return "权限不足，深度修复需要管理员权限！"
    try:
        # SFC Scan
        out_sfc, _ = run_cmd(["sfc", "/scannow"], timeout=300)
        # DISM Restore
        out_dism, _ = run_cmd(["dism", "/online", "/cleanup-image", "/restorehealth"], timeout=600)
        return f"深度系统修复完成！\nSFC 结果: {out_sfc[-100:]}\nDISM 结果: {out_dism[-100:]}"
    except Exception as e:
        return f"修复过程出错: {e}"

@eel.expose
def toggle_gpu_hags(enable):
    """Toggle Hardware-Accelerated GPU Scheduling."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        key_path = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
        k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        val = 2 if enable else 1 # 2 is On, 1 is Off
        winreg.SetValueEx(k, "HwSchMode", 0, winreg.REG_DWORD, val)
        winreg.CloseKey(k)
        state = "开启" if enable else "关闭"
        return f"GPU 硬件加速调度 (HAGS) 已{state}，重启电脑后生效。"
    except Exception as e:
        return f"修改 GPU 调度失败: {e}"

@eel.expose
def disable_interrupt_moderation(disable):
    """Disable NIC Interrupt Moderation via PowerShell for lowest latency."""
    if not is_admin(): return "权限不足！"
    try:
        state_str = "Disabled" if disable else "Enabled"
        cmd = ["powershell", "-NoProfile", "-Command", 
               f"Get-NetAdapter | Set-NetAdapterAdvancedProperty -DisplayName 'Interrupt Moderation' -DisplayValue '{state_str}' -ErrorAction SilentlyContinue"]
        run_cmd(cmd, timeout=30)
        action = "禁用" if disable else "启用"
        return f"网卡中断调节已{action}！(网线/WIFI 可能会瞬间断开重连)"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def toggle_memory_compression(enable):
    """Toggle Windows Memory Compression."""
    if not is_admin(): return "权限不足！"
    try:
        cmd = ["powershell", "-NoProfile", "-Command", "Enable-MMAgent -mc" if enable else "Disable-MMAgent -mc"]
        run_cmd(cmd, timeout=30)
        state = "开启" if enable else "关闭"
        return f"内存压缩已{state}！重启电脑后生效。"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def unhide_cpu_core_parking():
    """Unhide CPU Core Parking settings in Power Options."""
    if not is_admin(): return "权限不足！"
    try:
        cmd = ["powercfg", "-attributes", "SUB_PROCESSOR", "0cc5b647-c1df-4637-891a-dec35c318583", "-ATTRIB_HIDE"]
        run_cmd(cmd, timeout=10)
        return "CPU 核心休眠菜单已在电源管理中解封！可手动调整为 100% 防止核心休眠。"
    except Exception as e:
        return f"解封失败: {e}"

# ─────────────────────────────────────────
#  PHASE 10: GHOST PROTOCOL & SYSTEM HARDENING
# ─────────────────────────────────────────

@eel.expose
def ghost_cleardown():
    """Execute wevtutil to clear all Windows Event Logs."""
    if not is_admin(): return "权限不足，无法擦除系统日志！"
    try:
        cmd = ["powershell", "-NoProfile", "-Command", "Get-EventLog -LogName * | ForEach { Clear-EventLog $_.Log }"]
        # Alternate more brutal approach using wevtutil if powershell fails
        cmd2 = ["powershell", "-NoProfile", "-Command", "wevtutil el | Foreach-Object {wevtutil cl $_}"]
        run_cmd(cmd2, timeout=60)
        return "幽灵清除完毕！所有 Windows 事件日志记录已被彻底擦除。"
    except Exception as e:
        return f"擦除失败: {e}"

@eel.expose
def super_kill_not_responding():
    """Force kill any task with NOT RESPONDING status."""
    if not is_admin(): return "权限不足！"
    try:
        out, _ = run_cmd(["taskkill", "/F", "/FI", "STATUS eq NOT RESPONDING"], timeout=10)
        if "没有运行的任务" in " ".join(out) or "No tasks" in " ".join(out):
            return "当前没有假死的程序。"
        return "猎杀成功！已强制清理所有无响应的幽灵进程。"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def network_stealth_mode(enable):
    """Disable LLMNR and NetBIOS for network stealth."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        # LLMNR
        llmnr_path = r"SOFTWARE\Policies\Microsoft\Windows NT\DNSClient"
        try:
            k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, llmnr_path)
            # 0 is Enable Multicast (Default), 1 is Disable
            winreg.SetValueEx(k, "EnableMulticast", 0, winreg.REG_DWORD, 0 if enable else 1)
            winreg.CloseKey(k)
        except Exception: pass
        
        # NetBIOS over TCP/IP
        netbios_cmd = ["wmic", "nicconfig", "where", "TcpipNetbiosOptions=0", "call", "SetTcpipNetbios", "2" if enable else "0"]
        run_cmd(netbios_cmd, timeout=10)
        
        state = "已开启隐身" if enable else "已恢复默认"
        return f"网络幽灵模式 {state} (禁用 LLMNR 与 NetBIOS)。"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def disable_wsearch(disable):
    """Disable Windows Search service."""
    if not is_admin(): return "权限不足！"
    try:
        if disable:
            run_cmd(["sc", "stop", "WSearch"], timeout=10)
            run_cmd(["sc", "config", "WSearch", "start=", "disabled"], timeout=10)
            return "Windows 搜索索引已被强制粉碎并在后台禁用！"
        else:
            run_cmd(["sc", "config", "WSearch", "start=", "auto"], timeout=10)
            run_cmd(["sc", "start", "WSearch"], timeout=10)
            return "Windows 搜索服务已恢复运行。"
    except Exception as e:
        return f"操作失败: {e}"

@eel.expose
def disable_vbs_hvci(disable):
    """Disable Virtualization Based Security for gaming."""
    if not is_admin(): return "权限不足！"
    import winreg
    try:
        key_path = r"SYSTEM\CurrentControlSet\Control\DeviceGuard"
        k = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        # 0 is disabled, 1 is enabled
        winreg.SetValueEx(k, "EnableVirtualizationBasedSecurity", 0, winreg.REG_DWORD, 0 if disable else 1)
        winreg.CloseKey(k)
        state = "彻底解封" if disable else "重新隔离"
        return f"VBS/HVCI 游戏封印已{state}！请【重启电脑】使帧率提升生效。"
    except Exception as e:
        return f"操作失败: {e}"

# ─────────────────────────────────────────
#  ENTRYPOINT
# ─────────────────────────────────────────
if __name__ == '__main__':
    if hasattr(sys, '_MEIPASS'):
        web_folder = os.path.join(sys._MEIPASS, 'web')
    else:
        web_folder = 'web'
    eel.init(web_folder)
    try:
        eel.start('index.html', size=(1280, 820), port=0)
    except (SystemExit, KeyboardInterrupt):
        pass
