<#
.SYNOPSIS
    项目重组回滚脚本 - 逆序恢复所有重组操作
.DESCRIPTION
    运行前需要用户输入确认。按逆序恢复移动/创建操作。
    不覆盖现有文件，冲突时写入 rollback_conflicts.csv。
.NOTES
    版本: 1.0
    日期: 2026-06-22
    项目: D:\workspace\cogalpha-factor-mining-clean
#>

# 回滚项目路径
$PROJECT_PATH = "D:\workspace\cogalpha-factor-mining-clean"
$CONFLICT_LOG = Join-Path $PROJECT_PATH "00_project_control\rollback\rollback_conflicts.csv"
$ROLLBACK_LOG = Join-Path $PROJECT_PATH "00_project_control\rollback\rollback_execution.log"

# 验证用户确认
Write-Host "==============================================" -ForegroundColor Yellow
Write-Host "  项目重组回滚脚本" -ForegroundColor Yellow
Write-Host "==============================================" -ForegroundColor Yellow
Write-Host ""
Write-Host "此脚本将逆序恢复以下操作：" -ForegroundColor Cyan
Write-Host "  1. 删除所有生成的报告文件" -ForegroundColor Gray
Write-Host "  2. 删除所有新建的标准化目录" -ForegroundColor Gray
Write-Host ""
Write-Host "注意：不会恢复已修改的 git 跟踪文件。" -ForegroundColor Red
Write-Host ""

$confirmation = Read-Host "确定要执行回滚？(输入 YES 确认)"
if ($confirmation -ne "YES") {
    Write-Host "回滚已取消。" -ForegroundColor Yellow
    exit 0
}

# 初始化冲突日志
"timestamp,action,source,target,reason" | Out-File -FilePath $CONFLICT_LOG -Encoding utf8

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$timestamp $Message" | Out-File -FilePath $ROLLBACK_LOG -Encoding utf8 -Append
    Write-Host $Message
}

Write-Log "=== 回滚开始 ==="

# 逆序操作：先删除报告，再删除目录
# 注意：这里只删除本次重组创建的文件和空目录（如果仍然为空）

# 1. 删除生成的报告文件（逆序）
$reportsToDelete = @(
    "00_project_control\inventory\project_reorg_file_inventory_after.csv",
    "00_project_control\rollback\rollback_project_reorg.ps1",
    "00_project_control\rollback\project_reorg_rollback.csv",
    "00_project_control\runbooks\RUNBOOK_PROJECT_REORG.md",
    "00_project_control\runbooks\RUNBOOK_STAGE17_QFQ_RESUME.md",
    "00_project_control\PROJECT_STRUCTURE.md",
    "reports_local\final\project_reorg_final_report.md",
    "reports_local\audits\report_reorg_audit.md",
    "reports_local\audits\log_audit_report.md",
    "reports_local\audits\data_asset_audit_report.md",
    "reports_local\audits\project_reorg_plan.md",
    "00_project_control\inventory\report_inventory.csv",
    "00_project_control\inventory\log_inventory.csv",
    "00_project_control\inventory\data_small_or_empty_files.csv",
    "00_project_control\inventory\data_duplicate_groups.csv",
    "00_project_control\inventory\data_asset_inventory.csv",
    "00_project_control\inventory\project_reorg_action_plan.csv",
    "00_project_control\inventory\project_file_classification.csv",
    "00_project_control\inventory\project_reorg_file_inventory_before.csv",
    "reports_local\project_reorg_stage17_files.csv",
    "reports_local\project_reorg_manifest_files.csv",
    "reports_local\project_reorg_suspected_temp_files.csv",
    "reports_local\project_reorg_recent_files.csv",
    "reports_local\project_reorg_large_files.csv",
    "reports_local\project_reorg_scan_report.md",
    "00_project_control\_gen_classification.py",
    "00_project_control\_gen_data_audit.py",
    "00_project_control\_gen_log_audit.py",
    "00_project_control\_gen_report_inventory.py"
)

foreach ($relPath in $reportsToDelete) {
    $fullPath = Join-Path $PROJECT_PATH $relPath
    if (Test-Path $fullPath) {
        try {
            Remove-Item -Path $fullPath -Force -ErrorAction Stop
            Write-Log "DELETED: $relPath"
        } catch {
            $errMsg = "FAILED: $relPath - $_"
            Write-Log $errMsg
            "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'),delete,$relPath,-,$errMsg" | Out-File -FilePath $CONFLICT_LOG -Encoding utf8 -Append
        }
    } else {
        Write-Log "NOT_FOUND: $relPath (已经不存在)"
    }
}

# 2. 删除新建的空目录（如果为空）
$dirsToRemove = @(
    "00_project_control\inventory",
    "00_project_control\audit_logs",
    "00_project_control\rollback",
    "00_project_control\runbooks",
    "00_project_control",
    "logs_local\active",
    "logs_local\archive",
    "logs_local\crash",
    "logs_local",
    "reports_local\audits",
    "reports_local\progress",
    "reports_local\validation",
    "reports_local\final",
    "reports_local",
    "archive\old_scripts",
    "archive\old_reports",
    "archive\old_logs",
    "archive\duplicate_files",
    "archive\temp_files",
    "archive\reorg_backups"
)

foreach ($relDir in $dirsToRemove) {
    $fullPath = Join-Path $PROJECT_PATH $relDir
    if (Test-Path $fullPath) {
        $items = Get-ChildItem -Path $fullPath -Force
        if ($items.Count -eq 0) {
            try {
                Remove-Item -Path $fullPath -Force -ErrorAction Stop
                Write-Log "DIR_REMOVED: $relDir"
            } catch {
                $errMsg = "FAILED: $relDir - $_"
                Write-Log $errMsg
                "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss'),delete_dir,$relDir,-,$errMsg" | Out-File -FilePath $CONFLICT_LOG -Encoding utf8 -Append
            }
        } else {
            Write-Log "DIR_NOT_EMPTY: $relDir (仍有 $($items.Count) 项内容,不删除)"
        }
    } else {
        Write-Log "DIR_NOT_FOUND: $relDir"
    }
}

Write-Log "=== 回滚完成 ==="
Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host "  回滚执行完毕" -ForegroundColor Green
Write-Host "==============================================" -ForegroundColor Green
Write-Host "回滚日志: $ROLLBACK_LOG" -ForegroundColor Cyan
Write-Host "冲突日志: $CONFLICT_LOG" -ForegroundColor Cyan
Write-Host ""
Write-Host "提示: 如果某些目录因包含新文件而未被删除，" -ForegroundColor Yellow
Write-Host "请手动检查后决定是否删除。" -ForegroundColor Yellow
