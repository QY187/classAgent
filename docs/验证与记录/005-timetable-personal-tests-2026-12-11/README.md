# 课表模块个人自动化测试与运行证据

本次使用pytest对ClassAgent课表接口及业务逻辑编写23项测试，使用pytest-cov统计课表数据校验模块和业务服务模块的语句覆盖率。测试直接导入`app.modules.timetable`的真实路由、服务及数据模型，通过内存SQLite和测试身份替换隔离运行。

## 2026年12月11日运行结果

| 分组 | 测试项数 | 验证内容 |
|---|---:|---|
| 日期边界 | 5 | 周三开学、学期前后、第一周末、第二周首日及越界周次 |
| 排课规则 | 3 | 单双周共存、按周查询、修改与删除、共享小节冲突、相邻周次 |
| 权限及资源状态 | 3 | 跨账号访问、关联其他账号课程、已删除记录 |
| 输入校验 | 9 | 8组非法排课输入及1项重叠作息设置 |
| 导入流程 | 3 | CSV预览确认、重复导入跳过、批量冲突整批回滚 |
| 合计 | 23 | 23项通过，0项失败，1条依赖弃用警告 |

原始终端统计为`23 passed, 1 warning in 7.35s`，程序退出码为0。JUnit XML包含测试框架记录的总用时7.360秒，计时边界与终端汇总略有差异。

| 覆盖率对象 | 可执行语句 | 已执行语句 | 未执行语句 | 终端显示 |
|---|---:|---:|---:|---:|
| `schemas.py` | 57 | 56 | 1 | 98% |
| `service.py` | 177 | 141 | 36 | 80% |
| 合计 | 234 | 197 | 37 | 84% |

合计语句覆盖率为197/234，即84.19%。未启用分支覆盖率。该结果仅针对上述两个模块；本组未验证登录密码和令牌、PDF/XLS/OCR解析、前端页面或真实PostgreSQL环境。

运行时使用Python 3.12.4、pytest 9.2.0、pytest-cov 7.1.0、coverage 7.18.0、FastAPI 0.115.6、Pydantic 2.14.4及SQLAlchemy 2.0.36。Starlette警告来自`anyio.abc.BlockingPortal`弃用提示。

本次记录对应本地代码版本`79e2e37`。上传前同步到fxy分支`560c2cf`；两版本之间仅涉及前端课表筛选与说明更新，被测后端模块没有变化。后续修改代码后，应重新执行测试并单独记录新一轮结果。

材料迁入仓库后，使用同步后的fxy分支复跑全部23项测试，结果全部通过，语句覆盖率仍为84.19%。复跑输出写入`reruns/`，归档的12月11日原始运行证据保持不变。

## 文件说明

- `test_personal_timetable.py`：测试夹具、样例输入和断言。
- `run_practice.ps1`：按组或整体执行的PowerShell脚本。
- `evidence/2026-12-11/regression.log`：完整运行的原始终端输出。
- `evidence/2026-12-11/results.xml`：JUnit格式测试结果。
- `evidence/2026-12-11/coverage.json`：原始语句覆盖率数据。
- `evidence/2026-12-11/screenshots/`：安装、五组样例及整体运行的7张完整终端截图。
- `evidence/2026-12-11/manifest.json`：文件校验值及结果摘要。

## 在仓库内复现

先准备项目后端依赖及`apps/api/.venv`虚拟环境。以下命令在仓库根目录的PowerShell中执行：

```powershell
$env:PYTHONPATH = (Resolve-Path '.\apps\api').Path
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:PYTHONUTF8 = '1'
$python = '.\apps\api\.venv\Scripts\python.exe'
& $python -m pip install pytest==9.2.0 pytest-cov==7.1.0
& $python -m pytest '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\test_personal_timetable.py' -v
```

也可使用分组脚本：

```powershell
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase dates
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase conflicts
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase permissions
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase parameters
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase imports
& '.\docs\验证与记录\005-timetable-personal-tests-2026-12-11\run_practice.ps1' -Phase regression
```

脚本自动定位仓库中的后端解释器，将新的日志、退出码及覆盖率文件保存至`reruns/`，保留归档证据。`-Python`参数可指定其他已准备好项目依赖的Python解释器。
