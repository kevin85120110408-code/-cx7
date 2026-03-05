# System Optimizer Pro - 终极系统级重构与极客核芯调优引擎 (开源白皮书)

> **"不是所有的清理工具，都能触碰核心。"**
>
> System Optimizer Pro 是一款深度结合 **Python 3 后端** 与 **HTML5/JS 玻璃拟态前端** 的现代化单文件 Windows 系统级调优神器。本项目完全摒弃了传统优化软件表层清理的局限，深入 Windows 底层 Registry (注册表)、WMI 存储库、PowerShell 运行流、网络数据链路层 (NIC)、及 GPU 硬件级调度方案，为追求极致性能的电竞玩家与企业级极管人员打造。

---

## 📑 目录 (Table of Contents)

1. [架构解析 (Architecture & Tech Stack)](#1-架构解析-architecture--tech-stack)
2. [底层交互原理 (Backend-Frontend Bridge)](#2-底层交互原理-backend-frontend-bridge)
3. [核心开发十阶全景图 (The 10-Phase Evolution)](#3-核心开发十阶全景图-the-10-phase-evolution)
   - [Phase 1~3: 基础清理与硬件透视](#phase-13-基础清理与硬件透视)
   - [Phase 4~5: 深度脱水与控制权剥夺 (Debloat & Update Block)](#phase-45-深度脱水与控制权剥夺-debloat--update-block)
   - [Phase 6: 进程猎手与 DNS 穿透](#phase-6-进程猎手与-dns-穿透)
   - [Phase 7: Hardcore 电竞争锋 (Raw Input & HAGS)](#phase-7-hardcore-电竞争锋-raw-input--hags)
   - [Phase 8: 钢铁长城 (企业级防火墙与 WMI 重建)](#phase-8-钢铁长城-企业级防火墙与-wmi-重建)
   - [Phase 9: 终极核芯调优 (Ultra-Core 物理层控制)](#phase-9-终极核芯调优-ultra-core-物理层控制)
   - [Phase 10: 幽灵防卫简本 (Ghost Protocol & Stealth)](#phase-10-幽灵防卫简本-ghost-protocol--stealth)
4. [核心 API 源码解析级文档](#4-核心-api-源码解析级文档)
5. [前端 UI/UI 设计哲学 (Glassmorphism)](#5-前端-uiui-设计哲学-glassmorphism)
6. [单文件无环境编译指南 (PyInstaller Build Guide)](#6-单文件无环境编译指南-pyinstaller-build-guide)
7. [安全性与免责声明](#7-安全性与免责声明)

---

## 1. 架构解析 (Architecture & Tech Stack)

System Optimizer Pro 采取了非传统的前后端分离形态的**桌面端原生化方案**。
在传统的开发中，制作美观的 Windows 桌面应用通常需要 C#/WPF 或沉重的 Electron。为了追求“**美观**”、“**轻量**”和“**拥有极高系统权限**”的完美平衡，本项目选择了：

- **Frontend (前端展示层)**: HTML5, CSS3, Vanilla JS
  - 不依赖任何第三方重型框架 (No React/Vue)。
  - 全局使用 **Glassmorphism (毛玻璃质感)** UI 风格，黑暗模式 (Dark Mode)，并伴随丝滑的贝塞尔曲线 CSS 动画。
  - 使用标准的 DOM 操作进行事件绑定 (`document.addEventListener`)。
- **Backend (底层逻辑层)**: Python 3 (版本需 >= 3.8)
  - 核心模块: `os`, `sys`, `winreg`, `subprocess`, `ctypes`, `psutil`, `shutil`
  - 负责直接通过 `ctypes.windll` 呼叫 Windows API。
  - 直接调用原生 `subprocess` 执行底层的 `sc`, `netsh`, `wevtutil`, `powercfg` 等命令。
- **Bridge (前后端通讯桥梁)**: [Eel](https://github.com/python-eel/Eel) (部分版本使用 PyWebView)
  - Python 的 Eel 库允许启动一个本地的轻量级 HTML/JS 渲染窗口 (基于 Edge Chromium 内核)。
  - 通过 `@eel.expose` 装饰器，直接将 Python 函数暴露给 JavaScript 全局 `window.eel.xxx()` 作用域，实现前后端的零延迟、异步 Promise 通讯。
- **Compiler (打包与分发)**: PyInstaller
  - 通过注入 `--uac-admin` 参数，确保软件一经启动便索要 Administrator 最高权限。
  - 通过 `--add-data` 将 `web` 目录打包至内存虚拟路径 (`_MEIPASS`)，最终输出**单文件绿色免安装 executable (.exe)**。

---

## 2. 底层交互原理 (Backend-Frontend Bridge)

在本项目的主流代码中，JavaScript 和 Python 的界限被完全打破。

**Python 侧 (定义暴露极客接口):**
```python
import eel
import subprocess

@eel.expose
def ghost_cleardown():
    # 强制执行底层 PowerShell 命令
    cmd = ["powershell", "-Command", "wevtutil el | Foreach-Object {wevtutil cl $_}"]
    subprocess.run(cmd, creationflags=subprocess.CREATE_NO_WINDOW)
    return "幽灵清除完毕！"
```

**JavaScript 侧 (UI 按钮触发):**
```javascript
document.getElementById('btn-ghost-clean').addEventListener('click', async () => {
    // 异步等待 Python 执行完毕并在 UI 显示 Toast 通知
    showToast('执行中', '正在全盘擦除事件...', 'info');
    let result = await eel.ghost_cleardown()(); 
    showToast('完毕', result, 'success');
});
```
这种设计模式，使得我们能以不到上百万行的代码，就利用现成 Web 的丰富组件实现了通常只有大型 C++ Qt 项目才能拥有的动画效果，同时保留了直接魔改内核注册表的 Python 极效算力。

---

## 3. 核心开发十阶全景图 (The 10-Phase Evolution)

在这个浩大的工程中，该软件历经了从“常规系统清理助手”直到“终极极客内核控制器”的整整十次重大架构与功能演进。下面是每一代核心模块的开源解密。

### Phase 1~3: 基础清理与硬件透视
项目的起源。涵盖了基本的 C 盘 Temp 垃圾回收、利用 `psutil` 侦测 CPU/内存占用率，以及对基本网络状态（Flush DNS）的调整。
- **涉及 API**: `psutil.cpu_percent()`, `psutil.virtual_memory()`, `socket.gethostbyname()`
- **亮点**: 在网页端动态绘制和显示实时的物理内存与CPU使用率进度条。

### Phase 4~5: 深度脱水与控制权剥夺 (Debloat & Update Block)
面对臃肿的 Windows 11，软件开始夺取控制权。
- **UWP 预制软件拔除 (Debloat)**: 使用 `Get-AppxPackage` 将系统自带的广告应用连根拔起。
- **Windows 更新冻结**: 并不是单纯暂停，而是修改 `wuauserv` 服务的启动项为 `disabled`，同时接管 `DoSvc`。强行剥夺了 Windows 后台偷偷下载更新浪费带宽的权力。
- **广告 ID 粉碎**: 魔改注册表 `AdvertisingInfo`，拒绝微软的用户画像反馈。

### Phase 6: 进程猎手与 DNS 穿透
对于普通任务管理器的无能狂怒，我们在这一层加入了正则表达式**批量杀程 (Batch Process Killer)**。
- 只要输入 "Edge"，所有微软浏览器的后台驻留内存就会被瞬间 `Taskkill /F /IM` 连根终止。
- 集成了阿里、腾讯、Google 等一系列 DNS 的秒切方案，绕过 ISP 的劫持。

### Phase 7: Hardcore 电竞争锋 (Raw Input & HAGS)
开始进入竞技游戏领域的心脏地带。
- **FPS Mouse Raw Input**: 大多玩家不知道 Windows 会有多重鼠标加速度方案。软件通过底层参数将 `MouseThreshold1`, `MouseThreshold2` 全部抹零，让你的手腕滑动和准星移动达到真正 1:1 的机械级硬核映射。
- **TCP Auto-Tuning**: 改写网卡传输层的自适应探测模式 `netsh int tcp set global autotuninglevel=experimental`，解锁千兆光纤的极限传输。

### Phase 8: 钢铁长城 (企业级防火墙与 WMI 重建)
- **企业级应用阻断**: 调用原生的 tkinter 文件选择器，选取任何 `.exe` 破解版或弹窗广告主程序后，通过 `netsh advfirewall firewall add rule`，在防火墙引擎中静默注入一条 `action=block dir=out`（出站阻断）的红牌规则。该程序将永久失去访问互联网的能力。
- **WMI 核心重铸 (Salvage Repository)**: 当基于 WMI 的企业管理端发生不可逆故障时，执行 `/resetrepository` 强行重组。

### Phase 9: 终极核芯调优 (Ultra-Core 物理层控制)
极其暴力的硬件级控制。
- **NIC Interrupt Moderation (网卡中断缓解)**: 很多电竞主板自带网卡为了省 CPU 算力，会把网络包打包传输，造成 2ms~5ms 的暗层延迟。本软件通过 PowerShell 全局拉闸。用 CPU 的冗余占用换来 0 打包延迟的网络环境。
- **Core Parking 解除 (核心休眠)**: 改写全局 GUID `0cc5b647-c1df-4637-891a-dec35c318583` 的 `ATTRIB_HIDE` 掩码。你的 16 核处理器将不再偷偷休眠，拒绝任何核心唤醒时的卡顿。

### Phase 10: 幽灵防卫简本 (Ghost Protocol & Stealth)
黑客防御与最终脱水方案。
- **Ghost Cleardown (幽灵擦除)**: `wevtutil el | Foreach-Object {wevtutil cl $_}`，清空系统数十万条日志。真正的无痕运行。
- **VBS/HVCI 游戏解封**: 修改 `EnableVirtualizationBasedSecurity`。绕过微软强加的虚拟化安全环境层，直接提升吃鸡、CSGO、APEX 等大型游戏高达 10% 的原生 FPS。
- **网络幽灵隐身**: 关闭 LLMNR 与 TCPNetBios。当你处于一家公共咖啡厅的局域网，别人的扫描器将找不到你的 PC。

---

## 4. 核心 API 源码解析级文档

> 优秀的开源不仅是给出代码，更是解释“为什么”。

### 4.1 核心驱动模块 (`is_admin()`)
```python
def is_admin():
    """核查当前进程是否持有提权的 Windows 令牌"""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False
```
**解析**: 所有 Phase 7 到 Phase 10 的功能，如果被系统 UAC 阻挡，都会引发底层的 PermissionError。因此任何调优动作进行前的第一步，就是让 JS 环境获悉 Python 进程是否拥有 Root/Sysadmin 级别的令牌。这也是为什么最终打包必须带有 `--uac-admin` 的根本原因。

### 4.2 隐式进程执行器 (`run_cmd()`)
```python
def run_cmd(args, timeout=15):
    """静默、隐写式地向内核下发执行操作，不弹黑框"""
    import subprocess
    # CREATE_NO_WINDOW: 0x08000000 保证不会出现闪现的 CMD 终端
    result = subprocess.run(
        args, 
        capture_output=True, 
        text=True, 
        creationflags=0x08000000, 
        timeout=timeout
    )
    return result.stdout.strip().split('\n'), result.stderr.strip()
```

---

## 5. 前端 UI/UI 设计哲学 (Glassmorphism)

系统调优往往是危险、枯燥且刻板的。我们在开源该项目时，赋予了其极客美学：
- **深色星际主体背景 (Dark Blue-Grey Tone)**：采用 `#0f172a` 至 `#1e293b` 的渐变，代表着专业与沉稳。
- **侧边栏 (Sidebar Navigation)**：
  - 核心清理分类以蓝色 `#3b82f6` 点缀。
  - “极客专属”使用拉风的霓虹黄 `#eab308`。
  - “企业级防护”及“幽灵协议”采用了警示意味浓重的鲜红 `#ef4444` 与神秘的暗紫 `#a855f7`。
- **Toast 异步回传通知系统**：利用原生 CSS `@keyframes` 过渡，让底层 Python 繁重的操作执行完毕后，拥有如原生 MacOS notification 般顺滑的弹性反馈体验。

---

## 6. 单文件无环境编译指南 (PyInstaller Build Guide)

作为开源项目，如何让无小白用户享受到你的代码才是最核心的。
你不需要让用户去装 `python` 环境、去 `pip install eel`，直接使用 Pyinstaller 封包：

**1. 准备环境 (Windows)**:
```bash
python -m venv venv
.\venv\Scripts\activate
pip install eel psutil pywin32
```

**2. 打包为无壳可执行文件**:
```bash
python -m PyInstaller --onefile --noconsole --uac-admin --add-data "web;web" --name "SystemOptimizerPro" main.py
```
**参数详解**:
- `--onefile`: 将 Python 解释器、所有依赖的 DLL 库、以及你的 `main.py` 压缩为一个单独的孤勇者 `.exe` 文件。
- `--noconsole`: 屏蔽丑陋的黑色 cmd 启动调试窗口，让软件启动如同专业大厂产品。
- `--uac-admin`: 最重要的参数。向生成的 EXE 嵌入 Manifesto 元数据，带有盾牌图标。执行时自动向系统申请 Administrator 提权。
- `--add-data "web;web"`: 将本地存放 HTML/CSS/JS 的目录封存进可执行文件的压缩包内（启动时会释放到操作系统的 `%TEMP%\_MEIxxxxxx` 沙盒里）。

---

## 7. 安全性与免责声明

- **不可逆性**: 本软件中的 `ghost_cleardown` (消除系统所有日志)，以及 `disable_vbs_hvci` (禁用基于虚拟化的系统内核保障) 和系统核心粉碎机制，将会改变系统原始状态。
- **免责条款 (License Constraint)**: 本开源代码基于 **MIT License** 分发。开发者及贡献者对该源代码被用于任何恶意生产环境、局域网隐身渗透破坏、或错误删除重要企业防火墙策略而造成的任何后果，概不承担任何直接或连带的法律、经济责任。
- **极客本旨**: 开发此软件的唯一初衷，是夺回计算机使用者的**系统最高裁量权**，找回本该属于我们硬件的全部帧率。

---
> *Written by Antigravity, Open-Sourced for the Geeks, Devised for the Gamers.*
> *End of Document.*
